-- =====================================================================
-- PASSO 2 - ANTES: a consulta original (lenta)
--
-- As regras de negócio são aplicadas DIRETO no nível mais detalhado:
-- cada regra (trimestre atual, trimestre anterior, histórico de 12 meses,
-- sequência de meses) faz a sua própria leitura de milhões de itens de
-- nota + devoluções, agrega por cliente/mês e só depois classifica.
--
-- Mês de análise: tabela param_analise (view não recebe parâmetro).
--   UPDATE param_analise SET mes_analise = DATE '2026-10-01';
--   SELECT classificacao, count(*) FROM vw_classificacao_clientes_lenta GROUP BY 1;
--
-- Janelas (M = mês de análise):
--   TA  (trimestre de análise) ......... M-2  até M
--   TP  (trimestre anterior) ........... M-5  até M-3
--   12M (12 meses antes do TA) ......... M-14 até M-3
--   SEQ (janela da recorrência) ........ M-11 até M
-- "Comprou no mês" = (notas - devoluções) do cliente no mês > 0
-- =====================================================================

-- Movimento no detalhe: venda soma, devolução subtrai (no mês da devolução)
CREATE OR REPLACE VIEW vw_movimento AS
SELECT id_cliente, dt_emissao AS dt_movimento, vl_total AS valor
FROM nf
UNION ALL
SELECT id_cliente, dt_devolucao AS dt_movimento, -vl_total AS valor
FROM nf_dev;

CREATE OR REPLACE VIEW vw_classificacao_clientes_lenta AS
WITH p AS (
    SELECT mes_analise,
           (mes_analise - interval '2 months')::date  AS ta_ini,
           (mes_analise + interval '1 month')::date   AS ta_fim,   -- exclusivo
           (mes_analise - interval '5 months')::date  AS tp_ini,
           (mes_analise - interval '14 months')::date AS h12_ini,
           (mes_analise - interval '11 months')::date AS seq_ini
    FROM param_analise
    WHERE id = 1
),
-- Regra A: comprou no trimestre de análise? (leitura 1 do detalhe)
cli_ta AS (
    SELECT DISTINCT x.id_cliente
    FROM (
        SELECT mv.id_cliente, date_trunc('month', mv.dt_movimento)::date AS mes
        FROM vw_movimento mv
        CROSS JOIN p
        WHERE mv.dt_movimento >= p.ta_ini AND mv.dt_movimento < p.ta_fim
        GROUP BY mv.id_cliente, date_trunc('month', mv.dt_movimento)::date
        HAVING SUM(mv.valor) > 0
    ) x
),
-- Regra B: comprou no trimestre anterior? (leitura 2 do detalhe)
cli_tp AS (
    SELECT DISTINCT x.id_cliente
    FROM (
        SELECT mv.id_cliente, date_trunc('month', mv.dt_movimento)::date AS mes
        FROM vw_movimento mv
        CROSS JOIN p
        WHERE mv.dt_movimento >= p.tp_ini AND mv.dt_movimento < p.ta_ini
        GROUP BY mv.id_cliente, date_trunc('month', mv.dt_movimento)::date
        HAVING SUM(mv.valor) > 0
    ) x
),
-- Regra C: comprou nos 12 meses antes do TA? (leitura 3 do detalhe)
cli_12m AS (
    SELECT DISTINCT x.id_cliente
    FROM (
        SELECT mv.id_cliente, date_trunc('month', mv.dt_movimento)::date AS mes
        FROM vw_movimento mv
        CROSS JOIN p
        WHERE mv.dt_movimento >= p.h12_ini AND mv.dt_movimento < p.ta_ini
        GROUP BY mv.id_cliente, date_trunc('month', mv.dt_movimento)::date
        HAVING SUM(mv.valor) > 0
    ) x
),
-- Regra D: meses com compra na janela de 12 meses (leitura 4 do detalhe)
meses_compra AS (
    SELECT mv.id_cliente, date_trunc('month', mv.dt_movimento)::date AS mes
    FROM vw_movimento mv
    CROSS JOIN p
    WHERE mv.dt_movimento >= p.seq_ini AND mv.dt_movimento < p.ta_fim
    GROUP BY mv.id_cliente, date_trunc('month', mv.dt_movimento)::date
    HAVING SUM(mv.valor) > 0
),
-- "Gaps and islands": meses consecutivos têm o mesmo (nº do mês - row_number)
ilhas AS (
    SELECT id_cliente,
           (extract(year FROM mes) * 12 + extract(month FROM mes))::int
             - row_number() OVER (PARTITION BY id_cliente ORDER BY mes)::int AS grupo
    FROM meses_compra
),
sequencia AS (
    SELECT id_cliente, max(qtd) AS maior_sequencia
    FROM (SELECT id_cliente, grupo, count(*) AS qtd FROM ilhas GROUP BY id_cliente, grupo) s
    GROUP BY id_cliente
),
universo AS (
    SELECT id_cliente FROM cli_ta
    UNION
    SELECT id_cliente FROM cli_tp
)
SELECT p.mes_analise,
       u.id_cliente,
       CASE
           WHEN tp.id_cliente IS NOT NULL AND ta.id_cliente IS NULL THEN 'PERDIDO'
           WHEN h.id_cliente IS NULL                                 THEN 'NOVO'
           WHEN tp.id_cliente IS NULL                                THEN 'REATIVADO'
           WHEN COALESCE(s.maior_sequencia, 0) >= 10                 THEN 'RECORRENTE'
           ELSE 'ATIVO'
       END                                   AS classificacao,
       (ta.id_cliente IS NOT NULL)           AS comprou_ta,
       (tp.id_cliente IS NOT NULL)           AS comprou_tp,
       (h.id_cliente  IS NOT NULL)           AS comprou_12m_antes,
       COALESCE(s.maior_sequencia, 0)::smallint AS maior_sequencia
FROM universo u
CROSS JOIN p
LEFT JOIN cli_ta    ta ON ta.id_cliente = u.id_cliente
LEFT JOIN cli_tp    tp ON tp.id_cliente = u.id_cliente
LEFT JOIN cli_12m   h  ON h.id_cliente  = u.id_cliente
LEFT JOIN sequencia s  ON s.id_cliente  = u.id_cliente;
