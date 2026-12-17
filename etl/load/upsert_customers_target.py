from pathlib import Path
import sys

import pandas as pd
from sqlalchemy import text


# ------------------------------------------------------------
# Project configuration
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))


# ------------------------------------------------------------
# Customer columns
# ------------------------------------------------------------

CUSTOMER_COLUMNS = [
    "customer_id",
    "first_name",
    "last_name",
    "date_of_birth",
    "email",
    "phone_number",
    "country_code",
    "customer_status",
    "created_at",
    "updated_at",
]


# ------------------------------------------------------------
# PostgreSQL UPSERT
# ------------------------------------------------------------

UPSERT_QUERY = text("""
    INSERT INTO modern_banking.customers AS target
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
    VALUES
    (
        :customer_id,
        :first_name,
        :last_name,
        :date_of_birth,
        :email,
        :phone_number,
        :country_code,
        :customer_status,
        :created_at,
        :updated_at
    )
    ON CONFLICT (customer_id)
    DO UPDATE SET
        first_name = EXCLUDED.first_name,
        last_name = EXCLUDED.last_name,
        date_of_birth = EXCLUDED.date_of_birth,
        email = EXCLUDED.email,
        phone_number = EXCLUDED.phone_number,
        country_code = EXCLUDED.country_code,
        customer_status = EXCLUDED.customer_status,
        created_at = EXCLUDED.created_at,
        updated_at = EXCLUDED.updated_at,
        migrated_at = CURRENT_TIMESTAMP

    WHERE target.updated_at IS NULL
       OR EXCLUDED.updated_at > target.updated_at

    RETURNING customer_id;
""")


# ------------------------------------------------------------
# Incremental customer loading
# ------------------------------------------------------------

def upsert_customers(connection, accepted_df):

    print("\nStarting customer UPSERT...")

    if accepted_df.empty:
        print("No accepted customers to process.")

        return {
            "received": 0,
            "affected": 0,
            "skipped": 0,
        }

    customer_df = accepted_df[CUSTOMER_COLUMNS].copy()

    if customer_df["customer_id"].isna().any():
        raise ValueError("NULL customer ID detected.")

    if customer_df["customer_id"].duplicated().any():
        raise ValueError("Duplicate customer ID detected.")

    if customer_df["updated_at"].isna().any():
        raise ValueError("NULL updated_at detected.")

    # Convert Pandas missing values to Python None

    customer_df = customer_df.astype(object).where(
        pd.notna(customer_df),
        None
    )

    records = customer_df.to_dict(orient="records")

    affected = 0

    for record in records:

        for column in ("created_at", "updated_at"):

            if isinstance(record[column], pd.Timestamp):
                record[column] = record[column].to_pydatetime()

        result = connection.execute(
            UPSERT_QUERY,
            record
        )

        if result.scalar_one_or_none() is not None:
            affected += 1

    skipped = len(records) - affected

    print("\nCUSTOMER UPSERT SUMMARY")
    print("=" * 50)
    print(f"Records received : {len(records):,}")
    print(f"Records affected : {affected:,}")
    print(f"Records skipped  : {skipped:,}")
    print("=" * 50)

    return {
        "received": len(records),
        "affected": affected,
        "skipped": skipped,
    }


if __name__ == "__main__":

    print("Customer UPSERT module loaded successfully.")
    print("Ready for incremental pipeline integration.")
