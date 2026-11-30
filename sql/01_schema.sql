-- =====================================================================
-- PASSO 1 - Base de origem (o "mundo real" do case)
-- Tabelas no nível mais detalhado: item de nota fiscal e item devolvido.
-- PKs e índices ficam em 06_indices.sql (criados depois da carga massiva).
-- =====================================================================

CREATE TABLE IF NOT EXISTS cliente (
    id_cliente     integer     NOT NULL,
    nome           text        NOT NULL,
    uf             char(2)     NOT NULL,
    segmento       text        NOT NULL,
    perfil         text        NOT NULL,  -- perfil usado só pelo simulador (fiel, regular, ...)
    dt_cadastro    date        NOT NULL,
    dt_inativacao  date                   -- quando o simulador "para" de gerar compras
);

CREATE TABLE IF NOT EXISTS produto (
    id_produto  integer        NOT NULL,
    descricao   text           NOT NULL,
    categoria   text           NOT NULL,
    preco       numeric(12,2)  NOT NULL
);

-- Item de nota fiscal de venda (~50 milhões de linhas)
CREATE TABLE IF NOT EXISTS nf (
    id_nf        bigint         NOT NULL,
    nr_item      smallint       NOT NULL,
    id_cliente   integer        NOT NULL,
    id_produto   integer        NOT NULL,
    dt_emissao   date           NOT NULL,
    qtd          integer        NOT NULL,
    vl_unitario  numeric(12,2)  NOT NULL,
    vl_total     numeric(14,2)  NOT NULL
);

-- Item devolvido (nf_dev) - reduz o faturamento no mês da devolução
CREATE TABLE IF NOT EXISTS nf_dev (
    id_dev        bigint         NOT NULL,
    id_nf         bigint         NOT NULL,
    nr_item       smallint       NOT NULL,
    id_cliente    integer        NOT NULL,
    dt_devolucao  date           NOT NULL,
    qtd           integer        NOT NULL,
    vl_total      numeric(14,2)  NOT NULL
);

-- Mês de análise usado pela view "original" (view não recebe parâmetro)
CREATE TABLE IF NOT EXISTS param_analise (
    id           smallint PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    mes_analise  date NOT NULL CHECK (mes_analise = date_trunc('month', mes_analise)::date)
);
INSERT INTO param_analise (id, mes_analise) VALUES (1, DATE '2026-10-01')
ON CONFLICT (id) DO NOTHING;

-- Parâmetros da última carga do simulador (permite o modo diário reproduzível)
CREATE TABLE IF NOT EXISTS simulacao_parametro (
    id          smallint PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    parametros  jsonb       NOT NULL,
    criado_em   timestamptz NOT NULL DEFAULT now()
);
