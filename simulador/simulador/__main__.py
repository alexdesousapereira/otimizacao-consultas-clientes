"""CLI do simulador.  Uso: docker compose run --rm simulador <comando> [opções]"""
from __future__ import annotations

import argparse
from datetime import date

from . import benchmark as bm
from . import gerador
from .config import ParametrosCarga


def main() -> None:
    ap = argparse.ArgumentParser(prog="simulador", description="Simulador de NF / NF_DEV da aula de otimização")
    sub = ap.add_subparsers(dest="comando", required=True)

    c = sub.add_parser("carga-inicial", help="gera a base completa (~50 M itens)")
    d = ParametrosCarga()
    c.add_argument("--linhas", type=int, default=d.linhas)
    c.add_argument("--clientes", type=int, default=d.clientes)
    c.add_argument("--produtos", type=int, default=d.produtos)
    c.add_argument("--meses", type=int, default=d.meses)
    c.add_argument("--fim", type=date.fromisoformat, default=d.fim)
    c.add_argument("--seed", type=int, default=d.seed)
    c.add_argument("--forcar", action="store_true", help="apaga a base existente")

    di = sub.add_parser("diario", help="gera os próximos dias após o último existente")
    di.add_argument("--dias", type=int, default=1)
    di.add_argument("--consolidar", action="store_true", help="atualiza fat_cliente_mes dos meses afetados")

    co = sub.add_parser("consolidar", help="CALL sp_gera_fat_cliente_mes")
    co.add_argument("--de", help="AAAA-MM (padrão: início da base)")
    co.add_argument("--ate", help="AAAA-MM (padrão: fim da base)")

    cl = sub.add_parser("classificar", help="CALL sp_classifica_clientes")
    cl.add_argument("--mes", required=True, help="AAAA-MM")

    va = sub.add_parser("validar", help="compara view lenta x procedure")
    va.add_argument("--mes", required=True, help="AAAA-MM")

    be = sub.add_parser("benchmark", help="mede antes x depois e grava resultados/")
    be.add_argument("--mes", required=True, help="AAAA-MM")
    be.add_argument("--sem-lenta", action="store_true", help="não executa a view lenta")

    sub.add_parser("status", help="contagens e tamanhos")

    a = ap.parse_args()
    if a.comando == "carga-inicial":
        P = ParametrosCarga(linhas=a.linhas, clientes=a.clientes, produtos=a.produtos,
                            meses=a.meses, fim=a.fim, seed=a.seed)
        gerador.carga_inicial(P, forcar=a.forcar)
    elif a.comando == "diario":
        gerador.diario(a.dias, a.consolidar)
    elif a.comando == "consolidar":
        bm.consolidar(a.de, a.ate)
    elif a.comando == "classificar":
        bm.classificar(a.mes)
    elif a.comando == "validar":
        bm.validar(a.mes)
    elif a.comando == "benchmark":
        bm.benchmark(a.mes, a.sem_lenta)
    elif a.comando == "status":
        bm.status()


if __name__ == "__main__":
    main()
