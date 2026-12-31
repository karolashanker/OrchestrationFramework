-- ============================================================================
-- 7. Pipeline Monitoring Log
-- Table: metadata.metadata.audit_log
-- Generated 2026-12-30 from the live schema (metadata.information_schema).
-- Prerequisite (uncomment if the schema does not exist yet):
--   CREATE SCHEMA IF NOT EXISTS metadata.metadata;
-- ============================================================================

CREATE TABLE IF NOT EXISTS metadata.metadata.audit_log (
  run_id           STRING    NOT NULL COMMENT 'Unique execution ID for each pipeline run',
  table_id         STRING    NOT NULL COMMENT 'Links to Tables_Info.table_id',
  pipeline_name    STRING    NOT NULL COMMENT 'Name of the Databricks Workflow or Declarative Pipeline',
  load_type        STRING    NOT NULL COMMENT 'FULL or INCREMENTAL',
  status           STRING    NOT NULL COMMENT 'SUCCESS, FAILED, or RUNNING',
  rows_read        BIGINT             COMMENT 'Total records extracted from source',
  rows_written     BIGINT             COMMENT 'Total clean records written to destination',
  rows_quarantined BIGINT             COMMENT 'Total bad records diverted to Quarantine_Table',
  start_time       TIMESTAMP NOT NULL COMMENT 'Timestamp when table load started',
  end_time         TIMESTAMP          COMMENT 'Timestamp when table load finished',
  error_message    STRING             COMMENT 'Detailed error stack trace if status = FAILED',
  CONSTRAINT pk_audit_log PRIMARY KEY (run_id)
)
COMMENT '7. Pipeline Monitoring Log';
