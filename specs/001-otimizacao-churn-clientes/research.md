# Research: Aula de Otimização – Classificação de Clientes

## Banco de dados

- **Decision**: PostgreSQL 16 (imagem oficial `postgres:16`).
- **Rationale**: suporta procedures (`CREATE PROCEDURE`), window functions para "gaps and islands",
  `COPY` rápido para carga massiva, EXPLAIN ANALYZE para mostrar no vídeo; gratuito e leve.
- **Alternatives**: SQL Server (imagem pesada, licença dev), MySQL (procedures/CTEs menos didáticos).

## Geração de 50 M de linhas

- **Decision**: numpy vetorizado, gerado mês a mês (~1,4 M linhas por lote), enviado via
  `COPY ... FROM STDIN` (psycopg 3) com texto TSV produzido por pandas; tabelas sem índices
  durante a carga, índices/PKs criados ao final (`06_indices.sql`).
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

## Modo diário

- **Decision**: parâmetros da carga gravados em `simulacao_parametro`; o modo diário gera o dia
  seguinte ao maior `dt_emissao` usando a mesma probabilidade diária por perfil e semente
  `seed + ordinal do dia`; devoluções do dia são sorteadas em SQL (`setseed`) entre itens dos
  últimos 30 dias.

## Forma da consulta "original"

- **Decision**: view que lê `param_analise` (mês de análise) e aplica cada regra com uma varredura
  própria no detalhe (`vw_movimento` = nf UNION ALL −nf_dev), inclusive a sequência de meses.
- **Rationale**: reproduz o padrão do case real (regra direto no detalhe, várias leituras dos
  milhões de linhas). View não aceita parâmetro, por isso a tabela de parâmetro.

## Otimização

- **Decision**: `fat_cliente_mes` (PK `ano_mes, id_cliente`) alimentada por
  `sp_gera_fat_cliente_mes(ini, fim)` (delete + insert do intervalo, incremental);
  `sp_classifica_clientes(mes)` lê só 15 meses da tabela consolidada em uma única passada.
- **Rationale**: reduz ~50 M linhas para ~4 M e cada classificação lê ~1,7 M linhas.

## Medição

- **Decision**: benchmark em Python mede `CREATE TEMP TABLE AS SELECT * FROM view` vs `CALL`s, com
  `jit=off` e `EXPLAIN (ANALYZE, BUFFERS)` salvo em `resultados/`.
