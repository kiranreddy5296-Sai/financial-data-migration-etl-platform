"""Run from reconciliation/ while the source and target are idle."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from etl.transform.transform_customers import transform_customers

FIELDS = ("customer_id", "first_name", "last_name", "date_of_birth", "email",
          "phone_number", "country_code", "customer_status", "created_at", "updated_at")
REJECT = ("customer_id", "rejection_code", "rejection_reason")


def records(frame, columns):
    if frame.empty:
        return
    for row in frame[list(columns)].itertuples(index=False, name=None):
        yield tuple(None if pd.isna(x) else str(x) for x in row)


def hashes(frame):
    return {row[0]: sha256(json.dumps(row, ensure_ascii=False).encode()).digest()
            for row in records(frame, FIELDS)}


def compare(source, target, rejects, audit):
    expected, bad = transform_customers(source)
    left, right = hashes(expected), hashes(target)
    common = left.keys() & right.keys()
    matches = sum(left[k] == right[k] for k in common)
    missing = len(left.keys() - right.keys())
    extra = len(right.keys() - left.keys())
    rejects_ok = Counter(records(bad, REJECT)) == Counter(records(rejects, REJECT))
    keys_ok = (len(left) == len(expected) and len(right) == len(target)
               and None not in left and None not in right)
    counts = (len(source), len(target), len(rejects))
    audit_ok = counts == tuple(audit[k] for k in
                               ("source_count", "target_count", "rejected_count"))
    passed = (keys_ok and rejects_ok and audit_ok and not missing and not extra
              and matches == len(expected) and len(source) == len(target) + len(rejects))
    print("Unique non-null accepted IDs:", keys_ok, "Reject details:", rejects_ok,
          "Audit counts:", audit_ok)
    return dict(run_id=audit["key"], table_name="customers", source_count=len(source),
                target_count=len(target), rejected_count=len(rejects),
                missing_key_count=missing, extra_key_count=extra,
                hash_match_count=matches, hash_mismatch_count=len(common)-matches,
                reconciliation_status="SUCCESS" if passed else "FAILED")


def main():
    from dotenv import load_dotenv
    from sqlalchemy import create_engine, inspect, text, URL
    load_dotenv(ROOT / ".env")

    def engine(prefix, port):
        key = prefix + "_DB_"
        return create_engine(URL.create("postgresql+psycopg",
            username=os.environ[key+"USER"], password=os.environ[key+"PASSWORD"],
            host=os.getenv(key+"HOST", "localhost"), port=int(os.getenv(key+"PORT", port)),
            database=os.environ[key+"NAME"]), isolation_level="REPEATABLE READ")

    src, dst = engine("SOURCE", 5432), engine("TARGET", 5433)
    cols = ", ".join(FIELDS)
    with dst.begin() as db, src.connect() as legacy:
        pk = inspect(db).get_pk_constraint("migration_audit", schema="modern_banking")
        keys = pk["constrained_columns"]
        if len(keys) != 1:
            raise RuntimeError("Expected a single migration_audit primary key.")
        name = db.dialect.identifier_preparer.quote(keys[0])
        audit = db.execute(text(f"""
            SELECT {name} AS key, status, source_count, target_count, rejected_count
            FROM modern_banking.migration_audit
            WHERE pipeline_name='CUSTOMER_MIGRATION'
            ORDER BY start_time DESC, {name} DESC LIMIT 1
        """)).mappings().first()
        if not audit or audit["status"] != "SUCCESS" or not isinstance(audit["key"], int):
            raise RuntimeError("Latest customer run must be successful with an integer key.")

        def read(conn, columns, table):
            return pd.read_sql_query(text(f"SELECT {columns} FROM {table}"), conn,
                                     coerce_float=False, dtype_backend="numpy_nullable")

        source = read(legacy, cols, "legacy_banking.customers")
        target = read(db, cols, "modern_banking.customers")
        rejects = read(db, ", ".join(REJECT), "modern_banking.customer_rejects")
        result = compare(source, target, rejects, audit)
        for key, value in result.items():
            print(f"{key:24} {value}")
        columns = ", ".join(result)
        binds = ", ".join(":" + k for k in result)
        rid = db.execute(text(f"""INSERT INTO modern_banking.reconciliation_results
            ({columns}) VALUES ({binds}) RETURNING reconciliation_id"""), result).scalar_one()
    print("Saved reconciliation ID:", rid)
    return 0 if result["reconciliation_status"] == "SUCCESS" else 1


if __name__ == "__main__":
    sys.exit(main())
