"""Consolidação, classificação, validação e benchmark (antes x depois)."""
from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path

from .db import SQL_DIR, conectar, cronometro, fmt_tempo
from .gerador import carregar_parametros

RESULTADOS = Path("/app/resultados")
ARQUIVO_CONSULTA_LENTA = SQL_DIR / "02_consulta_lenta.sql"
MARCA_MES = re.compile(r"DATE '\d{4}-\d{2}-\d{2}'(?= AS m\b)")


def mes_param(texto: str) -> date:
    return datetime.strptime(texto, "%Y-%m").date().replace(day=1)


def consulta_lenta(mes: date) -> str:
    """Lê sql/02_consulta_lenta.sql e troca o mês de análise pelo informado."""
    sql = ARQUIVO_CONSULTA_LENTA.read_text(encoding="utf-8")
    sql, trocas = MARCA_MES.subn(f"DATE '{mes:%Y-%m-%d}'", sql)
    if trocas != 1:
        raise SystemExit("Não encontrei a linha do mês de análise (<<<) em 02_consulta_lenta.sql")
    return sql.strip().rstrip(";")


def consolidar() -> None:
    conn = conectar()
    with cronometro() as t:
        conn.execute("CALL sp_gera_fat_cliente_mes()")
    print(f"Consolidação completa: {fmt_tempo(t['segundos'])}")


def garantir_consolidacao(conn) -> None:
    if not conn.execute("SELECT EXISTS (SELECT 1 FROM fat_cliente_mes)").fetchone()[0]:
        print("fat_cliente_mes vazia; executando sp_gera_fat_cliente_mes()...")
        conn.execute("CALL sp_gera_fat_cliente_mes()")


def distribuicao(conn, mes: date) -> list[tuple[str, int]]:
    return conn.execute(
        "SELECT classificacao, count(*) FROM classificacao_cliente WHERE mes_analise = %s "
        "GROUP BY 1 ORDER BY 2 DESC", (mes,)).fetchall()


def classificar(mes_txt: str) -> None:
    conn = conectar()
    mes = mes_param(mes_txt)
    garantir_consolidacao(conn)
    with cronometro() as t:
        conn.execute("CALL sp_classifica_clientes(%s)", (mes,))
    print(f"Classificação {mes:%Y-%m}: {fmt_tempo(t['segundos'])}")
    for c, q in distribuicao(conn, mes):
        print(f"  {c:<11} {q:>9,}")


COMPARACAO = """
SELECT (SELECT count(*) FROM (TABLE tmp_lenta EXCEPT TABLE tmp_otimizada) a) AS so_na_consulta_lenta,
       (SELECT count(*) FROM (TABLE tmp_otimizada EXCEPT TABLE tmp_lenta) b) AS so_na_procedure,
       (SELECT count(*) FROM tmp_lenta)                                     AS total_consulta_lenta,
       (SELECT count(*) FROM tmp_otimizada)                                 AS total_procedure
"""


def validar(mes_txt: str) -> None:
    """Roda a consulta lenta e compara com a procedure nos dois sentidos (EXCEPT)."""
    conn = conectar()
    mes = mes_param(mes_txt)
    garantir_consolidacao(conn)
    if not conn.execute("SELECT EXISTS (SELECT 1 FROM classificacao_cliente WHERE mes_analise = %s)",
                        (mes,)).fetchone()[0]:
        print("Classificação ainda não existe para o mês; executando sp_classifica_clientes...")
        conn.execute("CALL sp_classifica_clientes(%s)", (mes,))

    print(f"Comparando consulta lenta x procedure para {mes:%Y-%m} (a consulta lenta demora)...")
    with cronometro() as t:
        conn.execute("DROP TABLE IF EXISTS tmp_lenta, tmp_otimizada")
        conn.execute(f"CREATE TEMP TABLE tmp_lenta AS {consulta_lenta(mes)}")
        conn.execute(
            "CREATE TEMP TABLE tmp_otimizada AS "
            "SELECT mes_analise, id_cliente, classificacao, comprou_ta, comprou_tp, comprou_12m_antes, "
            "maior_sequencia FROM classificacao_cliente WHERE mes_analise = %s", (mes,))
        cur = conn.execute(COMPARACAO)
        res = dict(zip([c.name for c in cur.description], cur.fetchone()))
    for k, v in res.items():
        print(f"  {k:<21} {v:>9,}")
    diffs = res["so_na_consulta_lenta"] + res["so_na_procedure"]
    print(f"Resultado: {'IDÊNTICO ✅' if diffs == 0 else f'{diffs} DIFERENÇAS ❌'} ({fmt_tempo(t['segundos'])})")
    if diffs:
        raise SystemExit(1)


