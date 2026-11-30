"""Conexão com o PostgreSQL (usa as variáveis PGHOST, PGUSER, ... do compose)."""
from __future__ import annotations

import io
import time
from contextlib import contextmanager
from pathlib import Path

import pandas as pd
import psycopg

SQL_DIR = Path("/app/sql")


def conectar() -> psycopg.Connection:
    for tentativa in range(30):
        try:
            conn = psycopg.connect(autocommit=True)
            conn.add_notice_handler(
                lambda d: None if "skipping" in d.message_primary else print(f"  [db] {d.message_primary}"))
            return conn
        except psycopg.OperationalError:
            if tentativa == 29:
                raise
            time.sleep(2)
    raise RuntimeError("sem conexão")


def executar_arquivo(conn: psycopg.Connection, nome: str) -> None:
    conn.execute((SQL_DIR / nome).read_text(encoding="utf-8"))


def copiar_dataframe(conn: psycopg.Connection, tabela: str, df: pd.DataFrame) -> None:
    """Envia um DataFrame via COPY (muito mais rápido que INSERT)."""
    buf = io.StringIO()
    df.to_csv(buf, sep="\t", header=False, index=False, float_format="%.2f", date_format="%Y-%m-%d")
    colunas = ", ".join(df.columns)
    with conn.cursor() as cur:
        with cur.copy(f"COPY {tabela} ({colunas}) FROM STDIN") as cp:
            cp.write(buf.getvalue())


@contextmanager
def cronometro():
    inicio = time.perf_counter()
    resultado = {"segundos": 0.0}
    yield resultado
    resultado["segundos"] = time.perf_counter() - inicio


def fmt_tempo(seg: float) -> str:
    if seg < 1:
        return f"{seg * 1000:.0f} ms"
    if seg < 60:
        return f"{seg:.1f} s"
    m, s = divmod(seg, 60)
    return f"{int(m)} min {s:04.1f} s"
