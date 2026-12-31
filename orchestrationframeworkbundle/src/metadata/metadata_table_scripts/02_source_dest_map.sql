-- ============================================================================
-- 2. Connection & Routing
-- Table: metadata.metadata.source_dest_map
-- Generated 2026-12-30 from the live schema (metadata.information_schema).
-- Prerequisite (uncomment if the schema does not exist yet):
--   CREATE SCHEMA IF NOT EXISTS metadata.metadata;
-- Seed rows with metadata_control_table_inserts.sql.
-- ============================================================================

CREATE TABLE IF NOT EXISTS metadata.metadata.source_dest_map (
  mapping_id               INT    NOT NULL COMMENT 'Unique mapping record ID',
  table_id                 STRING NOT NULL COMMENT 'Links to Tables_Info.table_id',
  source_name              STRING NOT NULL COMMENT 'Logical name of source system (e.g., ERP_SQL_Prod, Landing_Volume)',
  source_type              STRING NOT NULL COMMENT 'SQL_SERVER, CSV, PARQUET, or DATABRICKS_TABLE',
  source_connection_secret STRING             COMMENT 'Databricks Secret scope/key for SQL Server credentials',
  source_object_path       STRING NOT NULL COMMENT 'SQL table name (dbo.Orders) or Volume path (/Volumes/raw/sales/)',
  destination_type         STRING NOT NULL COMMENT 'FILE or TABLE (tells pipeline which destination config table to read)',
  schema_drift_mode        STRING             COMMENT 'ADD_NEW_COLUMNS (auto-evolve schema) or FAIL_ON_CHANGE',
  CONSTRAINT pk_source_dest_map PRIMARY KEY (mapping_id)
)
COMMENT '2. Connection & Routing';
