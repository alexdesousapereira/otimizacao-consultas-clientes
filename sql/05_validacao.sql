-- =====================================================================
-- PASSO 5 - Prova de que a otimização NÃO mudou a regra de negócio
--
-- Executa a view lenta para o mês, compara com classificacao_cliente
-- nos dois sentidos (EXCEPT) e devolve quantas linhas diferem.
-- Resultado esperado: 0 e 0.
--
--   CALL sp_classifica_clientes(DATE '2026-10-01');
--   SELECT * FROM fn_valida_equivalencia(DATE '2026-10-01');
-- =====================================================================

CREATE OR REPLACE FUNCTION fn_valida_equivalencia(p_mes_analise date)
RETURNS TABLE (comparacao text, qtd_diferencas bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_mes date := date_trunc('month', p_mes_analise)::date;
BEGIN
    UPDATE param_analise SET mes_analise = v_mes WHERE id = 1;

    DROP TABLE IF EXISTS tmp_resultado_lento;
    CREATE TEMP TABLE tmp_resultado_lento AS
    SELECT mes_analise, id_cliente, classificacao,
           comprou_ta, comprou_tp, comprou_12m_antes, maior_sequencia
    FROM vw_classificacao_clientes_lenta;

    DROP TABLE IF EXISTS tmp_resultado_otimizado;
    CREATE TEMP TABLE tmp_resultado_otimizado AS
    SELECT mes_analise, id_cliente, classificacao,
           comprou_ta, comprou_tp, comprou_12m_antes, maior_sequencia
    FROM classificacao_cliente
    WHERE mes_analise = v_mes;

    RETURN QUERY
    SELECT 'so_na_view_lenta'::text,
           (SELECT count(*) FROM (TABLE tmp_resultado_lento EXCEPT TABLE tmp_resultado_otimizado) a)
    UNION ALL
    SELECT 'so_na_procedure'::text,
           (SELECT count(*) FROM (TABLE tmp_resultado_otimizado EXCEPT TABLE tmp_resultado_lento) b)
    UNION ALL
    SELECT 'total_view_lenta'::text, (SELECT count(*) FROM tmp_resultado_lento)
    UNION ALL
    SELECT 'total_procedure'::text,  (SELECT count(*) FROM tmp_resultado_otimizado);
END;
$$;
