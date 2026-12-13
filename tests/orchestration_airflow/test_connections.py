"""Tests for the Spark + PostGIS connection helpers.

These do NOT open a real SparkSession or DB connection — that needs the
spark + postgis extras and a live cluster + DB, and belongs in an
integration suite (same scope boundary as the Dagster
``test_resources.py``). They verify the helpers exist, are callable, and
that the optional Airflow-connection DSN override builds the expected
URL from a stubbed Connection.

Skipped when ``airflow`` is not installed (``orchestration-airflow``
extra is opt-in).
"""

from __future__ import annotations

import pytest

pytest.importorskip("airflow")

from socialwarehouse.orchestration_airflow import connections  # noqa: E402


def test_spark_helpers_exist_and_are_callable():
    assert callable(connections.get_spark_session)
    assert hasattr(connections, "spark_session")
    assert callable(connections.spark_session)


def test_postgis_helpers_exist_and_are_callable():
    assert callable(connections.get_postgis_engine)
    assert callable(connections.postgis_engine)
    assert callable(connections.postgis_raw_connection)


def test_airflow_connection_dsn_override(monkeypatch):
    """conn_id override builds the DSN from an Airflow Connection, no provider."""
    from airflow.sdk import BaseHook

    class _FakeConn:
        login = "swuser"
        password = "swpass"
        host = "pg.internal"
        port = 6543
        schema = "socialwarehouse"

    monkeypatch.setattr(
        BaseHook, "get_connection", staticmethod(lambda conn_id: _FakeConn())
    )

    url = connections._build_url_from_airflow_connection("sw_postgis")
    assert url == "postgresql+psycopg2://swuser:swpass@pg.internal:6543/socialwarehouse"


def test_airflow_connection_dsn_default_port(monkeypatch):
    """A Connection with no port falls back to 5432."""
    from airflow.sdk import BaseHook

    class _FakeConn:
        login = "u"
        password = "p"
        host = "h"
        port = None
        schema = "db"

    monkeypatch.setattr(
        BaseHook, "get_connection", staticmethod(lambda conn_id: _FakeConn())
    )
    url = connections._build_url_from_airflow_connection("x")
    assert url.endswith("@h:5432/db")
