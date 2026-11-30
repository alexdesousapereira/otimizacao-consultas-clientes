# Tasks: Aula de Otimização – Classificação de Clientes

**Input**: Design documents from `specs/001-otimizacao-churn-clientes/`

## Phase 1: Setup

- [x] T001 Criar `docker-compose.yml` e `.env.example` (serviços db e simulador, volume nomeado, jit=off)
- [x] T002 [P] Criar `simulador/Dockerfile` e `simulador/requirements.txt`
- [x] T003 [P] Criar `resultados/.gitkeep` e ajustar `.gitignore`

## Phase 2: Foundational

- [x] T004 Criar `sql/01_schema.sql` (cliente, produto, nf, nf_dev, simulacao_parametro)
- [x] T005 Criar `sql/05_indices.sql` (PKs e índices pós-carga, idempotente)
- [x] T006 [P] Criar `simulador/simulador/config.py` e `simulador/simulador/db.py`

## Phase 3: User Story 1 – Ambiente com dados (P1) 🎯 MVP

- [x] T007 [US1] Implementar carga inicial vetorizada em `simulador/simulador/gerador.py`
- [x] ~~T008 [US1] Implementar modo diário~~ (removido na revisão – T021)
- [x] T009 [US1] Implementar CLI (`carga-inicial`, `status`) em `simulador/simulador/__main__.py`
- [x] T010 [US1] Validar: subir ambiente, carga de teste, status

## Phase 4: User Story 2 – Consulta original lenta (P1)

- [x] T011 [US2] Criar `sql/02_consulta_lenta.sql` (consulta SQL pura, sem view – revisado em T022)

## Phase 5: User Story 3 – Otimização (P1)

- [x] T012 [US3] Criar `sql/03_fat_cliente_mes.sql` (tabela + sp_gera_fat_cliente_mes)
- [x] T013 [US3] Criar `sql/04_classificacao.sql` (tabela + sp_classifica_clientes)
- [x] T014 [US3] Validação de equivalência no comando `validar` (antes `05_validacao.sql`, removido em T022)
- [x] T015 [US3] Implementar `consolidar`, `classificar`, `validar`, `benchmark` em `simulador/simulador/benchmark.py`
- [x] T016 [US3] Validar: equivalência = 0 diferenças e 5 classificações presentes; registrar benchmark

## Phase 6: User Story 4 – Material da aula (P2)

- [x] T017 [P] [US4] Criar `aula/gerar_excalidraw.mjs` e gerar `aula/aula-otimizacao.excalidraw`
- [x] T018 [P] [US4] Escrever `aula/roteiro.md` no estilo do autor

## Phase 7: Polish

- [x] T019 Escrever `README.md` (passo a passo, comandos, estrutura)
- [x] T020 Executar carga padrão (~50 M) e benchmark completo; registrar números no roteiro

## Dependencies

Setup → Foundational → US1 → (US2, US3) → US4 → Polish. US2 e US3 compartilham a validação (T016).

## Phase 8: Revisão 2026-11-30 – sem incremental e sem view

- [x] T021 Remover atualização incremental: comando `diario`, parâmetros `--de/--ate` e procedure por intervalo; `sp_gera_fat_cliente_mes()` recria a tabela inteira (CREATE TABLE AS paralelo)
- [x] T022 Trocar a view lenta por consulta SQL pura (`sql/02_consulta_lenta.sql`); remover `param_analise` e `fn_valida_equivalencia`; `validar`/`benchmark` leem o arquivo
- [x] T023 Atualizar spec, plan, research, data-model, contracts, quickstart, README, roteiro e desenho Excalidraw
- [x] T024 Re-executar benchmark e validação na carga de 50 M
