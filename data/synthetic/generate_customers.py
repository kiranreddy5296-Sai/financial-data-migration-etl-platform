from pathlib import Path
from datetime import datetime
import random

import pandas as pd
from faker import Faker


# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

NUMBER_OF_CUSTOMERS = 10_000
RANDOM_SEED = 42

fake = Faker()
Faker.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)

OUTPUT_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = OUTPUT_DIR / "customers.csv"


# ------------------------------------------------------------
# Generate synthetic customer data
# ------------------------------------------------------------

def generate_customers(number_of_customers: int) -> pd.DataFrame:

    customers = []

    for customer_id in range(1, number_of_customers + 1):

        created_at = fake.date_time_between(
            start_date="-5y",
            end_date="now"
        )

        updated_at = fake.date_time_between(
            start_date=created_at,
            end_date="now"
        )

        customer = {
            "customer_id": customer_id,
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "date_of_birth": fake.date_of_birth(
                minimum_age=18,
                maximum_age=90
            ),
            "email": fake.email(),
            "phone_number": fake.phone_number()[:30],
            "country_code": random.choice(
                ["USA", "GBR", "IND", "CAN", "DEU"]
            ),
            "customer_status": random.choice(
                ["ACTIVE", "ACTIVE", "ACTIVE", "INACTIVE"]
            ),
            "created_at": created_at,
            "updated_at": updated_at,
        }

        customers.append(customer)

    return pd.DataFrame(customers)


# ------------------------------------------------------------
# Introduce controlled legacy-data quality problems
# ------------------------------------------------------------

def introduce_data_quality_issues(df: pd.DataFrame) -> pd.DataFrame:

    dirty_df = df.copy()

    # Missing email addresses
    missing_email_indexes = random.sample(
        list(dirty_df.index),
        50
    )

    dirty_df.loc[missing_email_indexes, "email"] = None

    # Invalid country codes
    invalid_country_indexes = random.sample(
        list(dirty_df.index),
        20
    )

    dirty_df.loc[invalid_country_indexes, "country_code"] = "XXX"

    return dirty_df


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

if __name__ == "__main__":

    print("Generating synthetic customer data...")

    customers_df = generate_customers(NUMBER_OF_CUSTOMERS)

    customers_df = introduce_data_quality_issues(customers_df)

    customers_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print(f"Generated {len(customers_df):,} customer records.")
    print(f"Output file: {OUTPUT_FILE}")
    print(f"Generated at: {datetime.now()}")