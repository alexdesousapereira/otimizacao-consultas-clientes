# Data Model

## Origem (detalhe)

| Tabela | Colunas | Chave / índices |
|--------|---------|-----------------|
| `cliente` | id_cliente int, nome text, uf char(2), segmento text, perfil text, dt_cadastro date, dt_inativacao date null | PK id_cliente |
| `produto` | id_produto int, descricao text, categoria text, preco numeric(12,2) | PK id_produto |
| `nf` | id_nf bigint, nr_item smallint, id_cliente int, id_produto int, dt_emissao date, qtd int, vl_unitario numeric(12,2), vl_total numeric(14,2) | PK (id_nf, nr_item); idx dt_emissao; idx id_cliente |
| `nf_dev` | id_dev bigint, id_nf bigint, nr_item smallint, id_cliente int, dt_devolucao date, qtd int, vl_total numeric(14,2) | PK id_dev; idx dt_devolucao; idx id_cliente |

## Controle

| Tabela | Uso |
|--------|-----|
| `param_analise` | 1 linha: `mes_analise date` (1º dia do mês) lida pela view lenta |
| `simulacao_parametro` | 1 linha: parâmetros JSON da carga (semente, volume, período, `a`) |

## Otimização

| Tabela | Colunas | Chave |
|--------|---------|-------|
| `fat_cliente_mes` | ano_mes date, id_cliente int, vl_faturado, vl_devolvido, vl_liquido numeric(16,2), qtd_itens int | PK (ano_mes, id_cliente) |
| `classificacao_cliente` | mes_analise date, id_cliente int, classificacao text, comprou_ta bool, comprou_tp bool, comprou_12m_antes bool, maior_sequencia smallint, dt_processamento timestamptz | PK (mes_analise, id_cliente) |

## Regras (M = mês de análise; "comprou" = líquido do mês > 0)

| Indicador | Janela |
|-----------|--------|
| comprou_ta | M-2 … M |
| comprou_tp | M-5 … M-3 |
| comprou_12m_antes | M-14 … M-3 |
| maior_sequencia | maior nº de meses consecutivos com compra em M-11 … M |

| Classificação | Condição (avaliada nesta ordem) |
|---------------|---------------------------------|
| PERDIDO | comprou_tp e não comprou_ta |
| NOVO | comprou_ta e não comprou_12m_antes |
| REATIVADO | comprou_ta e não comprou_tp e comprou_12m_antes |
| RECORRENTE | comprou_ta e comprou_tp e maior_sequencia ≥ 10 |
| ATIVO | comprou_ta e comprou_tp e maior_sequencia < 10 |

Universo: clientes com comprou_ta ou comprou_tp.
