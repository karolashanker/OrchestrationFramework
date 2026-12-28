"""DataFrame utility helpers for the OrchestrationFramework project."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def add_current_date(df: DataFrame, column_name: str = "current_date") -> DataFrame:
    """Return the DataFrame with the current date appended as a new column.

    The value is evaluated when the DataFrame is executed, so it reflects
    the run date of the job or notebook using it.
    """
    return df.withColumn(column_name, F.current_date())


def add_current_timestamp(df: DataFrame, column_name: str = "current_timestamp") -> DataFrame:
    """Return the DataFrame with the current timestamp appended as a new column.

    Use this instead of add_current_date when audit precision down to the
    second matters (e.g. load-time audit columns).
    """
    return df.withColumn(column_name, F.current_timestamp())
