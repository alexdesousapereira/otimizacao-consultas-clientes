# Tasks: Aula de Otimização – Classificação de Clientes

**Input**: Design documents from `specs/001-otimizacao-churn-clientes/`

## Phase 1: Setup

- [x] T001 Criar `docker-compose.yml` e `.env.example` (serviços db e simulador, volume nomeado, jit=off)
- [x] T002 [P] Criar `simulador/Dockerfile` e `simulador/requirements.txt`
- [x] T003 [P] Criar `resultados/.gitkeep` e ajustar `.gitignore`

## Phase 2: Foundational

- [x] T004 Criar `sql/01_schema.sql` (cliente, produto, nf, nf_dev, param_analise, simulacao_parametro)
- [x] T005 Criar `sql/06_indices.sql` (PKs e índices pós-carga, idempotente)
- [x] T006 [P] Criar `simulador/simulador/config.py` e `simulador/simulador/db.py`

## Phase 3: User Story 1 – Ambiente com dados (P1) 🎯 MVP

- [x] T007 [US1] Implementar carga inicial vetorizada em `simulador/simulador/gerador.py`
- [x] T008 [US1] Implementar modo diário em `simulador/simulador/gerador.py`
- [x] T009 [US1] Implementar CLI (`carga-inicial`, `diario`, `status`) em `simulador/simulador/__main__.py`
- [x] T010 [US1] Validar: subir ambiente, carga de teste, status, diário

## Phase 4: User Story 2 – Consulta original lenta (P1)

- [x] T011 [US2] Criar `sql/02_view_lenta.sql` (vw_movimento + vw_classificacao_clientes_lenta)

## Phase 5: User Story 3 – Otimização (P1)

- [x] T012 [US3] Criar `sql/03_fat_cliente_mes.sql` (tabela + sp_gera_fat_cliente_mes)
- [x] T013 [US3] Criar `sql/04_classificacao.sql` (tabela + sp_classifica_clientes)
- [x] T014 [US3] Criar `sql/05_validacao.sql` (fn_valida_equivalencia)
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
