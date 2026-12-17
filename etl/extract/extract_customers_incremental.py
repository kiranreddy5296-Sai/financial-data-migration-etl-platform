from pathlib import Path
import sys

import pandas as pd
from sqlalchemy import text


# ------------------------------------------------------------
# Project configuration
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from etl.extract.extract_customers import (
    engine as source_engine
)

from etl.load.load_customers_target import (
    engine as target_engine
)


PIPELINE_NAME = "CUSTOMER_INCREMENTAL_MIGRATION"


# ------------------------------------------------------------
# Read last successful watermark
# ------------------------------------------------------------

def get_last_watermark():

    query = text("""
        SELECT last_watermark
        FROM modern_banking.etl_watermark
        WHERE pipeline_name = :pipeline_name
          AND source_schema = 'legacy_banking'
          AND source_table = 'customers'
    """)

    with target_engine.connect() as connection:

        watermark = connection.execute(
            query,
            {"pipeline_name": PIPELINE_NAME}
        ).scalar_one()

    if watermark is None:
        raise ValueError(
            "Watermark has not been initialized."
        )

    return watermark


# ------------------------------------------------------------
# Incremental extraction
# ------------------------------------------------------------

def extract_incremental_customers():

    print("\n" + "=" * 60)
    print("INCREMENTAL CUSTOMER EXTRACTION")
    print("=" * 60)

    last_watermark = get_last_watermark()

    print(f"Last watermark  : {last_watermark}")

    with source_engine.begin() as connection:

        # Prevent concurrent source writes during extraction
        # for this local demonstration.

        connection.execute(
            text("SET LOCAL lock_timeout = '5s'")
        )

        connection.execute(
            text("""
                LOCK TABLE legacy_banking.customers
                IN SHARE MODE
            """)
        )

        null_count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM legacy_banking.customers
                WHERE updated_at IS NULL
            """)
        ).scalar_one()

        if null_count:
            raise ValueError(
                f"Found {null_count} NULL timestamps."
            )

        upper_watermark = connection.execute(
            text("""
                SELECT MAX(updated_at)
                FROM legacy_banking.customers
            """)
        ).scalar_one()

        if upper_watermark is None:
            upper_watermark = last_watermark

        if upper_watermark < last_watermark:
            raise ValueError(
                "Source maximum timestamp is older "
                "than the saved watermark."
            )

        print(f"Upper watermark : {upper_watermark}")

        query = text("""
            SELECT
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
            FROM legacy_banking.customers
            WHERE updated_at > :last_watermark
              AND updated_at <= :upper_watermark
            ORDER BY updated_at, customer_id
        """)

        incremental_df = pd.read_sql_query(
            query,
            connection,
            params={
                "last_watermark": last_watermark,
                "upper_watermark": upper_watermark
            }
        )

    print(
        f"Incremental records : "
        f"{len(incremental_df):,}"
    )

    if incremental_df.empty:
        print("No new or updated records found.")
    else:
        print("Incremental records extracted successfully.")

    print("=" * 60)

    return (
        incremental_df,
        last_watermark,
        upper_watermark
    )


# ------------------------------------------------------------
# Standalone execution
# ------------------------------------------------------------

if __name__ == "__main__":

    customers, previous_watermark, new_watermark = (
        extract_incremental_customers()
    )

    if not customers.empty:

        print("\nSample incremental records:")

        print(
            customers[
                [
                    "customer_id",
                    "updated_at"
                ]
            ].head()
        )

    print("\nExtraction completed successfully.")
