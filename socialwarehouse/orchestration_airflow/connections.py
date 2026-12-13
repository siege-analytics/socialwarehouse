"""Spark + PostGIS access helpers for the Airflow orchestration layer.

The Airflow analogs of the Dagster ``SparkResource`` and
``PostGISResource`` (``socialwarehouse.orchestration.resources``). Where
the Dagster versions are injected resources, these are plain
functions / context managers a task body calls directly.

Both defer to the **canonical** socialwarehouse code rather than
re-deriving configuration, so config drift between the Dagster path,
the Airflow path, and the Django/CLI paths is impossible by
construction:

- :func:`spark_session` / :func:`get_spark_session` wrap
  ``socialwarehouse.delta.config.get_spark_session`` (identical no-stop
  semantics to ``SparkResource.session`` — see SW#126).
- :func:`postgis_engine` / :func:`postgis_raw_connection` build a
  SQLAlchemy engine bound to Django's default DB, exactly as
  ``PostGISResource`` does. An optional Airflow Postgres **connection
  id** can override the Django lookup for deployments that would rather
  manage the DSN as an Airflow Connection; the default remains the
  Django/SQLAlchemy reuse path the plan recommends.

Spark **execution mode** (in-task session vs ``KubernetesPodOperator`` /
spark-submit on k8s) is decision D-C on SW#379 and is deliberately left
to the per-domain DAG work (P2+). This module provides the in-task
session wrapper; a KPO-based task would not call it.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator, Optional

DEFAULT_APP_NAME = "socialwarehouse-orchestration"
DEFAULT_APPLICATION_NAME = "socialwarehouse-orchestration"
DEFAULT_STATEMENT_TIMEOUT_MS = 300_000
DEFAULT_POOL_SIZE = 5
DEFAULT_MAX_OVERFLOW = 10
DEFAULT_POOL_RECYCLE = 3600


# --------------------------------------------------------------------------- #
# Spark
# --------------------------------------------------------------------------- #
def get_spark_session(app_name: str = DEFAULT_APP_NAME, enable_sedona: bool = True):
    """Return a SparkSession from the canonical socialwarehouse factory.

    Defers to ``socialwarehouse.delta.config.get_spark_session`` so the
    Airflow path and the Django/CLI paths share one session config.
    ``enable_sedona`` defaults to True because most SW assets are spatial
    (matches ``SparkResource``).
    """
    from socialwarehouse.delta.config import get_spark_session as _get

    return _get(app_name=app_name, enable_sedona=enable_sedona)


@contextmanager
def spark_session(
    app_name: str = DEFAULT_APP_NAME, enable_sedona: bool = True
) -> Iterator["SparkSession"]:  # noqa: F821 — typed at use site
    """Yield a SparkSession; the session is NOT stopped on exit.

    Spark's singleton lives for the JVM lifetime, and stopping it here
    would break the next task in the same worker process. This mirrors
    ``SparkResource.session`` exactly (SW#126 rationale in
    ``delta/config.py``).
    """
    spark = get_spark_session(app_name=app_name, enable_sedona=enable_sedona)
    try:
        yield spark
    finally:
        pass  # intentional: see docstring


# --------------------------------------------------------------------------- #
# PostGIS
# --------------------------------------------------------------------------- #
def _build_url_from_django(*, direct: bool = False) -> str:
    """Build a SQLAlchemy URL from Django's default DB settings.

    When *direct* is True, bypasses PgBouncer via
    ``POSTGRES_DIRECT_HOST``/``POSTGRES_DIRECT_PORT`` — required for
    session-level features such as ``COPY``.
    """
    import django

    if not django.apps.apps.ready:
        django.setup()

    from django.conf import settings

    db = settings.DATABASES["default"]
    if direct:
        host = settings.POSTGRES_DIRECT_HOST
        port = settings.POSTGRES_DIRECT_PORT
    else:
        host = db["HOST"]
        port = db.get("PORT", 5432)
    return (
        f"postgresql+psycopg2://{db['USER']}:{db['PASSWORD']}"
        f"@{host}:{port}/{db['NAME']}"
    )


def _build_url_from_airflow_connection(conn_id: str) -> str:
    """Build a SQLAlchemy URL from an Airflow Connection, no provider needed.

    Reads host/login/password/port/schema off the Connection directly so
    the Postgres provider package is not a hard dependency of this layer.
    """
    from airflow.sdk import BaseHook

    conn = BaseHook.get_connection(conn_id)
    port = conn.port or 5432
    return (
        f"postgresql+psycopg2://{conn.login}:{conn.password}"
        f"@{conn.host}:{port}/{conn.schema}"
    )


def get_postgis_engine(
    *,
    conn_id: Optional[str] = None,
    direct: bool = False,
    application_name: str = DEFAULT_APPLICATION_NAME,
    statement_timeout_ms: int = DEFAULT_STATEMENT_TIMEOUT_MS,
    pool_size: int = DEFAULT_POOL_SIZE,
    max_overflow: int = DEFAULT_MAX_OVERFLOW,
    pool_pre_ping: bool = True,
    pool_recycle: int = DEFAULT_POOL_RECYCLE,
) -> "Engine":  # noqa: F821
    """Build a SQLAlchemy engine for PostGIS (mirrors ``PostGISResource``).

    By default the DSN comes from Django's ``settings.DATABASES['default']``
    (the reuse path the SW#379 plan recommends). Pass ``conn_id`` to
    resolve the DSN from an Airflow Postgres Connection instead.

    ``direct=True`` bypasses PgBouncer (Django path only) for ``COPY`` and
    other session-level features.
    """
    from sqlalchemy import create_engine

    if conn_id is not None:
        url = _build_url_from_airflow_connection(conn_id)
    else:
        url = _build_url_from_django(direct=direct)

    return create_engine(
        url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_pre_ping=pool_pre_ping,
        pool_recycle=pool_recycle,
        connect_args={
            "application_name": application_name,
            "options": f"-c statement_timeout={statement_timeout_ms}",
        },
    )


@contextmanager
def postgis_engine(**kwargs) -> Iterator["Engine"]:  # noqa: F821
    """Yield a SQLAlchemy engine, disposed on exit. See :func:`get_postgis_engine`."""
    engine = get_postgis_engine(**kwargs)
    try:
        yield engine
    finally:
        engine.dispose()


@contextmanager
def postgis_raw_connection(*, conn_id: Optional[str] = None, **kwargs) -> Iterator:
    """Yield a raw psycopg2 connection for ``COPY`` operations.

    Uses a direct (non-PgBouncer) connection on the Django path because
    ``COPY`` needs a real server connection, not a pooled one. Mirrors
    ``PostGISResource.raw_connection``.
    """
    engine = get_postgis_engine(conn_id=conn_id, direct=True, **kwargs)
    conn = engine.raw_connection()
    try:
        yield conn
    finally:
        conn.close()
        engine.dispose()
