# Quickstart / Validação

Pré-requisitos: Docker Desktop rodando, ~10 GB livres.

1. `docker compose up -d db` → banco sobe e cria o schema (`sql/01..06`).
2. `docker compose run --rm simulador carga-inicial` → ~50 M linhas em `nf`.
   Teste rápido: `--linhas 2000000 --clientes 20000`.
3. `docker compose run --rm simulador status` → contagens e período.
4. `docker compose run --rm simulador consolidar` → `fat_cliente_mes` preenchida.
5. `docker compose run --rm simulador classificar --mes 2026-10`.
6. `docker compose run --rm simulador validar --mes 2026-10` → **0 diferenças**.
7. `docker compose run --rm simulador benchmark --mes 2026-10` → `resultados/benchmark_2026-10.md`.
8. `docker compose run --rm simulador diario --dias 1` → próximo dia inserido;
   `consolidar --de 2026-11 --ate 2026-11` reprocessa só o mês afetado.

Resultado esperado: os cinco tipos de classificação presentes; ganho registrado no benchmark.
