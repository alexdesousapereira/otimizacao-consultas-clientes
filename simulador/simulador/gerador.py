"""Geração dos dados fictícios: carga inicial (~50 M itens) e modo diário."""
from __future__ import annotations

import calendar
import json
import time
from datetime import date, timedelta

import numpy as np
import pandas as pd
import psycopg

from .config import (CATEGORIAS, NOMES, PERFIS, PESO_UF, SEGMENTOS, SOBRENOMES, UFS,
                     ParametrosCarga)
from .db import conectar, copiar_dataframe, executar_arquivo, fmt_tempo

NOMES_PERFIS = list(PERFIS)


# ---------------------------------------------------------------------------
# Utilidades de calendário
# ---------------------------------------------------------------------------
def mes_inicio(P: ParametrosCarga, m: int) -> date:
    """Data do 1º dia do mês de índice m (0 = mês de início da carga)."""
    total = P.inicio.year * 12 + (P.inicio.month - 1) + m
    return date(total // 12, total % 12 + 1, 1)


def indice_mes(P: ParametrosCarga, d: date) -> int:
    return (d.year * 12 + d.month - 1) - (P.inicio.year * 12 + P.inicio.month - 1)


def dias_no_mes(d: date) -> int:
    return calendar.monthrange(d.year, d.month)[1]


# ---------------------------------------------------------------------------
# Clientes e produtos (determinísticos pela semente)
# ---------------------------------------------------------------------------
def gerar_perfis(P: ParametrosCarga) -> dict[str, np.ndarray]:
    """Perfil, mês de entrada (s) e mês de saída (e, exclusivo) de cada cliente."""
    rng = np.random.default_rng(P.seed)
    C = P.clientes
    participacao = np.array([PERFIS[p][0] for p in NOMES_PERFIS])
    perfil = rng.choice(len(NOMES_PERFIS), size=C, p=participacao / participacao.sum())
    prob = np.array([PERFIS[p][1] for p in NOMES_PERFIS])[perfil]

    entrada = np.zeros(C, dtype=np.int32)
    saida = np.full(C, P.meses + 1200, dtype=np.int32)          # "nunca" sai
    entrada_novo = rng.integers(3, P.meses, size=C)
    saida_churn = rng.integers(4, P.meses + 6, size=C)
    entrada_tardia = rng.integers(0, P.meses // 2, size=C)
    tardio = rng.random(C) < 0.15                                 # parte da base entrou depois

    novo = perfil == NOMES_PERFIS.index("novo")
    churn = perfil == NOMES_PERFIS.index("churn")
    entrada[novo] = entrada_novo[novo]
    outros = ~novo & ~churn & tardio
    entrada[outros] = entrada_tardia[outros]
    saida[churn] = saida_churn[churn]
    return {"perfil": perfil, "prob": prob, "entrada": entrada, "saida": saida}


def gerar_clientes(P: ParametrosCarga, perfis: dict[str, np.ndarray]) -> pd.DataFrame:
    rng = np.random.default_rng(P.seed + 10)
    C = P.clientes
    ids = np.arange(1, C + 1)
    nome = (np.array(NOMES)[rng.integers(0, len(NOMES), C)].astype(object) + " "
            + np.array(SOBRENOMES)[rng.integers(0, len(SOBRENOMES), C)].astype(object)
            + " " + pd.Series(ids).map("{:06d}".format).to_numpy(dtype=object))
    peso_uf = np.array(PESO_UF) / sum(PESO_UF)
    uf = np.array(UFS)[rng.choice(len(UFS), size=C, p=peso_uf)]
    segmento = np.array(SEGMENTOS)[rng.integers(0, len(SEGMENTOS), C)]

    inicio = np.datetime64(P.inicio, "D")
    meses_ini = np.array([np.datetime64(mes_inicio(P, int(m)), "D") for m in range(P.meses + 1)])
    dias_antes = rng.integers(0, 1500, C)
    dias_antes_tarde = rng.integers(0, 30, C)
    ent = perfis["entrada"]
    cadastro = np.where(ent == 0, inicio - dias_antes,
                        meses_ini[np.minimum(ent, P.meses)] - dias_antes_tarde)

    sai = perfis["saida"]
    inativacao = pd.Series([None] * C, dtype=object)
    mask = sai <= P.meses
    inativacao[mask] = [mes_inicio(P, int(m)).isoformat() for m in sai[mask]]

    return pd.DataFrame({
        "id_cliente": ids,
        "nome": nome,
        "uf": uf,
        "segmento": segmento,
        "perfil": np.array(NOMES_PERFIS)[perfis["perfil"]],
        "dt_cadastro": pd.to_datetime(cadastro),
        "dt_inativacao": inativacao.fillna("\\N"),
    })


def gerar_produtos(P: ParametrosCarga) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(P.seed + 2)
    N = P.produtos
    preco = np.round(np.clip(rng.lognormal(mean=3.2, sigma=0.9, size=N), 1.5, 3000), 2)
    categoria = np.array(CATEGORIAS)[rng.integers(0, len(CATEGORIAS), N)]
    ids = np.arange(1, N + 1)
    desc = [f"{c} - Produto {i:05d}" for c, i in zip(categoria, ids)]
    # popularidade "cauda longa": poucos produtos vendem muito
    pesos = 1.0 / np.arange(1, N + 1) ** 0.8
    rng.shuffle(pesos)
    acumulado = np.cumsum(pesos / pesos.sum())
    df = pd.DataFrame({"id_produto": ids, "descricao": desc, "categoria": categoria, "preco": preco})
    return df, preco, acumulado


# ---------------------------------------------------------------------------
# Notas e devoluções
# ---------------------------------------------------------------------------
def gerar_itens(rng: np.random.Generator, P: ParametrosCarga, cli_nf: np.ndarray, data_nf: np.ndarray,
                primeiro_id: int, preco: np.ndarray, acumulado: np.ndarray) -> pd.DataFrame:
    """Gera os itens de nota para as notas informadas (cliente e data por nota)."""
    n_nf = len(cli_nf)
    n_itens = 1 + rng.poisson(P.itens_por_nf, n_nf)
    total = int(n_itens.sum())
    idx_nf = np.repeat(np.arange(n_nf), n_itens)
    inicio_nf = np.cumsum(n_itens) - n_itens
    nr_item = (np.arange(total) - np.repeat(inicio_nf, n_itens) + 1).astype(np.int16)

    produto = np.minimum(np.searchsorted(acumulado, rng.random(total)), len(preco) - 1) + 1
    qtd = 1 + rng.poisson(2.0, total)
    vl_unit = np.round(preco[produto - 1] * rng.uniform(0.95, 1.05, total), 2)
    vl_total = np.round(qtd * vl_unit, 2)
    return pd.DataFrame({
        "id_nf": primeiro_id + idx_nf,
        "nr_item": nr_item,
        "id_cliente": cli_nf[idx_nf],
        "id_produto": produto,
        "dt_emissao": data_nf[idx_nf],
        "qtd": qtd,
        "vl_unitario": vl_unit,
        "vl_total": vl_total,
    })


def gerar_devolucoes(rng: np.random.Generator, P: ParametrosCarga, itens: pd.DataFrame,
                     primeiro_id: int) -> pd.DataFrame:
    """~taxa_devolucao dos itens voltam em até 45 dias (só se a data já 'aconteceu')."""
    sorteio = rng.random(len(itens)) < P.taxa_devolucao
    dev = itens.loc[sorteio, ["id_nf", "nr_item", "id_cliente", "dt_emissao", "qtd", "vl_unitario"]]
    atraso = rng.integers(0, 46, len(dev)).astype("timedelta64[D]")
    qtd_dev = rng.integers(1, dev["qtd"].to_numpy() + 1)
    dt_dev = dev["dt_emissao"].to_numpy().astype("datetime64[D]") + atraso
    ok = dt_dev <= np.datetime64(P.fim, "D")
    out = pd.DataFrame({
        "id_nf": dev["id_nf"].to_numpy()[ok],
        "nr_item": dev["nr_item"].to_numpy()[ok],
        "id_cliente": dev["id_cliente"].to_numpy()[ok],
        "dt_devolucao": dt_dev[ok],
        "qtd": qtd_dev[ok],
        "vl_total": np.round(qtd_dev[ok] * dev["vl_unitario"].to_numpy()[ok], 2),
    })
    out.insert(0, "id_dev", primeiro_id + np.arange(len(out)))
    return out


# ---------------------------------------------------------------------------
# Carga inicial
# ---------------------------------------------------------------------------
REMOVER_INDICES = """
ALTER TABLE cliente DROP CONSTRAINT IF EXISTS pk_cliente;
ALTER TABLE produto DROP CONSTRAINT IF EXISTS pk_produto;
ALTER TABLE nf      DROP CONSTRAINT IF EXISTS pk_nf;
ALTER TABLE nf_dev  DROP CONSTRAINT IF EXISTS pk_nf_dev;
DROP INDEX IF EXISTS ix_nf_dt_emissao, ix_nf_id_cliente, ix_nf_dev_dt_devolucao, ix_nf_dev_id_cliente;
"""


def carga_inicial(P: ParametrosCarga, forcar: bool = False) -> None:
    t0 = time.perf_counter()
    conn = conectar()
    existentes = conn.execute("SELECT count(*) FROM (SELECT 1 FROM nf LIMIT 1) x").fetchone()[0]
    if existentes and not forcar:
        raise SystemExit("A tabela nf já tem dados. Use --forcar para recriar a base.")

    print(f"Carga inicial: ~{P.linhas:,} itens | {P.clientes:,} clientes | {P.meses} meses "
          f"({P.inicio} a {P.fim}) | seed={P.seed}")
    conn.execute(REMOVER_INDICES)
    conn.execute("TRUNCATE cliente, produto, nf, nf_dev, fat_cliente_mes, classificacao_cliente")
    conn.execute("SET synchronous_commit = off")

    perfis = gerar_perfis(P)
    copiar_dataframe(conn, "cliente", gerar_clientes(P, perfis))
    df_prod, preco, acumulado = gerar_produtos(P)
    copiar_dataframe(conn, "produto", df_prod)
    print(f"  clientes e produtos inseridos ({fmt_tempo(time.perf_counter() - t0)})")

    # Matriz cliente x mês: o cliente compra no mês?
    rng_atv = np.random.default_rng(P.seed + 1)
    meses = np.arange(P.meses)
    ativo = ((meses[None, :] >= perfis["entrada"][:, None])
             & (meses[None, :] < perfis["saida"][:, None])
             & (rng_atv.random((P.clientes, P.meses)) < perfis["prob"][:, None]))
    cliente_meses = int(ativo.sum())
    # calibra notas por cliente-mês para chegar no volume alvo
    P.nfs_extra_por_mes = max(P.linhas / (cliente_meses * (1 + P.itens_por_nf)) - 1, 0.0)
    print(f"  {cliente_meses:,} clientes-mês ativos -> notas por cliente-mês = 1 + Poisson({P.nfs_extra_por_mes:.3f})")

    prox_nf, prox_dev, total_itens, total_dev = 1, 1, 0, 0
    for m in range(P.meses):
        rng = np.random.default_rng([P.seed, 1000 + m])
        ini = mes_inicio(P, m)
        n_dias = dias_no_mes(ini) if m < P.meses - 1 else P.fim.day
        clientes = np.nonzero(ativo[:, m])[0] + 1
        notas_por_cliente = 1 + rng.poisson(P.nfs_extra_por_mes, len(clientes))
        cli_nf = np.repeat(clientes, notas_por_cliente)
        data_nf = np.datetime64(ini, "D") + rng.integers(0, n_dias, len(cli_nf)).astype("timedelta64[D]")

        itens = gerar_itens(rng, P, cli_nf, data_nf, prox_nf, preco, acumulado)
        devs = gerar_devolucoes(rng, P, itens, prox_dev)
        copiar_dataframe(conn, "nf", itens)
        copiar_dataframe(conn, "nf_dev", devs)

        prox_nf += len(cli_nf)
        prox_dev += len(devs)
        total_itens += len(itens)
        total_dev += len(devs)
        print(f"  [{m + 1:02d}/{P.meses}] {ini:%Y-%m}: {len(itens):>10,} itens | {len(devs):>8,} devoluções "
              f"| acumulado {total_itens:>12,} | {fmt_tempo(time.perf_counter() - t0)}")

    print("  criando PKs e índices (06_indices.sql)...")
    executar_arquivo(conn, "06_indices.sql")
    print("  VACUUM ANALYZE...")
    for t in ("cliente", "produto", "nf", "nf_dev"):
        conn.execute(f"VACUUM ANALYZE {t}")

    conn.execute(
        "INSERT INTO simulacao_parametro (id, parametros) VALUES (1, %s) "
        "ON CONFLICT (id) DO UPDATE SET parametros = EXCLUDED.parametros, criado_em = now()",
        (json.dumps(P.to_json()),))
    print(f"Carga concluída: {total_itens:,} itens de nota e {total_dev:,} devoluções "
          f"em {fmt_tempo(time.perf_counter() - t0)}")


# ---------------------------------------------------------------------------
# Modo diário
# ---------------------------------------------------------------------------
DEVOLUCOES_DO_DIA = """
INSERT INTO nf_dev (id_dev, id_nf, nr_item, id_cliente, dt_devolucao, qtd, vl_total)
SELECT %(prox)s + row_number() OVER (ORDER BY id_nf, nr_item) - 1,
       id_nf, nr_item, id_cliente, %(dia)s, qtd_dev, round(qtd_dev * vl_unitario, 2)
FROM (
    SELECT id_nf, nr_item, id_cliente, vl_unitario,
           1 + floor(random() * qtd)::int AS qtd_dev,
           random()                       AS sorteio
    FROM (SELECT id_nf, nr_item, id_cliente, qtd, vl_unitario
          FROM nf
          WHERE dt_emissao >= %(dia)s::date - 45 AND dt_emissao < %(dia)s::date
          ORDER BY id_nf, nr_item) recentes
) s
WHERE sorteio < %(taxa)s
"""


def carregar_parametros(conn: psycopg.Connection) -> ParametrosCarga:
    row = conn.execute("SELECT parametros FROM simulacao_parametro WHERE id = 1").fetchone()
    if not row:
        raise SystemExit("Nenhuma carga inicial encontrada. Rode 'carga-inicial' primeiro.")
    return ParametrosCarga.from_json(row[0])


def diario(dias: int = 1, consolidar: bool = False) -> None:
    conn = conectar()
    P = carregar_parametros(conn)
    perfis = gerar_perfis(P)
    _, preco, acumulado = gerar_produtos(P)
    ultimo, max_nf, max_dev = conn.execute(
        "SELECT (SELECT max(dt_emissao) FROM nf), (SELECT max(id_nf) FROM nf), "
        "(SELECT coalesce(max(id_dev), 0) FROM nf_dev)").fetchone()
    prox_nf, prox_dev = max_nf + 1, max_dev + 1
    primeiro_dia = ultimo + timedelta(days=1)

    for i in range(dias):
        dia = ultimo + timedelta(days=i + 1)
        t0 = time.perf_counter()
        rng = np.random.default_rng([P.seed, dia.toordinal()])
        m = indice_mes(P, dia)
        elegivel = (perfis["entrada"] <= m) & (m < perfis["saida"])
        prob_dia = perfis["prob"] * (1 + P.nfs_extra_por_mes) / dias_no_mes(dia)
        compra = elegivel & (rng.random(P.clientes) < prob_dia)
        cli_nf = np.nonzero(compra)[0] + 1
        data_nf = np.full(len(cli_nf), np.datetime64(dia, "D"))

        itens = gerar_itens(rng, P, cli_nf, data_nf, prox_nf, preco, acumulado)
        copiar_dataframe(conn, "nf", itens)
        conn.execute("SELECT setseed(%s)", ((dia.toordinal() % 10000) / 10000,))
        cur = conn.execute(DEVOLUCOES_DO_DIA, {"prox": prox_dev, "dia": dia, "taxa": P.taxa_devolucao / 46})
        n_dev = cur.rowcount
        prox_nf += len(cli_nf)
        prox_dev += n_dev
        print(f"  {dia}: {len(cli_nf):,} notas | {len(itens):,} itens | {n_dev:,} devoluções "
              f"| {fmt_tempo(time.perf_counter() - t0)}")

    conn.execute("ANALYZE nf; ANALYZE nf_dev;")
    if consolidar:
        print(f"Consolidando meses afetados: {primeiro_dia:%Y-%m} a {dia:%Y-%m}")
        conn.execute("CALL sp_gera_fat_cliente_mes(%s, %s)", (primeiro_dia, dia))
