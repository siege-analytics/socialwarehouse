"""Airflow 3.x orchestration layer for socialwarehouse (parallel-run with Dagster).

This subpackage is the Airflow-native counterpart to
``socialwarehouse.orchestration`` (Dagster). It exists to run **alongside**
the Dagster layer during the strangler migration (SW#379): nothing in the
Dagster layer is removed, and both read the same Delta Lake + PostGIS.

Phase 1 (this package today) is the **resource/config port** plus a
Delta-table Asset task-factory skeleton — pure plumbing, no DAG cutover
and no behavior change to the live Dagster graph:

- ``config`` — ``WarehouseConfig`` as a plain dataclass reading the same
  ``SW_*`` env vars the Dagster ``WarehouseConfig`` reads, with an optional
  Airflow **Variables** overlay. The Airflow equivalent of the Dagster
  ``WarehouseConfig`` resource.
- ``connections`` — ``get_spark_session`` (defers to the canonical
  ``socialwarehouse.delta.config.get_spark_session``, same no-stop
  semantics as ``SparkResource``) and a PostGIS SQLAlchemy engine that
  reuses Django's default DB (same path as ``PostGISResource``), with an
  optional Airflow Postgres-connection override.
- ``assets`` — Asset-URI helpers mapping the Dagster AssetKey
  ``(warehouse, layer, table)`` to the Airflow Asset URI
  ``delta://warehouse/<layer>/<table>`` so lineage + the Delta-layout
  coupling carry over unchanged.
- ``factories`` — ``delta_table_task``: an Asset-producing task factory
  mirroring the Dagster ``delta_table_asset`` factory.

Target: **Airflow 3.x** (first-class Assets), on StoreMinder's existing
KubernetesExecutor Airflow deployment (decisions D-A / D-B on SW#379). SW
is a source of inspiration/patterns here, not a parallel Airflow stack.

Dependencies are an optional extra. Install with::

    pip install socialwarehouse[orchestration-airflow]

Full domain DAGs are **not** part of Phase 1 — they land per-domain,
shadow-run and parity-gated against Dagster, in later phases (SW#379 P2+).
"""

from __future__ import annotations

__all__ = [
    "config",
    "connections",
    "assets",
    "factories",
]
