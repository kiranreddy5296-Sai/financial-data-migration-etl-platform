"""Customer incremental runner. Preview by default, --apply to commit.
Run from project root. Use only on the synthetic current-state tables.
Do not run a full refresh concurrently. Hard deletes are out of scope.
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys
from collections import Counter

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from etl.transform.transform_customers import transform_customers

NAME = "CUSTOMER_INCREMENTAL_MIGRATION"
KEY = """pipeline_name=:pipeline_name AND source_schema='legacy_banking'
         AND source_table='customers' AND watermark_column='updated_at'"""
FIELDS = "customer_id first_name last_name date_of_birth email phone_number country_code customer_status created_at updated_at".split()
REJECT = ["customer_id", "rejection_reason", "rejection_code"]


def rows(frame, fields):
    for values in frame[fields].itertuples(index=False, name=None):
        yield tuple(None if pd.isna(v) else v.to_pydatetime()
                    if isinstance(v, pd.Timestamp) else v for v in values)


def verify(db, table, fields, expected, ids):
    actual = db.execute(text(
        f"SELECT {', '.join(fields)} FROM modern_banking.{table} WHERE customer_id=ANY(:ids)"
    ), {"ids": ids})
    if Counter(map(tuple, actual)) != Counter(expected):
        raise ValueError(f"Reconciliation failed for {table}")


def audit(db, stats, status, error=None):
    data = dict(stats, status=status, error_message=error,
                end_time=datetime.now(timezone.utc))
    return db.scalar(text(f"""
        INSERT INTO modern_banking.incremental_audit ({', '.join(data)})
        VALUES ({', '.join(':'+key for key in data)}) RETURNING run_id
    """), data)


def run(engine, extract, upsert, apply=False):
    stats = dict(pipeline_name=NAME, start_time=datetime.now(timezone.utc),
                 previous_watermark=None, new_watermark=None, source_count=0,
                 accepted_count=0, rejected_count=0, affected_count=0, skipped_count=0)
    phase = "lock watermark"
    try:
        with engine.begin() as db:
            db.execute(text("SET LOCAL lock_timeout = '5s'"))
            saved = db.execute(text(f"""
                SELECT last_watermark FROM modern_banking.etl_watermark
                WHERE {KEY} FOR UPDATE
            """), stats).scalar_one()
            if saved is None:
                raise ValueError("Initialize the customer watermark first.")
            stats["previous_watermark"] = saved
            phase = "extract"
            batch, low, high = extract()
            if low != saved or high < saved or (batch.empty != (high == low)):
                raise ValueError("Inconsistent extraction window.")
            stats.update(new_watermark=high, source_count=len(batch))
            status = "NO_CHANGES"
            if not batch.empty:
                phase = "transform"
                ids = [int(i) for i in batch.customer_id]
                if len(set(ids)) != len(ids) or not (
                    (batch.updated_at > low) & (batch.updated_at <= high)
                ).all() or batch.updated_at.max() != high:
                    raise ValueError("Duplicate keys or invalid timestamp range.")
                good, bad = transform_customers(batch)
                if good[["first_name", "last_name"]].isna().any().any():
                    raise ValueError("Missing required customer name. Review validation rules.")
                stats.update(accepted_count=len(good), rejected_count=len(bad))
                phase = "apply current customer state"
                # This table holds current rejects, not a history of reject events.
                db.execute(text("DELETE FROM modern_banking.customer_rejects WHERE customer_id=ANY(:ids)"),
                           {"ids": ids})
                rejects = list(rows(bad, REJECT)) if len(bad) else []
                if rejects:
                    # A newly invalid customer leaves the accepted snapshot.
                    db.execute(text("""
                        DELETE FROM modern_banking.customers
                        WHERE customer_id=:customer_id AND (updated_at IS NULL OR updated_at < :ts)
                    """), [dict(customer_id=i, ts=t) for i,t in rows(bad, ["customer_id","updated_at"])])
                    db.execute(text("""
                        INSERT INTO modern_banking.customer_rejects
                        (customer_id, rejection_reason, rejection_code)
                        VALUES (:customer_id, :rejection_reason, :rejection_code)
                    """), [dict(zip(REJECT,r)) for r in rejects])
                counts = upsert(db, good)
                stats.update(affected_count=counts["affected"], skipped_count=counts["skipped"])
                phase = "verify changed rows"
                verify(db, "customers", FIELDS, rows(good,FIELDS), ids)
                verify(db, "customer_rejects", REJECT, rejects, ids)
                phase = "advance watermark"
                result = db.execute(text(f"""
                    UPDATE modern_banking.etl_watermark SET last_watermark=:new_watermark,
                    last_successful_run=clock_timestamp(), records_processed=:source_count,
                    updated_at=clock_timestamp() WHERE {KEY} AND last_watermark=:previous_watermark
                """), stats)
                if result.rowcount != 1:
                    raise RuntimeError("Watermark update failed.")
                status = "SUCCESS"
            print(status, stats)
            if not apply:
                db.rollback()
                print("PREVIEW: rolled back. No audit row saved.")
                return status
            phase = "audit and commit"
            run_id = audit(db, stats, status)
    except Exception as exc:
        if apply:
            try:
                with engine.begin() as db:
                    audit(db, stats, "FAILED", f"{phase}: {type(exc).__name__}")
            except Exception as other:
                print("Failure audit unavailable:", type(other).__name__)
        raise
    print("Committed audit run", run_id)
    return status


if __name__ == "__main__":
    from etl.extract.extract_customers_incremental import extract_incremental_customers
    from etl.load.load_customers_target import engine
    from etl.load.upsert_customers_target import upsert_customers
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Commit changes and write audit")
    run(engine, extract_incremental_customers, upsert_customers, parser.parse_args().apply)
