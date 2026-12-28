"""Helpers to load DataFrames from Unity Catalog tables or files."""

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import StructType


def get_dataframe_from_table(spark: SparkSession, table_name: str) -> DataFrame:
    """Load a table into a DataFrame.

    ``table_name`` should be fully qualified for Unity Catalog tables,
    e.g. "catalog.schema.table". Works for managed tables, external
    tables, views, and materialized views.
    """
    return spark.table(table_name)


def get_dataframe_from_file(spark: SparkSession, path: str,
                            file_format: str = "csv", schema: StructType = None,
                            options: dict = None) -> DataFrame:
    """Load a file (or directory of files) into a DataFrame.

    Args:
        path: a /Volumes/..., cloud storage, or DBFS path to a file or folder.
        file_format: csv, json, parquet, avro, text, orc, ...
        schema: optional explicit StructType. Recommended for CSV sources so
            the read is deterministic; when omitted for CSV, header and
            inferSchema are enabled by default.
        options: reader options merged over the defaults, e.g.
            {"delimiter": "|", "header": "false"}.
    """
    reader = spark.read.format(file_format)
    if schema is not None:
        reader = reader.schema(schema)

    opts = {"header": "true", "inferSchema": "true"} if (file_format == "csv" and schema is None) else {}
    if options:
        opts.update(options)

    return reader.options(**opts).load(path)