def benchmark(mes_txt: str, sem_lenta: bool = False) -> None:
    conn = conectar()
    mes = mes_param(mes_txt)
    P = carregar_parametros(conn)
    ini, fim = conn.execute("SELECT min(dt_emissao), max(dt_emissao) FROM nf").fetchone()
    tamanhos = dict(conn.execute(
        "SELECT relname, n_live_tup FROM pg_stat_user_tables WHERE relname IN ('nf','nf_dev')").fetchall())
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    tempos: dict[str, float] = {}
    print(f"Benchmark para o mês {mes:%Y-%m}")

    # ANTES: consulta lenta (executada com EXPLAIN ANALYZE para guardar o plano)
    if not sem_lenta:
        print("  [ANTES] executando sql/02_consulta_lenta.sql ...")
        with cronometro() as t:
            plano = conn.execute(f"EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) {consulta_lenta(mes)}").fetchall()
        tempos["lenta"] = t["segundos"]
        (RESULTADOS / f"plano_consulta_lenta_{mes:%Y-%m}.txt").write_text(
            "\n".join(r[0] for r in plano), encoding="utf-8")
        print(f"          {fmt_tempo(t['segundos'])}")

    # DEPOIS
    print("  [DEPOIS] sp_gera_fat_cliente_mes() - recria a tabela intermediária inteira ...")
    with cronometro() as t:
        conn.execute("CALL sp_gera_fat_cliente_mes()")
    tempos["consolidacao"] = t["segundos"]
    print(f"          {fmt_tempo(t['segundos'])}")

    print("  [DEPOIS] sp_classifica_clientes ...")
    with cronometro() as t:
        conn.execute("CALL sp_classifica_clientes(%s)", (mes,))
    tempos["classificacao"] = t["segundos"]
    print(f"          {fmt_tempo(t['segundos'])}")

    # Reaproveitamento: com a tabela pronta, classificar os 12 meses até o mês analisado
    meses_ano = [date(mes.year - (mes.month - 1 - i < 0), (mes.month - 1 - i) % 12 + 1, 1) for i in range(11, -1, -1)]
    print(f"  [DEPOIS] sp_classifica_clientes para 12 meses ({meses_ano[0]:%Y-%m} a {meses_ano[-1]:%Y-%m}) ...")
    with cronometro() as t:
        for m in meses_ano:
            conn.execute("CALL sp_classifica_clientes(%s)", (m,))
    tempos["classificacao_12"] = t["segundos"]
    print(f"          {fmt_tempo(t['segundos'])}")

    linhas_fat = conn.execute("SELECT count(*) FROM fat_cliente_mes").fetchone()[0]
    dist = distribuicao(conn, mes)

    total = tempos["consolidacao"] + tempos["classificacao"]
    linhas = [
        f"# Benchmark – mês de análise {mes:%Y-%m}",
        "",
        f"Gerado em {datetime.now():%Y-%m-%d %H:%M}. Base: {tamanhos.get('nf', 0):,} itens de nota, "
        f"{tamanhos.get('nf_dev', 0):,} devoluções, {P.clientes:,} clientes, período {ini} a {fim}.",
        f"Tabela intermediária `fat_cliente_mes`: {linhas_fat:,} linhas.",
        "",
        "| Etapa | Tempo |",
        "|-------|-------|",
    ]
    if "lenta" in tempos:
        linhas.append(f"| ANTES – consulta lenta (regras no detalhe) | **{fmt_tempo(tempos['lenta'])}** |")
    linhas += [
        f"| DEPOIS – sp_gera_fat_cliente_mes (tabela intermediária completa) | {fmt_tempo(tempos['consolidacao'])} |",
        f"| DEPOIS – sp_classifica_clientes | {fmt_tempo(tempos['classificacao'])} |",
        f"| DEPOIS – total (consolidação + classificação) | **{fmt_tempo(total)}** |",
        "",
    ]
    if "lenta" in tempos:
        lenta = tempos["lenta"]
        linhas += [
            f"- Classificação sobre a tabela intermediária: **{lenta / tempos['classificacao']:.0f}x** "
            "mais rápida que a consulta lenta.",
            f"- Processo completo (consolidação + classificação): **{lenta / total:.1f}x** mais rápido.",
            "",
            "**Classificar 12 meses** (a tabela intermediária é montada uma vez e reaproveitada):",
            "",
            "| Abordagem | Tempo |",
            "|-----------|-------|",
            f"| ANTES – consulta lenta × 12 meses (estimado: 12 × tempo medido) | {fmt_tempo(12 * lenta)} |",
            f"| DEPOIS – consolidação + 12 classificações (medido) | "
            f"{fmt_tempo(tempos['consolidacao'] + tempos['classificacao_12'])} |",
            "",
            f"- Ganho em 12 meses: **{12 * lenta / (tempos['consolidacao'] + tempos['classificacao_12']):.0f}x**.",
            "",
        ]
    linhas += ["| Classificação | Clientes |", "|---------------|----------|"]
    linhas += [f"| {c} | {q:,} |" for c, q in dist]
    relatorio = "\n".join(linhas) + "\n"
    arquivo = RESULTADOS / f"benchmark_{mes:%Y-%m}.md"
    arquivo.write_text(relatorio, encoding="utf-8")
    print()
    print(relatorio)
    print(f"Relatório salvo em resultados/{arquivo.name}")


def status() -> None:
    conn = conectar()
    print("Tabela                   Linhas        Tamanho")
    for nome, linhas, tam in conn.execute(
            "SELECT relname, n_live_tup, pg_size_pretty(pg_total_relation_size(relid)) "
            "FROM pg_stat_user_tables ORDER BY pg_total_relation_size(relid) DESC").fetchall():
        print(f"  {nome:<22} {linhas:>12,}  {tam:>10}")
    ini, fim = conn.execute("SELECT min(dt_emissao), max(dt_emissao) FROM nf").fetchone()
    print(f"Período nf: {ini} a {fim}")
    for m, q in conn.execute(
            "SELECT mes_analise, count(*) FROM classificacao_cliente GROUP BY 1 ORDER BY 1").fetchall():
        print(f"  classificação {m:%Y-%m}: {q:,} clientes")
