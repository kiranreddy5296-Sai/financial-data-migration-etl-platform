import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine


# ------------------------------------------------------------
# Environment configuration
# ------------------------------------------------------------

load_dotenv()

DB_NAME = os.getenv("TARGET_DB_NAME")
DB_USER = os.getenv("TARGET_DB_USER")
DB_PASSWORD = os.getenv("TARGET_DB_PASSWORD")

DB_HOST = "localhost"
DB_PORT = "5433"


# ------------------------------------------------------------
# Target PostgreSQL connection
# ------------------------------------------------------------

DATABASE_URL = (
    f"postgresql+psycopg://"
    f"{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

engine = create_engine(DATABASE_URL)


# ------------------------------------------------------------
# Load accepted customers
# ------------------------------------------------------------

def load_accepted_customers(accepted_df: pd.DataFrame):

    print("\nLoading accepted customers into modern PostgreSQL...")

    target_columns = [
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

    target_df = accepted_df[target_columns].copy()

    target_df.to_sql(
        name="customers",
        con=engine,
        schema="modern_banking",
        if_exists="append",
        index=False,
        method="multi",
        chunksize=1000,
    )

    print(
        f"Successfully loaded "
        f"{len(target_df):,} accepted customers."
    )


# ------------------------------------------------------------
# Load rejected customers
# ------------------------------------------------------------

def load_rejected_customers(rejected_df: pd.DataFrame):

    if rejected_df.empty:
        print("\nNo rejected customers to load.")
        return

    print("\nLoading rejected customers into reject store...")

    reject_columns = [
        "customer_id",
        "rejection_reason",
        "rejection_code",
    ]

    reject_df = rejected_df[reject_columns].copy()

    reject_df.to_sql(
        name="customer_rejects",
        con=engine,
        schema="modern_banking",
        if_exists="append",
        index=False,
        method="multi",
        chunksize=1000,
    )

    print(
        f"Successfully captured "
        f"{len(reject_df):,} rejected customers."
    )