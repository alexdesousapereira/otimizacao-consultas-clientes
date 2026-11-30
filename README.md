# Otimização de Consulta – Clientes Novos, Recorrentes e Perdidos

Material do vídeo do YouTube: um case real em que uma consulta de classificação de clientes (churn)
levava mais de 1 hora e passou a rodar em segundos, sem mudar a regra de negócio.

- **Antes**: view que aplica as regras direto em ~50 milhões de itens de nota fiscal.
- **Depois**: procedure que consolida o faturamento por cliente e mês em uma tabela intermediária +
  procedure que classifica a partir dela.

## Pré-requisitos

- Docker Desktop (com ~8 GB de RAM e ~10 GB de disco livres)
- Node.js, só se quiser gerar o desenho de novo

## Passo a passo

```bash
# 1. sobe o PostgreSQL (o schema é criado automaticamente pelos scripts de sql/)
docker compose up -d db

# 2. gera a base (~50 M itens, 200 mil clientes, 36 meses). Leva ~10 min.
docker compose run --rm simulador carga-inicial
#    teste rápido: --linhas 2000000 --clientes 20000   |   recriar: --forcar

# 3. confere volumes
docker compose run --rm simulador status

# 4. DEPOIS (parte 1): tabela intermediária cliente x mês
docker compose run --rm simulador consolidar

# 5. DEPOIS (parte 2): classificação do mês
docker compose run --rm simulador classificar --mes 2026-10

# 6. prova de equivalência: view lenta x procedure (espera-se 0 diferenças)
docker compose run --rm simulador validar --mes 2026-10

# 7. benchmark antes x depois -> resultados/benchmark_2026-10.md
docker compose run --rm simulador benchmark --mes 2026-10

# 8. rotina diária: gera o próximo dia e reprocessa só o mês afetado
docker compose run --rm simulador diario --dias 1 --consolidar
```

Conectar com um cliente SQL (DBeaver, psql, etc.): `localhost:5433`, banco `comercial`,
usuário `aula`, senha `aula123` (altere em `.env`, veja `.env.example`).

```sql
-- ANTES
UPDATE param_analise SET mes_analise = DATE '2026-10-01';
SELECT classificacao, count(*) FROM vw_classificacao_clientes_lenta GROUP BY 1;

-- DEPOIS
CALL sp_gera_fat_cliente_mes(DATE '2026-10-01', DATE '2026-10-01');
CALL sp_classifica_clientes(DATE '2026-10-01');
SELECT classificacao, count(*) FROM classificacao_cliente WHERE mes_analise = DATE '2026-10-01' GROUP BY 1;

-- PROVA
SELECT * FROM fn_valida_equivalencia(DATE '2026-10-01');
```

## Regras de negócio

M = mês analisado. "Comprou no mês" = (notas − devoluções) do cliente no mês > 0.

| Tipo | Regra |
|------|-------|
| PERDIDO | comprou no trimestre anterior (M-5…M-3) e não comprou no trimestre de análise (M-2…M) |
| NOVO | comprou no trimestre de análise e nada nos 12 meses anteriores a ele (M-14…M-3) |
| REATIVADO | comprou no trimestre de análise, não no anterior, mas comprou nos 12 meses antes |
| RECORRENTE | comprou nos dois trimestres e tem ≥ 10 meses seguidos de compra em M-11…M |
| ATIVO | comprou nos dois trimestres sem atingir 10 meses seguidos |

## Estrutura

```text
docker-compose.yml        banco (PostgreSQL 16) + simulador (Python)
sql/01_schema.sql         PASSO 1 – tabelas de origem (cliente, produto, nf, nf_dev)
sql/02_view_lenta.sql     PASSO 2 – ANTES: vw_classificacao_clientes_lenta
sql/03_fat_cliente_mes.sql PASSO 3 – DEPOIS: tabela intermediária + sp_gera_fat_cliente_mes
sql/04_classificacao.sql  PASSO 4 – DEPOIS: sp_classifica_clientes
sql/05_validacao.sql      PASSO 5 – prova: fn_valida_equivalencia
sql/06_indices.sql        índices da base de origem (criados após a carga)
simulador/                gerador de dados + benchmark (CLI)
aula/roteiro.md           roteiro de gravação
aula/aula-otimizacao.excalidraw  desenho passo a passo (abrir em excalidraw.com)
specs/                    especificação Spec Kit (spec, plano, tarefas)
```

## Limpar tudo

```bash
docker compose down -v   # remove containers e o volume com os dados
```
