from pathlib import Path
import sys
from datetime import datetime

from sqlalchemy import text


# ------------------------------------------------------------
# Add project root to Python path
# ------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


# ------------------------------------------------------------
# Import ETL components
# ------------------------------------------------------------

from etl.extract.extract_customers import extract_customers
from etl.transform.transform_customers import transform_customers
from etl.load.load_customers_target import (
    engine as target_engine,
    load_accepted_customers,
    load_rejected_customers,
)


PIPELINE_NAME = "CUSTOMER_MIGRATION"


# ------------------------------------------------------------
# Target cleanup
# Makes development/test runs repeatable
# ------------------------------------------------------------

def clear_target_tables():

    print("\nPreparing target tables...")

    with target_engine.begin() as connection:

        connection.execute(
            text(
                "TRUNCATE TABLE "
                "modern_banking.customer_rejects "
                "RESTART IDENTITY;"
            )
        )

        connection.execute(
            text(
                "TRUNCATE TABLE "
                "modern_banking.customers;"
            )
        )

    print("Target customer tables cleared.")


# ------------------------------------------------------------
# Target reconciliation
# ------------------------------------------------------------

def get_target_counts():

    with target_engine.connect() as connection:

        target_count = connection.execute(
            text(
                "SELECT COUNT(*) "
                "FROM modern_banking.customers;"
            )
        ).scalar_one()

        rejected_count = connection.execute(
            text(
                "SELECT COUNT(*) "
                "FROM modern_banking.customer_rejects;"
            )
        ).scalar_one()

    return target_count, rejected_count


# ------------------------------------------------------------
# Audit logging
# ------------------------------------------------------------

def write_audit_record(
    start_time,
    end_time,
    source_count,
    target_count,
    rejected_count,
    status,
    error_message=None,
):

    with target_engine.begin() as connection:

        connection.execute(
            text(
                """
                INSERT INTO modern_banking.migration_audit
                (
                    pipeline_name,
                    start_time,
                    end_time,
                    source_count,
                    target_count,
                    rejected_count,
                    status,
                    error_message
                )
                VALUES
                (
                    :pipeline_name,
                    :start_time,
                    :end_time,
                    :source_count,
                    :target_count,
                    :rejected_count,
                    :status,
                    :error_message
                );
                """
            ),
            {
                "pipeline_name": PIPELINE_NAME,
                "start_time": start_time,
                "end_time": end_time,
                "source_count": source_count,
                "target_count": target_count,
                "rejected_count": rejected_count,
                "status": status,
                "error_message": error_message,
            },
        )


# ------------------------------------------------------------
# Migration orchestration
# ------------------------------------------------------------

def run_customer_migration():

    start_time = datetime.now()

    source_count = 0
    target_count = 0
    rejected_count = 0

    print("\n" + "=" * 60)
    print("CUSTOMER MIGRATION PIPELINE")
    print("=" * 60)

    try:

        # 1. Prepare target
        clear_target_tables()

        # 2. Extract
        source_df = extract_customers()
        source_count = len(source_df)

        # 3. Transform
        accepted_df, rejected_df = transform_customers(
            source_df
        )

        # 4. Load
        load_accepted_customers(accepted_df)
        load_rejected_customers(rejected_df)

        # 5. Reconcile database counts
        target_count, rejected_count = get_target_counts()

        reconciled = (
            source_count
            == target_count + rejected_count
        )

        if not reconciled:
            raise ValueError(
                "Migration reconciliation failed: "
                f"source={source_count}, "
                f"target={target_count}, "
                f"rejected={rejected_count}"
            )

        # 6. Audit success
        end_time = datetime.now()

        write_audit_record(
            start_time=start_time,
            end_time=end_time,
            source_count=source_count,
            target_count=target_count,
            rejected_count=rejected_count,
            status="SUCCESS",
        )

        # 7. Final report
        print("\n" + "=" * 60)
        print("CUSTOMER MIGRATION SUMMARY")
        print("=" * 60)
        print(f"Source records   : {source_count:,}")
        print(f"Target records   : {target_count:,}")
        print(f"Rejected records : {rejected_count:,}")
        print(f"Reconciled       : {'YES' if reconciled else 'NO'}")
        print("Pipeline status  : SUCCESS")
        print("=" * 60)

    except Exception as error:

        end_time = datetime.now()

        print("\nCUSTOMER MIGRATION FAILED")
        print(f"Error: {error}")

        # Try to record the failure in the audit table.
        try:
            write_audit_record(
                start_time=start_time,
                end_time=end_time,
                source_count=source_count,
                target_count=target_count,
                rejected_count=rejected_count,
                status="FAILED",
                error_message=str(error),
            )
        except Exception as audit_error:
            print(
                "Unable to write failure audit record: "
                f"{audit_error}"
            )

        raise


if __name__ == "__main__":
    run_customer_migration()