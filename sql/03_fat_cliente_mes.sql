-- =====================================================================
-- PASSO 3 - DEPOIS (parte 1): tabela intermediária cliente x mês
--
-- Em vez de aplicar as regras sobre ~50 milhões de itens, consolidamos
-- o faturamento líquido por cliente e mês (~4 milhões de linhas).
-- A procedure recria a tabela INTEIRA a cada execução (carga completa).
--
--   CALL sp_gera_fat_cliente_mes();
-- =====================================================================

-- Remove a versão antiga (com intervalo de meses), se existir
DROP PROCEDURE IF EXISTS sp_gera_fat_cliente_mes(date, date);

CREATE TABLE IF NOT EXISTS fat_cliente_mes (
    ano_mes       date           NOT NULL,  -- 1º dia do mês
    id_cliente    integer        NOT NULL,
    vl_faturado   numeric(16,2)  NOT NULL,
    vl_devolvido  numeric(16,2)  NOT NULL,
    vl_liquido    numeric(16,2)  NOT NULL,
    qtd_itens     integer        NOT NULL,
    CONSTRAINT pk_fat_cliente_mes PRIMARY KEY (ano_mes, id_cliente)
);

CREATE OR REPLACE PROCEDURE sp_gera_fat_cliente_mes()
LANGUAGE plpgsql
AS $$
DECLARE
    v_linhas bigint;
BEGIN
    -- 0) Configuração só para esta carga (vale apenas dentro desta transação):
    --    libera o paralelismo e dá memória para agregar sem despejar em disco.
    PERFORM set_config('max_parallel_workers_per_gather', '6', true);
    PERFORM set_config('parallel_setup_cost', '0', true);
    PERFORM set_config('parallel_tuple_cost', '0', true);
    PERFORM set_config('work_mem', '256MB', true);

    -- 1) Recria do zero. CREATE TABLE AS permite paralelismo no PostgreSQL
    --    (INSERT ... SELECT não permite), então a leitura dos 50 M é dividida
    --    entre vários workers.
    DROP TABLE IF EXISTS fat_cliente_mes;

    CREATE TABLE fat_cliente_mes AS
    SELECT ano_mes,
           id_cliente,
           SUM(vl_faturado)::numeric(16,2)                     AS vl_faturado,
           SUM(vl_devolvido)::numeric(16,2)                    AS vl_devolvido,
           (SUM(vl_faturado) - SUM(vl_devolvido))::numeric(16,2) AS vl_liquido,
           SUM(qtd_itens)::integer                             AS qtd_itens
    FROM (
        -- 2) Uma única leitura de vendas e devoluções, já agregada por cliente/mês
        SELECT date_trunc('month', dt_emissao)::date AS ano_mes,
               id_cliente,
               SUM(vl_total)  AS vl_faturado,
               0::numeric     AS vl_devolvido,
               COUNT(*)       AS qtd_itens
        FROM nf
        GROUP BY 1, 2
        UNION ALL
        SELECT date_trunc('month', dt_devolucao)::date,
               id_cliente,
               0,
               SUM(vl_total),
               0
        FROM nf_dev
        GROUP BY 1, 2
    ) mov
    GROUP BY ano_mes, id_cliente
    -- 3) Grava ordenado pela chave: as linhas de um mesmo mês ficam juntas no disco,
    --    então ler "15 meses" vira leitura sequencial em vez de pular página por página.
    ORDER BY ano_mes, id_cliente;

    GET DIAGNOSTICS v_linhas = ROW_COUNT;

    ALTER TABLE fat_cliente_mes ADD CONSTRAINT pk_fat_cliente_mes PRIMARY KEY (ano_mes, id_cliente);
    ANALYZE fat_cliente_mes;

    RAISE NOTICE 'fat_cliente_mes: % linhas geradas', v_linhas;
END;
$$;
