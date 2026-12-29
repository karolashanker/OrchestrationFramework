"""Schema inspection helpers for tables and DataFrames."""

import re

from pyspark.sql import DataFrame, SparkSession

# Unity Catalog names contain letters, digits, underscores, hyphens and
# dots. Anything else is rejected because the name is interpolated into
# the DESCRIBE statement, which cannot be parameterized.
_SAFE_TABLE_NAME = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.\-]*$")


def get_dataframe_schema_info(df: DataFrame) -> list:
    """Return column metadata for a DataFrame as a list of dicts.

    Each entry has "name", "data_type" (compact form, e.g. "int",
    "string", "array<string>") and "nullable".
    """
    return [
        {"name": field.name,
         "data_type": field.dataType.simpleString(),
         "nullable": field.nullable}
        for field in df.schema.fields
    ]


def get_table_schema_info(spark: SparkSession, table_name: str) -> dict:
    """Return schema information for a Unity Catalog table or view.

    Combines the Spark schema (data type + nullability) with column
    comments from ``DESCRIBE TABLE``.

    Args:
        table_name: fully qualified name, e.g. "catalog.schema.table".

    Returns a dict with:
        table: the table name as passed in.
        ddl: compact schema string, e.g.
            "(id bigint NOT NULL, name string)".
        columns: list of {"name", "data_type", "nullable", "comment"}.
        partition_columns: list of partition column names (empty when the
            table is not partitioned).
    """
    if not _SAFE_TABLE_NAME.match(table_name):
        raise ValueError(f"Invalid table name: {table_name!r}")

    schema = spark.table(table_name).schema

    comments = {}
    partitions = []
    section = "columns"
    for row in spark.sql(f"DESCRIBE TABLE {table_name}").collect():
        col = (row["col_name"] or "").strip()
        if not col:
            continue
        if col.startswith("#"):
            if "Partition" in col:
                section = "partitions"
            continue
        if col == "col_name":  # header row repeated in the partition section
            continue
        if section == "partitions":
            partitions.append(col)
        else:
            comments[col] = row["comment"]

    columns = [
        {"name": field.name,
         "data_type": field.dataType.simpleString(),
         "nullable": field.nullable,
         "comment": comments.get(field.name)}
        for field in schema.fields
    ]

    return {
        "table": table_name,
        "ddl": schema.simpleString(),
        "columns": columns,
        "partition_columns": partitions,
    }


def format_schema_info(columns: list) -> str:
    """Render schema entries (from the helpers above) as an aligned table.

    Handy for logging or for including schema details in the body of an
    email notification. Recognizes both the three-key DataFrame entries
    and the four-key table entries.
    """
    headers = ("name", "data_type", "nullable", "comment")
    rows = [[str(entry.get(h) or "") for h in headers] for entry in columns]
    if not rows:
        return "(no columns)"

    widths = [max(len(h), *(len(row[i]) for row in rows))
              for i, h in enumerate(headers)]

    def line(values):
        return "  ".join(value.ljust(widths[i]) for i, value in enumerate(values))

    output = [line(headers), "  ".join("-" * w for w in widths)]
    output.extend(line(row) for row in rows)
    return "\n".join(output)
