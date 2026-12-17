CREATE SCHEMA IF NOT EXISTS modern_banking;

CREATE TABLE IF NOT EXISTS modern_banking.reconciliation_results (
    reconciliation_id BIGSERIAL PRIMARY KEY,
    run_id BIGINT,
    table_name VARCHAR(100) NOT NULL,

    source_count BIGINT NOT NULL,
    target_count BIGINT NOT NULL,
    rejected_count BIGINT DEFAULT 0,

    missing_key_count BIGINT DEFAULT 0,
    extra_key_count BIGINT DEFAULT 0,

    hash_match_count BIGINT DEFAULT 0,
    hash_mismatch_count BIGINT DEFAULT 0,

    reconciliation_status VARCHAR(20) NOT NULL,

    reconciled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);