-- ============================================================
-- Enterprise Financial Data Migration & ETL Platform
-- Legacy Source Database Schema
-- ============================================================

CREATE SCHEMA IF NOT EXISTS legacy_banking;

-- ============================================================
-- CUSTOMERS
-- ============================================================

CREATE TABLE IF NOT EXISTS legacy_banking.customers (
    customer_id        BIGINT PRIMARY KEY,
    first_name         VARCHAR(100),
    last_name          VARCHAR(100),
    date_of_birth      DATE,
    email              VARCHAR(255),
    phone_number       VARCHAR(30),
    country_code       VARCHAR(3),
    customer_status    VARCHAR(20),
    created_at         TIMESTAMP,
    updated_at         TIMESTAMP
);

-- ============================================================
-- ACCOUNTS
-- ============================================================

CREATE TABLE IF NOT EXISTS legacy_banking.accounts (
    account_id         BIGINT PRIMARY KEY,
    customer_id        BIGINT,
    account_type       VARCHAR(50),
    currency_code      VARCHAR(3),
    account_status     VARCHAR(20),
    current_balance    NUMERIC(18,2),
    opened_date        DATE,
    closed_date        DATE,
    updated_at         TIMESTAMP
);

-- ============================================================
-- TRANSACTIONS
-- ============================================================

CREATE TABLE IF NOT EXISTS legacy_banking.transactions (
    transaction_id     BIGINT PRIMARY KEY,
    account_id         BIGINT,
    transaction_type   VARCHAR(50),
    transaction_amount NUMERIC(18,2),
    currency_code      VARCHAR(3),
    transaction_date   TIMESTAMP,
    transaction_status VARCHAR(20),
    reference_number   VARCHAR(100),
    updated_at         TIMESTAMP
);

-- ============================================================
-- SECURITIES
-- ============================================================

CREATE TABLE IF NOT EXISTS legacy_banking.securities (
    security_id        BIGINT PRIMARY KEY,
    symbol             VARCHAR(20),
    security_name      VARCHAR(255),
    security_type      VARCHAR(50),
    exchange_code      VARCHAR(20),
    currency_code      VARCHAR(3),
    updated_at         TIMESTAMP
);

-- ============================================================
-- TRADES
-- ============================================================

CREATE TABLE IF NOT EXISTS legacy_banking.trades (
    trade_id           BIGINT PRIMARY KEY,
    account_id         BIGINT,
    security_id        BIGINT,
    trade_type         VARCHAR(10),
    quantity           NUMERIC(18,4),
    price              NUMERIC(18,4),
    trade_amount       NUMERIC(18,2),
    trade_date         TIMESTAMP,
    settlement_date    DATE,
    trade_status       VARCHAR(20),
    updated_at         TIMESTAMP
);

-- ============================================================
-- POSITIONS
-- ============================================================

CREATE TABLE IF NOT EXISTS legacy_banking.positions (
    position_id        BIGINT PRIMARY KEY,
    account_id         BIGINT,
    security_id        BIGINT,
    quantity           NUMERIC(18,4),
    average_cost       NUMERIC(18,4),
    market_value       NUMERIC(18,2),
    position_date      DATE,
    updated_at         TIMESTAMP
);