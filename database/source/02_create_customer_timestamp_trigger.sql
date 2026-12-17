-- ============================================================
-- Automatic Timestamp Tracking
-- Enterprise Financial Data Migration & ETL Platform
-- ============================================================

CREATE OR REPLACE FUNCTION legacy_banking.set_customer_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN

    NEW.updated_at := clock_timestamp() AT TIME ZONE 'UTC';

    RETURN NEW;

END;
$$;

-- Create or replace customer timestamp trigger

CREATE OR REPLACE TRIGGER trg_customer_updated_at
BEFORE INSERT OR UPDATE
ON legacy_banking.customers
FOR EACH ROW
EXECUTE FUNCTION legacy_banking.set_customer_updated_at();

-- Index for incremental extraction

CREATE INDEX IF NOT EXISTS idx_customers_updated_at
ON legacy_banking.customers (updated_at, customer_id);

