-- ============================================================================
-- 3. File Destination Config
-- Table: metadata.metadata.dest_file_config
-- Generated 2026-12-30 from the live schema (metadata.information_schema).
-- Prerequisite (uncomment if the schema does not exist yet):
--   CREATE SCHEMA IF NOT EXISTS metadata.metadata;
-- Currently empty in the live environment (no FILE destinations yet).
-- ============================================================================

CREATE TABLE IF NOT EXISTS metadata.metadata.dest_file_config (
  file_config_id    INT    NOT NULL COMMENT 'Unique file destination configuration ID',
  table_id          STRING NOT NULL COMMENT 'Links to Tables_Info.table_id (used when destination_type = FILE)',
  file_location     STRING NOT NULL COMMENT 'Target Databricks Volume or storage path (e.g., /Volumes/curated/orders/)',
  file_type         STRING NOT NULL COMMENT 'Output format: PARQUET, CSV, DELTA, or JSON',
  write_mode        STRING             COMMENT 'OVERWRITE or APPEND',
  delimiter         STRING             COMMENT 'Delimiter character if file_type = CSV (e.g., comma or pipe)',
  include_header    BOOLEAN            COMMENT 'TRUE or FALSE for CSV exports',
  partition_columns STRING             COMMENT 'Optional columns to partition output files by (e.g., year,month)',
  CONSTRAINT pk_dest_file_config PRIMARY KEY (file_config_id)
)
COMMENT '3. File Destination Config';
