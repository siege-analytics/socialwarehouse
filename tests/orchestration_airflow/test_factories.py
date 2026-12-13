"""Tests for the delta_table_task Asset-producing task factory.

Verifies the factory wires the right outlet Asset, inlet Assets, and
task id — mirroring the Dagster ``test_factories.py`` checks on
AssetsDefinition keys/deps — without executing the compute function
(which needs Spark + a Delta cluster).

Skipped when ``airflow`` is not installed (``orchestration-airflow``
extra is opt-in).
"""

from __future__ import annotations

import pytest

pytest.importorskip("airflow")

from socialwarehouse.orchestration_airflow.factories import delta_table_task  # noqa: E402


def _noop(context, spark):
    pass


def test_factory_sets_outlet_and_inlets():
    """delta_table_task outlets the target and inlets each dep, by URI."""
    t = delta_table_task(
        layer="silver",
        table="addresses_typed",
        deps=["bronze/addresses_raw"],
        compute_fn=_noop,
    )
    outlets = t.kwargs.get("outlets")
    inlets = t.kwargs.get("inlets")
    assert [o.uri for o in outlets] == ["delta://warehouse/silver/addresses_typed"]
    assert [i.uri for i in inlets] == ["delta://warehouse/bronze/addresses_raw"]


def test_factory_default_task_id():
    """task_id defaults to <layer>_<table>."""
    t = delta_table_task(layer="gold", table="metrics", compute_fn=_noop)
    assert t.kwargs.get("task_id") == "gold_metrics"


def test_factory_explicit_task_id():
    t = delta_table_task(
        layer="gold", table="metrics", compute_fn=_noop, task_id="custom_id"
    )
    assert t.kwargs.get("task_id") == "custom_id"


def test_factory_no_deps_has_no_inlets():
    """A bronze-style source task has an outlet but no inlets."""
    t = delta_table_task(layer="bronze", table="standalone", compute_fn=_noop)
    assert [o.uri for o in t.kwargs.get("outlets")] == [
        "delta://warehouse/bronze/standalone"
    ]
    assert t.kwargs.get("inlets") == []


def test_factory_rejects_malformed_dep():
    """A dep without a '<layer>/<table>' shape fails loudly at build time."""
    with pytest.raises(ValueError):
        delta_table_task(layer="silver", table="t", deps=["no_slash"], compute_fn=_noop)


def test_factory_returns_callable_task():
    """The returned object is Airflow's task decorator (callable in a DAG)."""
    t = delta_table_task(layer="silver", table="t", compute_fn=_noop)
    assert callable(t)
