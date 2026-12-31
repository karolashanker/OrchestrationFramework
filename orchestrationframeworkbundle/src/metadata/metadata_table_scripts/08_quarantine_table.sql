-- ============================================================================
-- 8. Bad Records Quarantine
-- Table: metadata.metadata.quarantine_table
-- Generated 2026-12-30 from the live schema (metadata.information_schema).
-- Prerequisite (uncomment if the schema does not exist yet):
--   CREATE SCHEMA IF NOT EXISTS metadata.metadata;
-- ============================================================================

CREATE TABLE IF NOT EXISTS metadata.metadata.quarantine_table (
  quarantine_id    BIGINT    NOT NULL COMMENT 'Auto-incrementing ID for quarantined record',
  run_id           STRING    NOT NULL COMMENT 'Links to Audit_Log.run_id',
  table_id         STRING    NOT NULL COMMENT 'Links to Tables_Info.table_id',
  failed_rule_name STRING    NOT NULL COMMENT 'Name of the Data Quality rule that rejected the row',
  raw_record_json  STRING    NOT NULL COMMENT 'Full rejected row saved as JSON string for easy inspection',
  quarantined_at   TIMESTAMP NOT NULL COMMENT 'Timestamp when bad row was quarantined',
  CONSTRAINT pk_quarantine_table PRIMARY KEY (quarantine_id)
)
COMMENT '8. Bad Records Quarantine';
