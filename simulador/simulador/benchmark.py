"""Consolidação, classificação, validação e benchmark (antes x depois)."""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from .db import conectar, cronometro, fmt_tempo
from .gerador import carregar_parametros

RESULTADOS = Path("/app/resultados")


def mes_param(texto: str) -> date:
    return datetime.strptime(texto, "%Y-%m").date().replace(day=1)


def periodo_base(conn) -> tuple[date, date]:
    ini, fim = conn.execute(
        "SELECT date_trunc('month', min(dt_emissao))::date, date_trunc('month', max(dt_emissao))::date FROM nf"
    ).fetchone()
    return ini, fim


def consolidar(de: str | None, ate: str | None) -> None:
    conn = conectar()
    ini, fim = periodo_base(conn)
    ini = mes_param(de) if de else ini
    fim = mes_param(ate) if ate else fim
    with cronometro() as t:
        conn.execute("CALL sp_gera_fat_cliente_mes(%s, %s)", (ini, fim))
    conn.execute("ANALYZE fat_cliente_mes")
    print(f"Consolidação {ini:%Y-%m} a {fim:%Y-%m}: {fmt_tempo(t['segundos'])}")


def distribuicao(conn, mes: date) -> list[tuple[str, int]]:
    return conn.execute(
        "SELECT classificacao, count(*) FROM classificacao_cliente WHERE mes_analise = %s "
        "GROUP BY 1 ORDER BY 2 DESC", (mes,)).fetchall()


def classificar(mes_txt: str) -> None:
    conn = conectar()
    mes = mes_param(mes_txt)
    with cronometro() as t:
        conn.execute("CALL sp_classifica_clientes(%s)", (mes,))
    print(f"Classificação {mes:%Y-%m}: {fmt_tempo(t['segundos'])}")
    for c, q in distribuicao(conn, mes):
        print(f"  {c:<11} {q:>9,}")


def validar(mes_txt: str) -> None:
    conn = conectar()
    mes = mes_param(mes_txt)
    existe = conn.execute("SELECT count(*) FROM classificacao_cliente WHERE mes_analise = %s", (mes,)).fetchone()[0]
    if not existe:
        print("Classificação otimizada ainda não existe para o mês; executando sp_classifica_clientes...")
        conn.execute("CALL sp_classifica_clientes(%s)", (mes,))
    print(f"Comparando view lenta x procedure para {mes:%Y-%m} (a view demora)...")
    with cronometro() as t:
        linhas = dict(conn.execute("SELECT * FROM fn_valida_equivalencia(%s)", (mes,)).fetchall())
    for k, v in linhas.items():
        print(f"  {k:<18} {v:>9,}")
    diffs = linhas["so_na_view_lenta"] + linhas["so_na_procedure"]
    print(f"Resultado: {'IDÊNTICO ✅' if diffs == 0 else f'{diffs} DIFERENÇAS ❌'} ({fmt_tempo(t['segundos'])})")
    if diffs:
        raise SystemExit(1)


def benchmark(mes_txt: str, sem_lenta: bool = False) -> None:
    conn = conectar()
    mes = mes_param(mes_txt)
    P = carregar_parametros(conn)
    ini, fim = periodo_base(conn)
    tamanhos = dict(conn.execute(
        "SELECT relname, n_live_tup FROM pg_stat_user_tables "
        "WHERE relname IN ('nf','nf_dev','fat_cliente_mes')").fetchall())
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    tempos: dict[str, float] = {}
    print(f"Benchmark para o mês {mes:%Y-%m}")

    # ANTES: view lenta (executada com EXPLAIN ANALYZE para guardar o plano)
    if not sem_lenta:
        conn.execute("UPDATE param_analise SET mes_analise = %s WHERE id = 1", (mes,))
        print("  [ANTES] executando vw_classificacao_clientes_lenta ...")
        with cronometro() as t:
            plano = conn.execute(
                "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) SELECT * FROM vw_classificacao_clientes_lenta").fetchall()
        tempos["view_lenta"] = t["segundos"]
        (RESULTADOS / f"plano_view_lenta_{mes:%Y-%m}.txt").write_text("\n".join(r[0] for r in plano), encoding="utf-8")
        print(f"          {fmt_tempo(t['segundos'])}")

    # DEPOIS
    print("  [DEPOIS] sp_gera_fat_cliente_mes - carga completa (feita uma única vez)...")
    with cronometro() as t:
        conn.execute("CALL sp_gera_fat_cliente_mes(%s, %s)", (ini, fim))
    conn.execute("ANALYZE fat_cliente_mes")
    tempos["consolidacao_completa"] = t["segundos"]
    print(f"          {fmt_tempo(t['segundos'])}")

    print("  [DEPOIS] sp_gera_fat_cliente_mes - só o mês analisado (rotina mensal)...")
    with cronometro() as t:
        conn.execute("CALL sp_gera_fat_cliente_mes(%s, %s)", (mes, mes))
    tempos["consolidacao_mes"] = t["segundos"]
    print(f"          {fmt_tempo(t['segundos'])}")

    print("  [DEPOIS] sp_classifica_clientes ...")
    with cronometro() as t:
        conn.execute("CALL sp_classifica_clientes(%s)", (mes,))
    tempos["classificacao"] = t["segundos"]
    print(f"          {fmt_tempo(t['segundos'])}")

    linhas_fat = conn.execute("SELECT count(*) FROM fat_cliente_mes").fetchone()[0]
    dist = distribuicao(conn, mes)

    # Relatório
    rotina_mensal = tempos["consolidacao_mes"] + tempos["classificacao"]
    linhas = [
        f"# Benchmark – mês de análise {mes:%Y-%m}",
        "",
        f"Gerado em {datetime.now():%Y-%m-%d %H:%M}. Base: {tamanhos.get('nf', 0):,} itens de nota, "
        f"{tamanhos.get('nf_dev', 0):,} devoluções, {P.clientes:,} clientes, período {ini:%Y-%m} a {fim:%Y-%m}.",
        f"Tabela intermediária `fat_cliente_mes`: {linhas_fat:,} linhas.",
        "",
        "| Etapa | Tempo |",
        "|-------|-------|",
    ]
    if "view_lenta" in tempos:
        linhas.append(f"| ANTES – view lenta (regras no detalhe) | **{fmt_tempo(tempos['view_lenta'])}** |")
    linhas += [
        f"| DEPOIS – consolidação completa (uma vez) | {fmt_tempo(tempos['consolidacao_completa'])} |",
        f"| DEPOIS – consolidação só do mês | {fmt_tempo(tempos['consolidacao_mes'])} |",
        f"| DEPOIS – classificação | {fmt_tempo(tempos['classificacao'])} |",
        f"| DEPOIS – rotina mensal (mês + classificação) | **{fmt_tempo(rotina_mensal)}** |",
        "",
    ]
    if "view_lenta" in tempos:
        lenta = tempos["view_lenta"]
        linhas += [
            f"- Classificação: **{lenta / tempos['classificacao']:.0f}x** mais rápida que a view.",
            f"- Rotina mensal: **{lenta / rotina_mensal:.0f}x** mais rápida que a view.",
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
    meses = conn.execute(
        "SELECT mes_analise, count(*) FROM classificacao_cliente GROUP BY 1 ORDER BY 1").fetchall()
    for m, q in meses:
        print(f"  classificação {m:%Y-%m}: {q:,} clientes")
