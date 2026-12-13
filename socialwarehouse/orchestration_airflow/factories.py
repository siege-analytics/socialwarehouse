"""Asset-producing task factories for the Airflow orchestration layer.

The Airflow analog of ``socialwarehouse.orchestration.asset_factories``.
``delta_table_task`` mirrors the Dagster ``delta_table_asset`` factory:
it builds an Airflow 3.x Asset-producing ``@task`` that materializes a
Delta table and **outlets** the Asset ``delta://warehouse/<layer>/<table>``,
with upstream deps wired as **inlets** on the same scheme. This preserves
the data-aware scheduling model (downstream DAGs trigger on upstream
Asset updates) and the AssetKey→URI naming across the migration.

Phase 1 ships the factory **skeleton** only — no full domain DAGs. An
instance project (or a later phase) composes these tasks into a DAG:

.. code-block:: python

    from airflow.sdk import dag
    from socialwarehouse.orchestration_airflow.factories import delta_table_task

    def _build_addresses_silver(context, spark):
        spark.sql(...).write.format("delta").save(...)  # writes the table

    @dag(schedule=None, catchup=False)
    def geo_refresh():
        addresses_silver = delta_table_task(
            layer="silver",
            table="addresses_typed",
            deps=["bronze/addresses_raw"],
            compute_fn=_build_addresses_silver,
        )
        addresses_silver()

    geo_refresh()

The ``compute_fn(context, spark)`` contract matches the Dagster factory's
``compute_fn``: it receives the runtime context and a live SparkSession
and is responsible for writing the Delta table at
``get_table_path(layer, table)``. The factory handles Asset wiring,
SparkSession acquisition, and materialization metadata.
"""

from __future__ import annotations

from typing import Callable, Iterable, Optional

from airflow.sdk import task

from socialwarehouse.orchestration_airflow import connections
from socialwarehouse.orchestration_airflow.assets import delta_asset


def _parse_dep(dep: str):
    """Split a ``'<layer>/<table>'`` dep string into ``(layer, table)``."""
    parts = dep.split("/", 1)
    if len(parts) != 2 or not all(parts):
        raise ValueError(
            f"dep must be '<layer>/<table>' (e.g. 'bronze/addresses_raw'), got {dep!r}"
        )
    return parts[0], parts[1]


def delta_table_task(
    *,
    layer: str,
    table: str,
    compute_fn: Callable[..., None],
    deps: Optional[Iterable[str]] = None,
    task_id: Optional[str] = None,
    spark_app_name: str = connections.DEFAULT_APP_NAME,
    enable_sedona: bool = True,
    count_rows: bool = True,
):
    """Build an Asset-producing Airflow task that materializes a Delta table.

    Mirrors the Dagster ``delta_table_asset`` factory: the returned task
    **outlets** ``delta://warehouse/<layer>/<table>`` and declares each
    ``deps`` entry as an **inlet** on the same scheme, so Airflow's
    data-aware scheduling sees the medallion graph.

    Args:
        layer: ``'bronze' | 'silver' | 'gold'``.
        table: table name within the layer (matches ``delta/tables.py``).
        compute_fn: ``callable(context, spark) -> None`` that writes the
            Delta table at ``get_table_path(layer, table)``. Signature
            matches the Dagster factory's ``compute_fn``.
        deps: iterable of ``'<layer>/<table>'`` dep strings → inlet Assets.
        task_id: Airflow task id (defaults to ``<layer>_<table>``).
        spark_app_name: Spark application name for the in-task session.
        enable_sedona: register Sedona spatial extensions (default True).
        count_rows: read back the Delta row count into the return metadata
            (cheap on a freshly written table; set False to skip on very
            large tables).

    Returns:
        An Airflow task factory (the decorated callable). Call it inside a
        DAG to create the task instance, exactly as an instance project
        would with the Dagster factory's ``AssetsDefinition``.
    """
    inlets = [delta_asset(*_parse_dep(d)) for d in (deps or [])]
    outlet = delta_asset(layer, table)
    resolved_task_id = task_id or f"{layer}_{table}"

    @task(task_id=resolved_task_id, inlets=inlets, outlets=[outlet])
    def _materialize(**context):
        from socialwarehouse.delta.config import get_table_path

        with connections.spark_session(
            app_name=spark_app_name, enable_sedona=enable_sedona
        ) as spark:
            compute_fn(context, spark)
            table_path = get_table_path(layer, table)
            row_count = (
                spark.read.format("delta").load(table_path).count() if count_rows else None
            )

        return {
            "path": table_path,
            "row_count": row_count,
            "layer": layer,
            "table": table,
            "asset_uri": outlet.uri,
        }

    return _materialize
