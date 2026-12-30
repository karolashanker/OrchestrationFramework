-- -----------------------------------------------------------------------------
-- Gold layer -- daily Orders summary for the Load Orders Data pipeline.
--
-- Mirrors the gold step of Orders_pipeline.sql: total orders per day,
-- aggregated from the cleaned silver Orders data.
--
-- A materialized view is batch (refreshed by pipeline updates); every source
-- is read without the STREAM keyword.
-- The fully-qualified name publishes this pipeline-owned dataset into the
-- gold schema, independent of the pipeline's default (bronze) destination.
-- -----------------------------------------------------------------------------
CREATE OR REFRESH MATERIALIZED VIEW customerorders.gold.orders_gold
  COMMENT 'Gold layer: total orders per day'
AS
SELECT
  to_date(order_timestamp) AS order_date,
  COUNT(*)                AS total_orders
FROM customerorders.silver.orders_silver
GROUP BY ALL;
