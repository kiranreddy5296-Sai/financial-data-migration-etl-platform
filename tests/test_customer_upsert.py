from pathlib import Path
import sys
from datetime import datetime, timedelta, date

import pandas as pd
from sqlalchemy import text


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from etl.load.load_customers_target import engine
from etl.load.upsert_customers_target import upsert_customers


def test_customer_upsert():

    print("\nCUSTOMER UPSERT AUTOMATED TEST")
    print("=" * 60)

    with engine.connect() as connection:

        transaction = connection.begin()

        try:

            test_id = connection.execute(
                text("""
                    SELECT COALESCE(MAX(customer_id), 0) + 100000
                    FROM modern_banking.customers
                """)
            ).scalar_one()

            original_time = datetime(2026, 12, 17, 12, 0, 0)

            customer = {
                "customer_id": test_id,
                "first_name": "Test",
                "last_name": "Customer",
                "date_of_birth": date(1995, 5, 10),
                "email": "test@example.com",
                "phone_number": "5550001234",
                "country_code": "USA",
                "customer_status": "ACTIVE",
                "created_at": original_time,
                "updated_at": original_time,
            }

            # Test 1: INSERT

            result = upsert_customers(
                connection,
                pd.DataFrame([customer])
            )

            assert result["affected"] == 1

            print("TEST 1 - INSERT PASSED")

            # Test 2: UPDATE

            customer["customer_status"] = "INACTIVE"

            customer["updated_at"] = (
                original_time + timedelta(hours=1)
            )

            result = upsert_customers(
                connection,
                pd.DataFrame([customer])
            )

            assert result["affected"] == 1

            print("TEST 2 - UPDATE PASSED")

            # Test 3: IDEMPOTENCY

            result = upsert_customers(
                connection,
                pd.DataFrame([customer])
            )

            assert result["skipped"] == 1

            print("TEST 3 - DUPLICATE REPLAY PASSED")

            # Test 4: OLDER RECORD PROTECTION

            customer["customer_status"] = "CLOSED"
            customer["updated_at"] = original_time

            result = upsert_customers(
                connection,
                pd.DataFrame([customer])
            )

            assert result["skipped"] == 1

            current_status = connection.execute(
                text("""
                    SELECT customer_status
                    FROM modern_banking.customers
                    WHERE customer_id = :customer_id
                """),
                {"customer_id": test_id}
            ).scalar_one()

            assert current_status == "INACTIVE"

            print("TEST 4 - OLDER RECORD PROTECTION PASSED")

            print("\nALL FOUR UPSERT TESTS PASSED")

        finally:

            transaction.rollback()

            print("\nTest transaction rolled back.")

        remaining = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM modern_banking.customers
                WHERE customer_id = :customer_id
            """),
            {"customer_id": test_id}
        ).scalar_one()

        assert remaining == 0

        print("ROLLBACK VERIFICATION PASSED")
        print("No test customer retained.")


if __name__ == "__main__":
    test_customer_upsert()
