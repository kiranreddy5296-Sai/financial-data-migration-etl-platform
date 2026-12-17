-- ============================================================
-- Modern Financial Platform - Target Schema
-- ============================================================

CREATE SCHEMA IF NOT EXISTS modern_banking;

-- ============================================================
-- Customers
-- ============================================================

CREATE TABLE IF NOT EXISTS modern_banking.customers (
    customer_id BIGINT PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    date_of_birth DATE,
    email VARCHAR(255),
    phone_number VARCHAR(30),
    country_code VARCHAR(3) NOT NULL,
    customer_status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    migrated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- Customer Rejects
-- Stores records that cannot safely migrate to the target
-- ============================================================

CREATE TABLE IF NOT EXISTS modern_banking.customer_rejects (
    reject_id BIGSERIAL PRIMARY KEY,
    customer_id BIGINT,
    rejection_reason VARCHAR(500) NOT NULL,
    rejection_code VARCHAR(50) NOT NULL,
    rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- Migration Audit
-- One record represents one migration execution
-- ============================================================

CREATE TABLE IF NOT EXISTS modern_banking.migration_audit (
    run_id BIGSERIAL PRIMARY KEY,
    pipeline_name VARCHAR(100) NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    source_count BIGINT,
    target_count BIGINT,
    rejected_count BIGINT,
    status VARCHAR(20) NOT NULL,
    error_message TEXT
);