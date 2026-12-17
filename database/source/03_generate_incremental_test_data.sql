-- ============================================================
-- Incremental Customer Test Data
-- Enterprise Financial Data Migration & ETL Platform
-- ============================================================

BEGIN;

LOCK TABLE legacy_banking.customers
IN SHARE ROW EXCLUSIVE MODE;

-- ------------------------------------------------------------
-- Validate existing baseline
-- ------------------------------------------------------------

DO $$
BEGIN

    IF (
        SELECT COUNT(*)
        FROM legacy_banking.customers
    ) <> 10000 THEN

        RAISE EXCEPTION
        'Expected exactly 10000 source customers. Aborting.';

    END IF;

    IF (
        SELECT MAX(updated_at)
        FROM legacy_banking.customers
    ) IS DISTINCT FROM TIMESTAMP '2026-10-04 13:09:39' THEN

        RAISE EXCEPTION
        'Source watermark differs from expected baseline.';

    END IF;

END;
$$;

-- ------------------------------------------------------------
-- Store current maximum customer ID
-- ------------------------------------------------------------

CREATE TEMP TABLE customer_test_baseline
ON COMMIT DROP AS
SELECT MAX(customer_id) AS max_id
FROM legacy_banking.customers;

-- ------------------------------------------------------------
-- Test 1: Insert 100 valid customers
-- ------------------------------------------------------------

INSERT INTO legacy_banking.customers
(
    customer_id,
    first_name,
    last_name,
    date_of_birth,
    email,
    phone_number,
    country_code,
    customer_status,
    created_at,
    updated_at
)
SELECT
    b.max_id + g,
    'Incremental_' || g,
    'Customer_' || g,
    DATE '1990-01-01' + g,
    'incremental_' || g || '@example.com',
    '555' || LPAD(g::TEXT, 7, '0'),
    'USA',
    'ACTIVE',
    clock_timestamp() AT TIME ZONE 'UTC',
    clock_timestamp() AT TIME ZONE 'UTC'
FROM generate_series(1,100) AS g
CROSS JOIN customer_test_baseline b;

-- ------------------------------------------------------------
-- Test 2: Update 50 existing valid customers
-- ------------------------------------------------------------

UPDATE legacy_banking.customers
SET
    email = 'updated_' || customer_id || '@example.com',

    customer_status =
        CASE
            WHEN UPPER(TRIM(customer_status)) = 'ACTIVE'
                THEN 'INACTIVE'
            ELSE 'ACTIVE'
        END

WHERE customer_id IN
(
    SELECT c.customer_id
    FROM legacy_banking.customers c
    CROSS JOIN customer_test_baseline b

    WHERE c.customer_id <= b.max_id
      AND c.first_name IS NOT NULL
      AND c.last_name IS NOT NULL
      AND c.country_code IS NOT NULL
      AND UPPER(TRIM(c.country_code)) NOT IN ('XXX', '')
      AND UPPER(TRIM(c.customer_status)) IN
          ('ACTIVE','INACTIVE','SUSPENDED','CLOSED')

    ORDER BY c.customer_id

    LIMIT 50
);

-- ------------------------------------------------------------
-- Test 3: Insert 10 invalid customers
-- ------------------------------------------------------------

INSERT INTO legacy_banking.customers
(
    customer_id,
    first_name,
    last_name,
    date_of_birth,
    email,
    phone_number,
    country_code,
    customer_status,
    created_at,
    updated_at
)
SELECT
    b.max_id + g,
    'Invalid_' || g,
    'Customer_' || g,
    DATE '1995-01-01' + g,
    'invalid_' || g || '@example.com',
    '555' || LPAD(g::TEXT, 7, '0'),
    'XXX',
    'ACTIVE',
    clock_timestamp() AT TIME ZONE 'UTC',
    clock_timestamp() AT TIME ZONE 'UTC'
FROM generate_series(101,110) AS g
CROSS JOIN customer_test_baseline b;

-- ------------------------------------------------------------
-- Validate test data before committing
-- ------------------------------------------------------------

DO $$
BEGIN

    IF (
        SELECT COUNT(*)
        FROM legacy_banking.customers
    ) <> 10110 THEN

        RAISE EXCEPTION
        'Unexpected total source record count.';

    END IF;

    IF (
        SELECT COUNT(*)
        FROM legacy_banking.customers
        WHERE updated_at > TIMESTAMP '2026-10-04 13:09:39'
    ) <> 160 THEN

        RAISE EXCEPTION
        'Expected exactly 160 incremental records.';

    END IF;

END;
$$;

COMMIT;

-- ------------------------------------------------------------
-- Final test data summary
-- ------------------------------------------------------------

SELECT
    COUNT(*) AS total_source_records,

    COUNT(*) FILTER (
        WHERE updated_at > TIMESTAMP '2026-10-04 13:09:39'
    ) AS incremental_records,

    COUNT(*) FILTER (
        WHERE updated_at > TIMESTAMP '2026-10-04 13:09:39'
        AND country_code = 'XXX'
    ) AS incremental_invalid_records

FROM legacy_banking.customers;
