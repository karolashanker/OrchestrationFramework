-- ============================================================================
-- 6. Data Quality Rules
-- Table: metadata.metadata.data_quality_rules
-- Generated 2026-12-30 from the live schema (metadata.information_schema).
-- Prerequisite (uncomment if the schema does not exist yet):
--   CREATE SCHEMA IF NOT EXISTS metadata.metadata;
-- Seed rows with metadata_control_table_inserts.sql.
-- NOTE: single quotes inside sql_expectation values must be doubled ('').
-- ============================================================================

CREATE TABLE IF NOT EXISTS metadata.metadata.data_quality_rules (
  rule_id         INT    NOT NULL COMMENT 'Unique Data Quality rule ID',
  table_id        STRING NOT NULL COMMENT 'Links to Tables_Info.table_id',
  rule_name       STRING NOT NULL COMMENT 'Short label for dashboard monitoring (e.g., valid_order_id)',
  sql_expectation STRING NOT NULL COMMENT 'SQL condition valid rows must pass (e.g., order_id IS NOT NULL)',
  failure_action  STRING NOT NULL COMMENT 'WARN (log only), DROP_AND_QUARANTINE (move bad rows), or FAIL_PIPELINE',
  is_active       BOOLEAN            COMMENT 'Allows turning individual quality checks on or off easily',
  CONSTRAINT pk_data_quality_rules PRIMARY KEY (rule_id)
)
COMMENT '6. Data Quality Rules';
