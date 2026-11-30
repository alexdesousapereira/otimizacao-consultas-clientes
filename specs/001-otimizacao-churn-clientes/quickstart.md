# Quickstart / Validação

Pré-requisitos: Docker Desktop rodando, ~10 GB livres.

1. `docker compose up -d db` → banco sobe e cria tabelas e procedures (`sql/`).
2. `docker compose run --rm simulador carga-inicial` → ~50 M linhas em `nf`.
   Teste rápido: `--linhas 2000000 --clientes 20000`.
3. `docker compose run --rm simulador status` → contagens e período.
4. Abrir `sql/02_consulta_lenta.sql` no cliente SQL, conferir o mês (`<<<`) e executar → ANTES.
5. `docker compose run --rm simulador consolidar` → `fat_cliente_mes` recriada.
6. `docker compose run --rm simulador classificar --mes 2026-10`.
7. `docker compose run --rm simulador validar --mes 2026-10` → **0 diferenças**.
8. `docker compose run --rm simulador benchmark --mes 2026-10` → `resultados/benchmark_2026-10.md`.

Resultado esperado: os cinco tipos de classificação presentes; ganho registrado no benchmark.
