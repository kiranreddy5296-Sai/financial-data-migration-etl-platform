from pathlib import Path
import sys

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from etl.extract.extract_customers import extract_customers
from etl.transform.transform_customers import transform_customers


def main():

    print("\nCUSTOMER MIGRATION - TRANSFORMATION TEST")
    print("=" * 45)

    # Extract
    source_df = extract_customers()

    # Transform / classify
    accepted_df, rejected_df = transform_customers(source_df)

    print("\nTRANSFORMATION RESULTS")
    print("=" * 45)
    print(f"Source records   : {len(source_df):,}")
    print(f"Accepted records : {len(accepted_df):,}")
    print(f"Rejected records : {len(rejected_df):,}")

    # Reconciliation check
    reconciled = (
        len(source_df)
        == len(accepted_df) + len(rejected_df)
    )

    print(f"Reconciled       : {'YES' if reconciled else 'NO'}")

    if not rejected_df.empty:

        print("\nREJECTION SUMMARY")
        print(
            rejected_df["rejection_code"]
            .value_counts()
            .to_string()
        )

        print("\nSAMPLE REJECTED RECORDS")

        print(
            rejected_df[
                [
                    "customer_id",
                    "country_code",
                    "customer_status",
                    "rejection_code",
                    "rejection_reason",
                ]
            ].head()
        )


if __name__ == "__main__":
    main()