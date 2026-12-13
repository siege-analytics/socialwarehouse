# Orchestration — Dagster → Airflow migration (SW#379)

The `socialwarehouse.orchestration_airflow` subpackage is the
**Airflow 3.x** counterpart to `socialwarehouse.orchestration`
(Dagster). It exists to run **alongside** the Dagster layer during a
strangler migration (SW#379): nothing in the Dagster layer is removed,
both layers read the same Delta Lake + PostGIS, and there is **no DAG
cutover** yet.

## Why Airflow 3.x Assets

Dagster is asset-centric (asset keys, lineage, data-aware sensors).
Airflow **3.x first-class Assets** are the closest analog and preserve
the model; a plain task-DAG (Airflow < 3) would lose it. StoreMinder
already standardizes on Airflow 3.x (KubernetesExecutor), so SW's
orchestration targets **that existing deployment** — SW is a source of
inspiration/patterns here, not a parallel Airflow stack.

## Phase 1 — resource/config port (this package today)

Pure plumbing, no behavior change to the live Dagster graph:

| Dagster (`orchestration`) | Airflow (`orchestration_airflow`) |
|---|---|
| `resources.WarehouseConfig` (`ConfigurableResource`) | `config.WarehouseConfig` (dataclass) — same `SW_*` env vars, optional Airflow **Variables** overlay |
| `resources.SparkResource` → `delta.config.get_spark_session()` | `connections.get_spark_session` / `connections.spark_session` — same canonical factory, same no-stop session semantics |
| `resources.PostGISResource` (SQLAlchemy over Django DB) | `connections.get_postgis_engine` / `postgis_engine` / `postgis_raw_connection` — same Django reuse path; optional Airflow Postgres `conn_id` override |
| `asset_factories.delta_table_asset` → `AssetKey(["warehouse", layer, table])` | `factories.delta_table_task` → Asset `delta://warehouse/<layer>/<table>` |
| `AssetKey(["postgis", app_label, model])` | `assets.postgis_asset_uri` → `postgis://<app_label>/<model>` |

The AssetKey → Asset-URI mapping is kept **identical** so lineage and
the Delta-layout coupling carry over unchanged, and instance forks do
not churn.

### `delta_table_task` usage (skeleton)

```python
from airflow.sdk import dag
from socialwarehouse.orchestration_airflow.factories import delta_table_task

def _build_addresses_silver(context, spark):
    spark.sql(...).write.format("delta").save(...)   # writes the Delta table

@dag(schedule=None, catchup=False)
def geo_refresh():
    delta_table_task(
        layer="silver",
        table="addresses_typed",
        deps=["bronze/addresses_raw"],       # -> inlet delta://warehouse/bronze/addresses_raw
        compute_fn=_build_addresses_silver,  # same (context, spark) contract as Dagster
    )()                                      # outlets delta://warehouse/silver/addresses_typed

geo_refresh()
```

The returned object is an Airflow `@task` decorator (Asset-producing);
an instance project composes it into a DAG exactly as it composed the
Dagster factory's `AssetsDefinition` into a `Definitions`.

Install the layer with:

```bash
pip install -e ".[orchestration-airflow]"
```

## Not in Phase 1

Full domain DAGs, the partitioned vintage backfill (dynamic task
mapping), the Delta-arrival deferrable sensor, and the Spark execution
mode decision (in-task session vs `KubernetesPodOperator` /
spark-submit on k8s) land per-domain, **shadow-run and parity-gated**
against Dagster, in later phases. See SW#379 for the full phased plan.
