from pathlib import Path
import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine


# ------------------------------------------------------------
# Load environment variables
# ------------------------------------------------------------

load_dotenv()

DB_NAME = os.getenv("SOURCE_DB_NAME")
DB_USER = os.getenv("SOURCE_DB_USER")
DB_PASSWORD = os.getenv("SOURCE_DB_PASSWORD")

DB_HOST = "localhost"
DB_PORT = "5432"


# ------------------------------------------------------------
# Locate input file
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CUSTOMER_FILE = (
    PROJECT_ROOT
    / "data"
    / "synthetic"
    / "customers.csv"
)


# ------------------------------------------------------------
# PostgreSQL connection
# ------------------------------------------------------------

DATABASE_URL = (
    f"postgresql+psycopg://"
    f"{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

engine = create_engine(DATABASE_URL)


# ------------------------------------------------------------
# Load customers
# ------------------------------------------------------------

def load_customers():

    print("Reading customer source file...")

    df = pd.read_csv(CUSTOMER_FILE)

    print(f"Records read from CSV: {len(df):,}")

    # Convert CSV strings to PostgreSQL-compatible data types
    df["date_of_birth"] = pd.to_datetime(
        df["date_of_birth"],
        errors="coerce"
    ).dt.date

    df["created_at"] = pd.to_datetime(
        df["created_at"],
        errors="coerce"
    )

    df["updated_at"] = pd.to_datetime(
        df["updated_at"],
        errors="coerce"
    )

    print("Loading customers into legacy PostgreSQL...")

    df.to_sql(
        name="customers",
        con=engine,
        schema="legacy_banking",
        if_exists="append",
        index=False,
        method="multi",
        chunksize=1000,
    )

    print(f"Successfully loaded {len(df):,} customer records.")


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

if __name__ == "__main__":
    load_customers()