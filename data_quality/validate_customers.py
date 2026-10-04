import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


# ------------------------------------------------------------
# Environment
# ------------------------------------------------------------

load_dotenv()

DB_NAME = os.getenv("SOURCE_DB_NAME")
DB_USER = os.getenv("SOURCE_DB_USER")
DB_PASSWORD = os.getenv("SOURCE_DB_PASSWORD")

DATABASE_URL = (
    f"postgresql+psycopg://"
    f"{DB_USER}:{DB_PASSWORD}"
    f"@localhost:5432/{DB_NAME}"
)

engine = create_engine(DATABASE_URL)


# ------------------------------------------------------------
# Data Quality Rules
# ------------------------------------------------------------

def validate_customers():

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
    """)

    with engine.connect() as connection:
        df = pd.read_sql(query, connection)

    total_records = len(df)

    missing_email = df["email"].isna().sum()

    valid_country_codes = {
        "USA",
        "GBR",
        "IND",
        "CAN",
        "DEU"
    }

    invalid_country = (
        ~df["country_code"].isin(valid_country_codes)
    ).sum()

    duplicate_customer_ids = df["customer_id"].duplicated().sum()

    missing_customer_ids = df["customer_id"].isna().sum()

    invalid_status = (
        ~df["customer_status"].isin(
            ["ACTIVE", "INACTIVE"]
        )
    ).sum()

    # --------------------------------------------------------
    # Results
    # --------------------------------------------------------

    print("\nCUSTOMER DATA QUALITY REPORT")
    print("=" * 40)

    print(f"Total records             : {total_records:,}")
    print(f"Missing customer IDs      : {missing_customer_ids:,}")
    print(f"Duplicate customer IDs    : {duplicate_customer_ids:,}")
    print(f"Missing emails            : {missing_email:,}")
    print(f"Invalid country codes     : {invalid_country:,}")
    print(f"Invalid customer statuses : {invalid_status:,}")

    print("=" * 40)

    total_issues = (
        missing_customer_ids
        + duplicate_customer_ids
        + missing_email
        + invalid_country
        + invalid_status
    )

    print(f"Total quality issues      : {total_issues:,}")

    if total_issues == 0:
        print("DQ STATUS                 : PASSED")
    else:
        print("DQ STATUS                 : FAILED")


if __name__ == "__main__":
    validate_customers()