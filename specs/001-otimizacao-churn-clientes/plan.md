# Implementation Plan: Aula de Otimização – Classificação de Clientes

**Branch**: `001-otimizacao-churn-clientes` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-otimizacao-churn-clientes/spec.md`

## Summary

Ambiente Docker com PostgreSQL 16 + simulador Python que gera ~50 M de itens de nota (nf) e
devoluções (nf_dev) em 36 meses. A consulta "original" é um arquivo SQL puro (sem view) que aplica as regras de
classificação (NOVO, RECORRENTE, PERDIDO, REATIVADO, ATIVO) direto no detalhe, varrendo a base
várias vezes. A versão otimizada usa uma procedure que consolida o faturamento líquido em
`fat_cliente_mes` (cliente × mês, ~4 M linhas) e outra procedure que classifica a partir dela,
gravando em `classificacao_cliente`. Sem atualização incremental: a carga é completa e a
tabela intermediária é sempre recriada inteira (CREATE TABLE AS, que usa paralelismo). Scripts de benchmark e de equivalência comprovam ganho e
resultado idêntico. Material da aula: desenho Excalidraw gerado por script e roteiro em Markdown.

## Technical Context

**Language/Version**: Python 3.12 (simulador), SQL PL/pgSQL (PostgreSQL 16), Node.js (só para gerar o .excalidraw)

**Primary Dependencies**: numpy, pandas, psycopg 3 (binary)

**Storage**: PostgreSQL 16 em container, volume Docker nomeado (fora do OneDrive)

**Testing**: verificação de equivalência (EXCEPT bidirecional, comando `validar`) + contagens de sanidade via CLI

**Target Platform**: Docker Desktop (Windows/macOS/Linux)

**Project Type**: ambiente de dados + material didático

**Performance Goals**: classificação ≥ 10× mais rápida que a consulta lenta; 12 meses (consolidação
1× + 12 classificações) ≥ 5×; mês único (consolidação + classificação) não mais lento. Medido em
2026-11-30: 16×, 8× e 1,1×. Consolidação usa paralelismo e `work_mem` local (`set_config`)

**Constraints**: carga padrão (~50 M) em ≤ 30 min; ~6–8 GB de disco no volume do banco

**Scale/Scope**: 200 k clientes, 5 k produtos, ~50 M itens nf, ~2,5 M devoluções, 36 meses

## Constitution Check

| Princípio | Como o plano atende | Status |
|-----------|--------------------|--------|
| I. Regras preservadas | comando `validar` compara consulta lenta × tabela (EXCEPT nos dois sentidos) | ✅ |
| II. Reprodutibilidade | `docker compose` sobe banco e simulador; semente fixa; parâmetros gravados no banco | ✅ |
| III. Performance medida | comando `benchmark` grava tempos e EXPLAIN em `resultados/` | ✅ |
| IV. Didática | SQL numerado `01_`…`05_`, comentários em PT, mesmos passos no desenho e roteiro | ✅ |
| V. Simplicidade | Postgres + Python + SQL; Node só gera o desenho (opcional, artefato já versionado) | ✅ |

Re-avaliado após o design (Phase 1): sem violações.

## Project Structure

### Documentation (this feature)

```text
specs/001-otimizacao-churn-clientes/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/cli.md
└── tasks.md
```

### Source Code (repository root)

```text
docker-compose.yml            # serviços: db (postgres) e simulador
.env.example                  # porta, senha, parâmetros de carga
sql/
├── 01_schema.sql             # tabelas de origem + parâmetros
├── 02_consulta_lenta.sql     # ANTES: consulta SQL pura (mês na linha marcada com <<<)
├── 03_fat_cliente_mes.sql    # DEPOIS passo 1: tabela intermediária + sp_gera_fat_cliente_mes() (recria tudo)
├── 04_classificacao.sql      # DEPOIS passo 2: sp_classifica_clientes
└── 05_indices.sql            # índices/PKs criados após a carga (executado pelo simulador)
simulador/
├── Dockerfile
├── requirements.txt
└── simulador/
    ├── __main__.py           # CLI
    ├── config.py
    ├── db.py
    ├── gerador.py            # carga completa (numpy)
    └── benchmark.py          # benchmark e validação (lê 02_consulta_lenta.sql)
resultados/                   # saída do benchmark (gitignored, exceto .gitkeep)
aula/
├── roteiro.md
├── aula-otimizacao.excalidraw
└── gerar_excalidraw.mjs
README.md
```

**Structure Decision**: projeto único; SQL montado em `/docker-entrypoint-initdb.d` para criar o
schema automaticamente na primeira subida.

## Complexity Tracking

Nenhuma violação a justificar.
