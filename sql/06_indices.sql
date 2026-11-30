-- =====================================================================
-- Índices "de produção" da base de origem.
-- São os índices que já existiam no cenário real: mesmo com eles,
-- a consulta original continuava lenta. Executado pelo simulador
-- ao final da carga inicial (criar índice depois do COPY é bem mais rápido).
-- =====================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_cliente') THEN
        ALTER TABLE cliente ADD CONSTRAINT pk_cliente PRIMARY KEY (id_cliente);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_produto') THEN
        ALTER TABLE produto ADD CONSTRAINT pk_produto PRIMARY KEY (id_produto);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_nf') THEN
        ALTER TABLE nf ADD CONSTRAINT pk_nf PRIMARY KEY (id_nf, nr_item);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'pk_nf_dev') THEN
        ALTER TABLE nf_dev ADD CONSTRAINT pk_nf_dev PRIMARY KEY (id_dev);
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS ix_nf_dt_emissao      ON nf (dt_emissao);
CREATE INDEX IF NOT EXISTS ix_nf_id_cliente      ON nf (id_cliente);
CREATE INDEX IF NOT EXISTS ix_nf_dev_dt_devolucao ON nf_dev (dt_devolucao);
CREATE INDEX IF NOT EXISTS ix_nf_dev_id_cliente  ON nf_dev (id_cliente);
