-- ============================================================================
-- 5. Dynamic Parameters
-- Table: metadata.metadata.parameters_config
-- Generated 2026-12-30 from the live schema (metadata.information_schema).
-- Prerequisite (uncomment if the schema does not exist yet):
--   CREATE SCHEMA IF NOT EXISTS metadata.metadata;
-- ============================================================================

CREATE TABLE IF NOT EXISTS metadata.metadata.parameters_config (
  param_id         INT    NOT NULL COMMENT 'Unique parameter record ID',
  table_id         STRING NOT NULL COMMENT 'Links to Tables_Info.table_id (use ALL for global parameters)',
  param_name       STRING NOT NULL COMMENT 'Variable name referenced in queries/paths (e.g., lookback_days)',
  param_value      STRING NOT NULL COMMENT 'Value injected at runtime (e.g., 7 or |)',
  param_data_type  STRING NOT NULL COMMENT 'STRING, INT, DATE, or BOOLEAN',
  is_active        BOOLEAN            COMMENT 'Enables or disables the parameter without deleting it',
  CONSTRAINT pk_parameters_config PRIMARY KEY (param_id)
)
COMMENT '5. Dynamic Parameters';
