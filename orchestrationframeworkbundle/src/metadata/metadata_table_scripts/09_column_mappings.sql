-- ============================================================================
-- 9. Column Mappings (drives generated silver SELECT lists)
-- Table: metadata.metadata.column_mappings
-- Generated 2026-12-30 from the live schema (metadata.information_schema).
-- Prerequisite (uncomment if the schema does not exist yet):
--   CREATE SCHEMA IF NOT EXISTS metadata.metadata;
-- Seed rows with metadata_control_table_inserts.sql.
-- ============================================================================

CREATE TABLE IF NOT EXISTS metadata.metadata.column_mappings (
  column_mapping_id INT    NOT NULL COMMENT 'Unique column mapping record ID',
  table_id          STRING NOT NULL COMMENT 'Links to Tables_Info.table_id (destination dataset, e.g. the silver table)',
  source_column     STRING NOT NULL COMMENT 'Upstream column name consumed from the source (e.g. order_date in bronze)',
  target_column     STRING NOT NULL COMMENT 'Column name produced in the destination table (e.g. Order_timestamp in silver)',
  transformation    STRING             COMMENT 'Optional SQL expression replacing the plain copy (e.g. timestamp(order_date))',
  target_data_type  STRING             COMMENT 'Documentation of the produced type (e.g. timestamp)',
  column_order      INT                COMMENT 'Position of the column in the generated SELECT list (1 = first)',
  is_active         BOOLEAN NOT NULL   COMMENT 'TRUE = used by the generator; FALSE = ignored',
  CONSTRAINT pk_column_mappings PRIMARY KEY (column_mapping_id)
)
COMMENT '9. Column Mappings (drives generated silver SELECT lists)';
