-- ============================================================
-- Initialize Customer Migration Watermark
-- Based on successfully reconciled full migration
-- ============================================================

UPDATE modern_banking.etl_watermark
SET
    last_watermark = TIMESTAMP '2026-10-04 13:09:39',
    updated_at = CURRENT_TIMESTAMP
WHERE pipeline_name = 'CUSTOMER_INCREMENTAL_MIGRATION'
  AND source_schema = 'legacy_banking'
  AND source_table = 'customers'
  AND last_watermark IS NULL
  AND EXISTS
  (
      SELECT 1
      FROM modern_banking.reconciliation_results
      WHERE table_name = 'customers'
        AND reconciliation_status = 'SUCCESS'
        AND source_count = 10000
        AND target_count = 9980
        AND rejected_count = 20
        AND missing_key_count = 0
        AND extra_key_count = 0
        AND hash_match_count = 9980
        AND hash_mismatch_count = 0
  );
