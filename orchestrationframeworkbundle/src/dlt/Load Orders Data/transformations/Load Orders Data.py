# Import the Spark Declarative Pipelines API (modern replacement for `import dlt`).
from pyspark import pipelines as dp
from pyspark.sql import functions as F

# -----------------------------------------------------------------------------
# Configuration: raw Orders source location.
# A Unity Catalog Volume path is preferred over cloud URLs (s3://, abfss://) --
# Auto Loader uses an optimized listing path for volumes.
# -----------------------------------------------------------------------------
SOURCE_PATH = "/Volumes/customerorders/bronze/raw/orders/"

# -----------------------------------------------------------------------------
# Bronze layer -- raw Orders ingestion.
#
# A streaming table (@dp.table + a streaming DataFrame) gives incremental,
# exactly-once ingestion: each pipeline update processes only the files that
# arrived since the last one. Checkpoints, schema storage and file-discovery
# state are managed automatically by the pipeline -- never set
# `checkpointLocation` or `cloudFiles.schemaLocation` manually.
# -----------------------------------------------------------------------------
@dp.table(
    name="orders_bronze",
    comment="Bronze layer: incremental ingestion of raw Orders JSON files via Auto Loader",
)
def orders_bronze():
    """Incrementally ingests raw Orders JSON files into the orders_bronze
    streaming table using Databricks Auto Loader (cloudFiles source).

    The dataset function only builds and returns a streaming DataFrame;
    the pipeline handles the write, trigger and lifecycle itself.
    """
    return (
        spark.readStream.format("cloudFiles")
        # File format of the incoming raw data.
        .option("cloudFiles.format", "json")
        # false (default): each line is one JSON record (NDJSON).
        # Set to "true" only if a single JSON document spans multiple lines.
        .option("multiLine", "false")
        # Re-ingest files that are modified/overwritten in place (tracked by
        # last-modified timestamp). This can produce duplicates -- dedupe
        # downstream (e.g. in Silver) if the source rewrites files.
        .option("cloudFiles.allowOverwrites", "true")
        # Infer real column types. Without this, JSON sources infer every
        # column as STRING. Schema evolution is handled automatically as
        # new columns appear in the source files.
        .option("cloudFiles.inferColumnTypes", "true")
        .load(SOURCE_PATH)
    )


# -----------------------------------------------------------------------------
# Silver layer -- cleansed and typed Orders data.
#
# A streaming table reading bronze incrementally: each update processes only
# the rows bronze has committed since the last one. Publishing with a
# fully-qualified name (catalog.schema.table) places this pipeline-owned
# dataset in the silver schema while the pipeline default stays bronze.
#
# Data-quality expectations (ported from the original SQL draft, corrected to
# the payment methods actually present in the source data):
#   - payment_method is one of the four known valid values ... warn (kept)
#   - order_date casts to a non-null timestamp ............. drop row
#   - customer_id is present ............................... fail update
# -----------------------------------------------------------------------------
@dp.table(
    name="customerorders.silver.orders_silver",
    comment="Silver layer: cleansed and typed Orders data with data-quality expectations",
)
@dp.expect(
    "valid_payment_method",
    "payment_method IN ('Credit Card', 'Debit Card', 'Net Banking', 'UPI')",
)
@dp.expect_or_drop("valid_order_timestamp", "order_timestamp IS NOT NULL")
@dp.expect_or_fail("valid_customer_id", "customer_id IS NOT NULL")
def orders_silver():
    """Casts raw bronze fields to proper types and applies quality rules."""
    return spark.readStream.table("orders_bronze").select(
        F.col("order_id"),
        F.col("order_date").cast("timestamp").alias("order_timestamp"),
        F.col("currency"),
        F.col("customer_id"),
        F.col("payment_method"),
        F.col("total_amount"),
    )


# -----------------------------------------------------------------------------
# Gold layer -- business-level aggregation of Orders data.
#
# A materialized view: batch read of silver with a simple GROUP BY, refreshed
# (incrementally where possible) on every pipeline update. Publishing with a
# fully-qualified name places it in the gold schema.
# -----------------------------------------------------------------------------
@dp.materialized_view(
    name="customerorders.gold.orders_gold",
    comment="Gold layer: total orders per day",
)
def orders_gold():
    """Aggregates cleansed orders to one row per order date."""
    return (
        spark.read.table("customerorders.silver.orders_silver")
        .groupBy(F.to_date("order_timestamp").alias("order_date"))
        .agg(F.count("*").alias("total_orders"))
    )