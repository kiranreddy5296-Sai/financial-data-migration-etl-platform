-- ============================================================
-- Incremental Migration Watermark Control Table
-- Enterprise Financial Data Migration & ETL Platform
-- ============================================================

CREATE SCHEMA IF NOT EXISTS modern_banking;

CREATE TABLE IF NOT EXISTS modern_banking.etl_watermark
(
    watermark_id BIGSERIAL PRIMARY KEY,

    pipeline_name VARCHAR(100) NOT NULL,

    source_schema VARCHAR(100) NOT NULL,

    source_table VARCHAR(100) NOT NULL,

    watermark_column VARCHAR(100) NOT NULL,

    last_watermark TIMESTAMP,

    last_successful_run TIMESTAMPTZ,

    records_processed BIGINT NOT NULL DEFAULT 0,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_etl_watermark
        UNIQUE (pipeline_name, source_schema, source_table),

    CONSTRAINT chk_records_processed
        CHECK (records_processed >= 0)
);

-- Register customer incremental pipeline

INSERT INTO modern_banking.etl_watermark
(
    pipeline_name,
    source_schema,
    source_table,
    watermark_column
)
VALUES
(
    'CUSTOMER_INCREMENTAL_MIGRATION',
    'legacy_banking',
    'customers',
    'updated_at'
)
ON CONFLICT (pipeline_name, source_schema, source_table)
DO NOTHING;
