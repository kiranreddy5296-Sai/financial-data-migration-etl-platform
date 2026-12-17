from pathlib import Path
import sys

from sqlalchemy import text


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from etl.run_customer_incremental import run

from etl.extract.extract_customers_incremental import (
    extract_incremental_customers
)

from etl.load.load_customers_target import engine

from etl.load.upsert_customers_target import (
    upsert_customers
)


class SimulatedPipelineFailure(Exception):
    pass


def simulate_failure(connection, accepted_df):

    print("\nExecuting actual UPSERT before failure...")

    result = upsert_customers(
        connection,
        accepted_df
    )

    if result["affected"] != 1:
        raise AssertionError(
            "Expected exactly one affected customer."
        )

    print("\nINTENTIONAL FAILURE TRIGGERED")

    raise SimulatedPipelineFailure(
        "Controlled failure after customer UPSERT"
    )


def get_target_state():

    with engine.connect() as connection:

        state = connection.execute(
            text("""
                SELECT
                    c.email,
                    c.updated_at,
                    w.last_watermark,
                    w.records_processed,
                    w.last_successful_run
                FROM modern_banking.customers c
                CROSS JOIN modern_banking.etl_watermark w
                WHERE c.customer_id = 10001
                  AND w.pipeline_name =
                      'CUSTOMER_INCREMENTAL_MIGRATION'
                  AND w.source_schema = 'legacy_banking'
                  AND w.source_table = 'customers'
            """)
        ).one()

        audit_id = connection.execute(
            text("""
                SELECT COALESCE(MAX(run_id), 0)
                FROM modern_banking.incremental_audit
                WHERE pipeline_name =
                    'CUSTOMER_INCREMENTAL_MIGRATION'
            """)
        ).scalar_one()

    return tuple(state), audit_id


def test_failure_recovery():

    print("\n" + "=" * 60)
    print("INCREMENTAL FAILURE RECOVERY TEST")
    print("=" * 60)

    before, previous_audit_id = get_target_state()

    print("Original target email:", before[0])
    print("Original watermark:", before[2])

    try:

        run(
            engine,
            extract_incremental_customers,
            simulate_failure,
            apply=True
        )

    except SimulatedPipelineFailure as error:

        print("\nExpected test exception:", error)

    else:

        raise AssertionError(
            "Expected simulated failure did not occur."
        )

    after, latest_audit_id = get_target_state()

    assert before == after, (
        "Customer or watermark changed after failure."
    )

    assert latest_audit_id > previous_audit_id, (
        "Failure audit was not created."
    )

    with engine.connect() as connection:

        audit = connection.execute(
            text("""
                SELECT status, error_message
                FROM modern_banking.incremental_audit
                WHERE run_id = :run_id
            """),
            {"run_id": latest_audit_id}
        ).one()

    assert audit.status == "FAILED"

    assert "SimulatedPipelineFailure" in audit.error_message

    print("\nFAILURE RECOVERY TEST RESULTS")
    print("=" * 60)

    print("Customer rollback       : PASSED")
    print("Watermark protection    : PASSED")
    print("Failure audit logging   : PASSED")
    print("Failure audit ID        :", latest_audit_id)
    print("Target email restored   :", after[0])
    print("Watermark retained      :", after[2])

    print("=" * 60)
    print("ALL FAILURE RECOVERY CHECKS PASSED")


if __name__ == "__main__":
    test_failure_recovery()
