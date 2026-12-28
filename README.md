# OrchestrationFramework

Databricks project repository: orchestration notebooks, pipeline sources, job tasks, and shared PySpark helpers.

## Project structure

| Folder | Purpose |
| --- | --- |
| `helper/` | Reusable PySpark utility modules (type conversions, date columns, table/file loaders) |
| `notebooks/` | Orchestration and exploration notebooks |
| `jobs/` | Python task files run by Lakeflow Jobs |
| `pipelines/` | Lakeflow Spark Declarative Pipeline (SDP) source definitions |
| `config/` | Environment and pipeline configuration files |
| `tests/` | Unit tests for the helper modules |

## Using the helper modules

In a notebook or job task, add the repo to the path and import:

```python
import sys
sys.path.append("/Workspace/Shared/OrchestrationFramework")

from helper import data_io, dataframe_utils, type_conversions

df = data_io.get_dataframe_from_table(spark, "catalog.schema.table")
df = dataframe_utils.add_current_date(df)
df = type_conversions.string_to_int(df, "quantity")
```

The `.git` folder is internal Git plumbing (hooks, refs, objects) - do not edit or delete it.
