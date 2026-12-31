-- ============================================================================
-- 4. Table Destination Config
-- Table: metadata.metadata.dest_table_config
-- Generated 2026-12-30 from the live schema (metadata.information_schema).
-- Prerequisite (uncomment if the schema does not exist yet):
--   CREATE SCHEMA IF NOT EXISTS metadata.metadata;
-- Seed rows with metadata_control_table_inserts.sql.
-- ============================================================================

CREATE TABLE IF NOT EXISTS metadata.metadata.dest_table_config (
  table_config_id       INT    NOT NULL COMMENT 'Unique table destination configuration ID',
  table_id              STRING NOT NULL COMMENT 'Links to Tables_Info.table_id (used when destination_type = TABLE)',
  server_name           STRING NOT NULL COMMENT 'Target server host (use DATABRICKS if writing to Unity Catalog)',
  database_name         STRING NOT NULL COMMENT 'Target database or Unity Catalog name (e.g., prod_catalog)',
  schema_name           STRING NOT NULL COMMENT 'Target schema name (e.g., silver or gold)',
  target_table_name     STRING NOT NULL COMMENT 'Exact destination table name (e.g., dim_customers)',
  filter_conditions     STRING             COMMENT 'Optional SQL WHERE clause applied during load (e.g., is_deleted = 0)',
  dest_connection_secret STRING            COMMENT 'Databricks Secret key if writing back to an external SQL Server',
  CONSTRAINT pk_dest_table_config PRIMARY KEY (table_config_id)
)
COMMENT '4. Table Destination Config';
