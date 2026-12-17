import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine


# ------------------------------------------------------------
# Environment configuration
# ------------------------------------------------------------

load_dotenv()

DB_NAME = os.getenv("SOURCE_DB_NAME")
DB_USER = os.getenv("SOURCE_DB_USER")
DB_PASSWORD = os.getenv("SOURCE_DB_PASSWORD")

DB_HOST = "localhost"
DB_PORT = "5432"


# ------------------------------------------------------------
# Database connection
# ------------------------------------------------------------

DATABASE_URL = (
    f"postgresql+psycopg://"
    f"{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

engine = create_engine(DATABASE_URL)


# ------------------------------------------------------------
# Extract customers
# ------------------------------------------------------------

def extract_customers():

    print("\nExtracting customers from legacy PostgreSQL...")

    query = """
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
        ORDER BY customer_id;
    """

    df = pd.read_sql(query, engine)

    print(f"Extracted {len(df):,} customer records.")

    return df


# ------------------------------------------------------------
# Standalone test
# ------------------------------------------------------------

if __name__ == "__main__":

    customers = extract_customers()

    print("\nSample records:")
    print(customers.head())

    print("\nExtraction completed successfully.")