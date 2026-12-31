-- ============================================================================
-- Metadata Control Table INSERT Scripts (idempotent MERGE upserts)
-- Target: metadata.metadata.* (control tables driving the
--         Metadata Driven Pipeline Generator notebook)
--
-- WHY MERGE: these tables have informational primary keys only (no enforced
--   constraints), so a plain INSERT re-run would create duplicate rows and
--   confuse the generator. These scripts are safe to re-run: existing rows
--   (matched on PK) are updated, new rows are inserted.
--
-- Content below reproduces the CURRENT seed data exactly (TBL_001..TBL_004,
--   Orders + Customers groupings) as of 2026-12-30.
--
-- NOT YET EXECUTED — review, then run each statement in order.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. tables_info (master control table, PK: table_id)
-- ----------------------------------------------------------------------------
MERGE INTO metadata.metadata.tables_info AS t
USING (
  SELECT * FROM VALUES
    ('TBL_001','Orders_Bronze','INCREMENTAL','updated_at','2026-12-03 06:44:16','SCD1','order_id',true,1,TIMESTAMP'2026-12-29 10:48:40.832054','Orders'),
    ('TBL_002','Orders_Silver','INCREMENTAL','Order_timestamp',NULL,'SCD1','order_id',false,2,TIMESTAMP'2026-12-29 10:51:29.595191','Orders'),
    ('TBL_003','Orders_Gold','FULL','Order_Date',NULL,'SCD1','Order_Date',false,3,TIMESTAMP'2026-12-29 10:51:29.595191','Orders'),
    ('TBL_004','Customers_Bronze','INCREMENTAL','updated_at',NULL,'SCD1','customer_id',false,4,TIMESTAMP'2026-12-29 10:58:21.593309','Customers')
) AS s(table_id, table_logical_name, load_type, watermark_column, last_watermark_value, scd_type, primary_key_columns, is_active, execution_order, created_at, grouping)
ON t.table_id = s.table_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

-- ----------------------------------------------------------------------------
-- 2. source_dest_map (PK: mapping_id)
-- ----------------------------------------------------------------------------
MERGE INTO metadata.metadata.source_dest_map AS t
USING (
  SELECT * FROM VALUES
    (1,'TBL_001','Landing_Volume','JSON',CAST(NULL AS STRING),'/Volumes/customerorders/bronze/raw/orders/','TABLE','ADD'),
    (2,'TBL_002','Bronze_Orders','DATABRICKS_TABLE',CAST(NULL AS STRING),'customerorders.bronze.orders_bronze','TABLE','ADD'),
    (3,'TBL_003','Silver_Orders','DATABRICKS_TABLE',CAST(NULL AS STRING),'customerorders.silver.orders_silver','TABLE','ADD'),
    (4,'TBL_004','Landing_Volume','JSON',CAST(NULL AS STRING),'/Volumes/customerorders/bronze/raw/customers/','TABLE','ADD')
) AS s(mapping_id, table_id, source_name, source_type, source_connection_secret, source_object_path, destination_type, schema_drift_mode)
ON t.mapping_id = s.mapping_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

-- ----------------------------------------------------------------------------
-- 3. dest_table_config (PK: table_config_id)
-- ----------------------------------------------------------------------------
MERGE INTO metadata.metadata.dest_table_config AS t
USING (
  SELECT * FROM VALUES
    (1,'TBL_001','DATABRICKS','customerorders','bronze','orders_bronze',CAST(NULL AS STRING),CAST(NULL AS STRING)),
    (2,'TBL_002','DATABRICKS','customerorders','silver','orders_silver',CAST(NULL AS STRING),CAST(NULL AS STRING)),
    (3,'TBL_003','DATABRICKS','customerorders','gold','orders_gold',CAST(NULL AS STRING),CAST(NULL AS STRING)),
    (4,'TBL_004','DATABRICKS','customerorders','bronze','customers_bronze',CAST(NULL AS STRING),CAST(NULL AS STRING))
) AS s(table_config_id, table_id, server_name, database_name, schema_name, target_table_name, filter_conditions, dest_connection_secret)
ON t.table_config_id = s.table_config_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

-- ----------------------------------------------------------------------------
-- 4. dest_file_config (PK: file_config_id) — currently EMPTY (no FILE
--    destinations in use). Template kept commented; uncomment to use.
-- ----------------------------------------------------------------------------
-- INSERT INTO metadata.metadata.dest_file_config
--   (file_config_id, table_id, file_location, file_type, write_mode, delimiter, include_header, partition_columns)
-- VALUES
--   (1,'TBL_001','/Volumes/customerorders/gold/export/orders/','PARQUET','OVERWRITE',NULL,NULL,NULL);

