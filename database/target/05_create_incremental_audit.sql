-- ============================================================
-- Incremental Migration Audit Framework
-- Enterprise Financial Data Migration & ETL Platform
-- ============================================================

CREATE TABLE IF NOT EXISTS modern_banking.incremental_audit
(
    run_id BIGSERIAL PRIMARY KEY,

    pipeline_name VARCHAR(100) NOT NULL,

    previous_watermark TIMESTAMP,

    new_watermark TIMESTAMP,

    source_count BIGINT NOT NULL DEFAULT 0,

    accepted_count BIGINT NOT NULL DEFAULT 0,

    rejected_count BIGINT NOT NULL DEFAULT 0,

    affected_count BIGINT NOT NULL DEFAULT 0,

    skipped_count BIGINT NOT NULL DEFAULT 0,

    start_time TIMESTAMPTZ NOT NULL,

    end_time TIMESTAMPTZ NOT NULL,

    status VARCHAR(20) NOT NULL,

    error_message TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_incremental_status
        CHECK (
            status IN (
                'SUCCESS',
                'FAILED',
                'NO_CHANGES'
            )
        ),

    CONSTRAINT chk_incremental_counts
        CHECK (
            source_count >= 0
            AND accepted_count >= 0
            AND rejected_count >= 0
            AND affected_count >= 0
            AND skipped_count >= 0
        ),

    CONSTRAINT chk_incremental_duration
        CHECK (end_time >= start_time),

    CONSTRAINT chk_successful_incremental_counts
        CHECK (
            status = 'FAILED'
            OR (
                source_count = accepted_count + rejected_count
                AND accepted_count = affected_count + skipped_count
            )
        )
);

CREATE INDEX IF NOT EXISTS idx_incremental_audit_pipeline
ON modern_banking.incremental_audit
(
    pipeline_name,
    start_time DESC
);
