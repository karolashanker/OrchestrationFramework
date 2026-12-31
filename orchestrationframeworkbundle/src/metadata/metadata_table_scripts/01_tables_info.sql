-- ============================================================================
-- 1. Master Control Table
-- Table: metadata.metadata.tables_info
-- Generated 2026-12-30 from the live schema (metadata.information_schema).
-- Prerequisite (uncomment if the schema does not exist yet):
--   CREATE SCHEMA IF NOT EXISTS metadata.metadata;
-- Seed rows with metadata_control_table_inserts.sql.
-- ============================================================================

CREATE TABLE IF NOT EXISTS metadata.metadata.tables_info (
  table_id             STRING    NOT NULL COMMENT 'Unique ID linking all metadata tables together (e.g., TBL_001)',
  table_logical_name   STRING    NOT NULL COMMENT 'Friendly business name of the dataset (e.g., Sales_Orders)',
  load_type            STRING    NOT NULL COMMENT 'FULL (overwrite) or INCREMENTAL (append/merge new rows only)',
  watermark_column     STRING             COMMENT 'Column used to track incremental loads (e.g., updated_at, order_id)',
  last_watermark_value STRING             COMMENT 'Stores last successfully loaded value (e.g., 2026-12-23 10:00:00)',
  scd_type             STRING             DEFAULT 'SCD1' COMMENT 'SCD1 (overwrite changes), SCD2 (keep full history), or NONE',
  primary_key_columns  STRING             COMMENT 'Comma-separated key columns for merging/deduplication (e.g., order_id)',
  is_active            BOOLEAN            DEFAULT TRUE COMMENT 'TRUE = pipeline picks it up automatically; FALSE = skipped',
  execution_order      INT                DEFAULT 1 COMMENT 'Controls run order if parent tables must load before child tables',
  created_at           TIMESTAMP NOT NULL COMMENT 'Timestamp when the table configuration was added',
  grouping             STRING             COMMENT 'Functional grouping/category the dataset belongs to (e.g., Orders, Customers)',
  CONSTRAINT pk_tables_info PRIMARY KEY (table_id)
)
COMMENT '1. Master Control Table';
