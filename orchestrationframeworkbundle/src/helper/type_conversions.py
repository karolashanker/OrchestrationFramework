"""Type conversion helpers for PySpark DataFrames."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType, StringType


def string_to_int(df: DataFrame, column: str, new_column: str = None) -> DataFrame:
    """Cast a string column to IntegerType.

    Values that cannot be parsed as integers become null. When ``new_column``
    is given the result is added as a new column, otherwise the original
    column is replaced in place.
    """
    target = new_column or column
    return df.withColumn(target, F.col(column).cast(IntegerType()))


def int_to_string(df: DataFrame, column: str, new_column: str = None) -> DataFrame:
    """Cast an integer (or other numeric) column to StringType.

    When ``new_column`` is given the result is added as a new column,
    otherwise the original column is replaced in place.
    """
    target = new_column or column
    return df.withColumn(target, F.col(column).cast(StringType()))


def string_to_int_clean(df: DataFrame, column: str, new_column: str = None,
                        default: int = None) -> DataFrame:
    """Cast a string column to int after removing stray characters.

    Strips everything except digits and a leading minus sign (e.g. "42 kg" -> 42,
    "$1,200" -> 1200). Rows that are empty after cleaning get ``default``
    (or null when ``default`` is None).
    """
    target = new_column or column
    cleaned = F.regexp_replace(F.trim(F.col(column)), r"[^0-9\-]", "")
    parsed = F.when(cleaned != "", cleaned.cast(IntegerType())).otherwise(F.lit(default))
    return df.withColumn(target, parsed)
