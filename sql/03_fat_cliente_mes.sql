-- =====================================================================
-- PASSO 3 - DEPOIS (parte 1): tabela intermediária cliente x mês
--
-- Em vez de aplicar as regras sobre ~50 milhões de itens, consolidamos
-- UMA vez o faturamento líquido por cliente e mês (~4 milhões de linhas).
-- A procedure é incremental: reprocessa só o intervalo de meses pedido.
--
--   CALL sp_gera_fat_cliente_mes(DATE '2023-12-01', DATE '2026-11-01'); -- carga completa
--   CALL sp_gera_fat_cliente_mes(DATE '2026-11-01', DATE '2026-11-01'); -- só o mês atual
-- =====================================================================

CREATE TABLE IF NOT EXISTS fat_cliente_mes (
    ano_mes       date           NOT NULL,  -- 1º dia do mês
    id_cliente    integer        NOT NULL,
    vl_faturado   numeric(16,2)  NOT NULL DEFAULT 0,
    vl_devolvido  numeric(16,2)  NOT NULL DEFAULT 0,
    vl_liquido    numeric(16,2)  NOT NULL DEFAULT 0,
    qtd_itens     integer        NOT NULL DEFAULT 0,
    CONSTRAINT pk_fat_cliente_mes PRIMARY KEY (ano_mes, id_cliente)
);

CREATE OR REPLACE PROCEDURE sp_gera_fat_cliente_mes(p_mes_ini date, p_mes_fim date)
LANGUAGE plpgsql
AS $$
DECLARE
    v_ini    date := date_trunc('month', p_mes_ini)::date;
    v_fim    date := (date_trunc('month', p_mes_fim) + interval '1 month')::date; -- exclusivo
    v_linhas bigint;
BEGIN
    IF v_ini >= v_fim THEN
        RAISE EXCEPTION 'Intervalo inválido: % a %', p_mes_ini, p_mes_fim;
    END IF;

    -- 1) Apaga o intervalo (idempotente: pode rodar quantas vezes quiser)
    DELETE FROM fat_cliente_mes WHERE ano_mes >= v_ini AND ano_mes < v_fim;

    -- 2) Consolida vendas e devoluções por cliente/mês em uma única passada
    INSERT INTO fat_cliente_mes (ano_mes, id_cliente, vl_faturado, vl_devolvido, vl_liquido, qtd_itens)
    SELECT ano_mes,
           id_cliente,
           SUM(vl_faturado),
           SUM(vl_devolvido),
           SUM(vl_faturado) - SUM(vl_devolvido),
           SUM(qtd_itens)
    FROM (
        SELECT date_trunc('month', dt_emissao)::date AS ano_mes,
               id_cliente,
               SUM(vl_total)  AS vl_faturado,
               0::numeric     AS vl_devolvido,
               COUNT(*)       AS qtd_itens
        FROM nf
        WHERE dt_emissao >= v_ini AND dt_emissao < v_fim
        GROUP BY 1, 2
        UNION ALL
        SELECT date_trunc('month', dt_devolucao)::date,
               id_cliente,
               0,
               SUM(vl_total),
               0
        FROM nf_dev
        WHERE dt_devolucao >= v_ini AND dt_devolucao < v_fim
        GROUP BY 1, 2
    ) mov
    GROUP BY ano_mes, id_cliente
    -- Grava ordenado pela chave: as linhas de um mesmo mês ficam juntas no disco,
    -- então ler "15 meses" vira leitura sequencial em vez de pular página por página.
    ORDER BY ano_mes, id_cliente;

    GET DIAGNOSTICS v_linhas = ROW_COUNT;
    RAISE NOTICE 'fat_cliente_mes: % linhas geradas para % a %', v_linhas, v_ini, v_fim - 1;
END;
$$;
