# Research: Aula de Otimização – Classificação de Clientes

## Banco de dados

- **Decision**: PostgreSQL 16 (imagem oficial `postgres:16`).
- **Rationale**: suporta procedures (`CREATE PROCEDURE`), window functions para "gaps and islands",
  `COPY` rápido para carga massiva, EXPLAIN ANALYZE para mostrar no vídeo; gratuito e leve.
- **Alternatives**: SQL Server (imagem pesada, licença dev), MySQL (procedures/CTEs menos didáticos).

## Geração de 50 M de linhas

- **Decision**: numpy vetorizado, gerado mês a mês (~1,4 M linhas por lote), enviado via
  `COPY ... FROM STDIN` (psycopg 3) com texto TSV produzido por pandas; tabelas sem índices
  durante a carga, índices/PKs criados ao final (`05_indices.sql`).
- **Rationale**: inserts linha a linha levariam horas; COPY + índices depois é a prática padrão.
- **Alternatives**: `generate_series` puro em SQL (rápido, mas o requisito pede simulador Python).

## Perfis de cliente (para gerar os 5 tipos)

- **Decision**: cada cliente recebe um perfil com probabilidade mensal de compra e janela de vida:
  `fiel` (25%, p=0,95), `regular` (30%, p=0,60), `ocasional` (25%, p=0,20),
  `churn` (10%, p=0,85 até um mês de saída), `novo` (10%, p=0,85 a partir de um mês de entrada).
  Nº de notas por cliente-mês ativo = 1 + Poisson(a), itens por nota = 1 + Poisson(4); `a` é
  calibrado para atingir o volume-alvo. Devoluções: ~5% dos itens, até 45 dias após a emissão.
- **Rationale**: garante clientes com ≥10 meses seguidos (recorrentes), entradas (novos),
  saídas (perdidos) e intermitentes (reativados/ativos).

## Sem atualização incremental

- **Decision**: não há modo diário nem reprocessamento por intervalo; a base é gerada em carga
  completa e `fat_cliente_mes` é recriada inteira a cada execução.
- **Rationale**: decisão do autor para manter a aula focada na comparação antes × depois.

## Forma da consulta "original"

- **Decision**: arquivo SQL puro (`sql/02_consulta_lenta.sql`), sem view: o mês de análise é um
  literal em uma linha marcada (`<<<`) e cada regra faz uma varredura própria no detalhe
  (CTE `movimento AS NOT MATERIALIZED` = nf UNION ALL −nf_dev), inclusive a sequência de meses.
- **Rationale**: o autor roda a consulta diretamente para testar; reproduz o padrão do case real.
  O CLI reaproveita o mesmo arquivo trocando o literal do mês.

## Otimização

- **Decision**: `sp_gera_fat_cliente_mes()` recria `fat_cliente_mes` com CREATE TABLE AS (INSERT ...
  SELECT não usa paralelismo no PostgreSQL), ordenada por `(ano_mes, id_cliente)` e com PK criada
  depois, com paralelismo e `work_mem` liberados via `set_config` local (sem isso: ~2 min 50 s, com
  despejo de 1,4 GB em disco; com: ~1 min); `sp_classifica_clientes(mes)` lê só 15 meses da tabela consolidada em uma única passada.
- **Rationale**: reduz ~50 M linhas para ~4 M e cada classificação lê ~1,7 M linhas.

## Medição

- **Decision**: benchmark em Python mede a consulta lenta (`EXPLAIN ANALYZE` do arquivo) vs `CALL`s, com
  `jit=off` e `EXPLAIN (ANALYZE, BUFFERS)` salvo em `resultados/`.