-- ----------------------------------------------------------------------------
-- 5. data_quality_rules (PK: rule_id)
--    NOTE: single quotes inside sql_expectation are escaped by doubling ('').
-- ----------------------------------------------------------------------------
MERGE INTO metadata.metadata.data_quality_rules AS t
USING (
  SELECT * FROM VALUES
    (1,'TBL_001','valid_order_id','order_id IS NOT NULL','DROP_AND_QUARANTINE',true),
    (2,'TBL_001','valid_total_amount','total_amount >= 0','WARN',true),
    (3,'TBL_001','valid_customer_id','customer_id IS NOT NULL','WARN',true),
    (4,'TBL_002','valid_payment_method','payment_method IN (''credit_card'', ''debit_card'', ''Net Banking'')','DROP_AND_QUARANTINE',true),
    (5,'TBL_002','valid_order_timestamp','Order_timestamp < ''2026-05-01''','DROP_AND_QUARANTINE',true),
    (6,'TBL_002','valid_customer_id','customer_id IS NOT NULL','FAIL_PIPELINE',true),
    (7,'TBL_004','valid_customer_id','customer_id IS NOT NULL','DROP_AND_QUARANTINE',true),
    (8,'TBL_004','valid_email','email LIKE ''%@%''','WARN',true),
    (9,'TBL_004','valid_loyalty_tier','loyalty_tier IN (''Bronze'', ''Silver'', ''Gold'', ''Platinum'')','WARN',true)
) AS s(rule_id, table_id, rule_name, sql_expectation, failure_action, is_active)
ON t.rule_id = s.rule_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

-- ----------------------------------------------------------------------------
-- 6. column_mappings (PK: column_mapping_id)
-- ----------------------------------------------------------------------------
MERGE INTO metadata.metadata.column_mappings AS t
USING (
  SELECT * FROM VALUES
    (1,'TBL_002','order_id','order_id',CAST(NULL AS STRING),CAST(NULL AS STRING),1,true),
    (2,'TBL_002','order_date','Order_timestamp','timestamp(order_date)','timestamp',2,true),
    (3,'TBL_002','currency','currency',CAST(NULL AS STRING),CAST(NULL AS STRING),3,true),
    (4,'TBL_002','customer_id','customer_id',CAST(NULL AS STRING),CAST(NULL AS STRING),4,true),
    (5,'TBL_002','payment_method','payment_method',CAST(NULL AS STRING),CAST(NULL AS STRING),5,true),
    (6,'TBL_002','total_amount','total_amount',CAST(NULL AS STRING),CAST(NULL AS STRING),6,true)
) AS s(column_mapping_id, table_id, source_column, target_column, transformation, target_data_type, column_order, is_active)
ON t.column_mapping_id = s.column_mapping_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

-- ============================================================================
-- TEMPLATE: onboarding a NEW table (example: TBL_005, a Sales Bronze table).
-- Uncomment, replace the placeholder values, and run all 5 statements.
-- ============================================================================
-- MERGE INTO metadata.metadata.tables_info AS t
-- USING (SELECT * FROM VALUES
--   ('TBL_005','Sales_Bronze','INCREMENTAL','updated_at',NULL,'SCD1','sale_id',true,5,CURRENT_TIMESTAMP(),'Sales'))
--   AS s(table_id, table_logical_name, load_type, watermark_column, last_watermark_value, scd_type, primary_key_columns, is_active, execution_order, created_at, grouping)
-- ON t.table_id = s.table_id
-- WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *;
--
-- MERGE INTO metadata.metadata.source_dest_map AS t
-- USING (SELECT * FROM VALUES
--   (5,'TBL_005','Landing_Volume','JSON',CAST(NULL AS STRING),'/Volumes/customerorders/bronze/raw/sales/','TABLE','ADD'))
--   AS s(mapping_id, table_id, source_name, source_type, source_connection_secret, source_object_path, destination_type, schema_drift_mode)
-- ON t.mapping_id = s.mapping_id
-- WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *;
--
-- MERGE INTO metadata.metadata.dest_table_config AS t
-- USING (SELECT * FROM VALUES
--   (5,'TBL_005','DATABRICKS','customerorders','bronze','sales_bronze',CAST(NULL AS STRING),CAST(NULL AS STRING)))
--   AS s(table_config_id, table_id, server_name, database_name, schema_name, target_table_name, filter_conditions, dest_connection_secret)
-- ON t.table_config_id = s.table_config_id
-- WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *;
--
-- MERGE INTO metadata.metadata.data_quality_rules AS t
-- USING (SELECT * FROM VALUES
--   (10,'TBL_005','valid_sale_id','sale_id IS NOT NULL','DROP_AND_QUARANTINE',true))
--   AS s(rule_id, table_id, rule_name, sql_expectation, failure_action, is_active)
-- ON t.rule_id = s.rule_id
-- WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *;
--
-- MERGE INTO metadata.metadata.column_mappings AS t
-- USING (SELECT * FROM VALUES
--   (7,'TBL_005','sale_id','sale_id',CAST(NULL AS STRING),CAST(NULL AS STRING),1,true))
--   AS s(column_mapping_id, table_id, source_column, target_column, transformation, target_data_type, column_order, is_active)
-- ON t.column_mapping_id = s.column_mapping_id
-- WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *;
