-- =====================================================================
-- PASSO 4 - DEPOIS (parte 2): classificação sobre a tabela intermediária
--
-- Mesmas regras da consulta lenta (02), mas lendo só 15 meses de fat_cliente_mes
-- em UMA passada (bool_or com filtro por janela) e gravando o resultado.
--
--   CALL sp_classifica_clientes(DATE '2026-10-01');
--   SELECT classificacao, count(*) FROM classificacao_cliente
--   WHERE mes_analise = DATE '2026-10-01' GROUP BY 1;
-- =====================================================================

CREATE TABLE IF NOT EXISTS classificacao_cliente (
    mes_analise        date        NOT NULL,
    id_cliente         integer     NOT NULL,
    classificacao      text        NOT NULL
        CHECK (classificacao IN ('NOVO', 'RECORRENTE', 'PERDIDO', 'REATIVADO', 'ATIVO')),
    comprou_ta         boolean     NOT NULL,
    comprou_tp         boolean     NOT NULL,
    comprou_12m_antes  boolean     NOT NULL,
    maior_sequencia    smallint    NOT NULL,
    dt_processamento   timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_classificacao_cliente PRIMARY KEY (mes_analise, id_cliente)
);

CREATE OR REPLACE PROCEDURE sp_classifica_clientes(p_mes_analise date)
LANGUAGE plpgsql
AS $$
DECLARE
    v_mes     date := date_trunc('month', p_mes_analise)::date;
    v_ta_ini  date := (date_trunc('month', p_mes_analise) - interval '2 months')::date;
    v_tp_ini  date := (date_trunc('month', p_mes_analise) - interval '5 months')::date;
    v_h12_ini date := (date_trunc('month', p_mes_analise) - interval '14 months')::date;
    v_seq_ini date := (date_trunc('month', p_mes_analise) - interval '11 months')::date;
    v_linhas  bigint;
BEGIN
    DELETE FROM classificacao_cliente WHERE mes_analise = v_mes;

    INSERT INTO classificacao_cliente
        (mes_analise, id_cliente, classificacao, comprou_ta, comprou_tp, comprou_12m_antes, maior_sequencia)
    WITH meses_compra AS (               -- só meses com líquido > 0, só 15 meses
        SELECT id_cliente, ano_mes
        FROM fat_cliente_mes
        WHERE ano_mes >= v_h12_ini
          AND ano_mes <= v_mes
          AND vl_liquido > 0
    ),
    indicadores AS (                     -- todas as janelas numa leitura só
        SELECT id_cliente,
               bool_or(ano_mes >= v_ta_ini)                        AS comprou_ta,
               bool_or(ano_mes >= v_tp_ini AND ano_mes < v_ta_ini) AS comprou_tp,
               bool_or(ano_mes < v_ta_ini)                         AS comprou_12m_antes
        FROM meses_compra
        GROUP BY id_cliente
    ),
    ilhas AS (                           -- gaps and islands na janela de 12 meses
        SELECT id_cliente,
               (extract(year FROM ano_mes) * 12 + extract(month FROM ano_mes))::int
                 - row_number() OVER (PARTITION BY id_cliente ORDER BY ano_mes)::int AS grupo
        FROM meses_compra
        WHERE ano_mes >= v_seq_ini
    ),
    sequencia AS (
        SELECT id_cliente, max(qtd) AS maior_sequencia
        FROM (SELECT id_cliente, grupo, count(*) AS qtd FROM ilhas GROUP BY id_cliente, grupo) s
        GROUP BY id_cliente
    )
    SELECT v_mes,
           i.id_cliente,
           CASE
               WHEN i.comprou_tp AND NOT i.comprou_ta          THEN 'PERDIDO'
               WHEN NOT i.comprou_12m_antes                     THEN 'NOVO'
               WHEN NOT i.comprou_tp                            THEN 'REATIVADO'
               WHEN COALESCE(s.maior_sequencia, 0) >= 10        THEN 'RECORRENTE'
               ELSE 'ATIVO'
           END,
           i.comprou_ta,
           i.comprou_tp,
           i.comprou_12m_antes,
           COALESCE(s.maior_sequencia, 0)::smallint
    FROM indicadores i
    LEFT JOIN sequencia s ON s.id_cliente = i.id_cliente
    WHERE i.comprou_ta OR i.comprou_tp;

    GET DIAGNOSTICS v_linhas = ROW_COUNT;
    RAISE NOTICE 'classificacao_cliente: % clientes classificados em %', v_linhas, v_mes;
END;
$$;
