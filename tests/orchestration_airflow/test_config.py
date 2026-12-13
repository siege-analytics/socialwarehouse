"""Tests for the Airflow orchestration WarehouseConfig.

Verifies env-default resolution, explicit overrides, and the Airflow
Variables overlay — without needing a live Airflow metadata DB (the
Variable lookup is monkeypatched).

Skipped when ``airflow`` is not installed (the ``orchestration-airflow``
extra is opt-in), mirroring the Dagster orchestration tests.
"""

from __future__ import annotations

import pytest

pytest.importorskip("airflow")

from socialwarehouse.orchestration_airflow import config  # noqa: E402
from socialwarehouse.orchestration_airflow.config import WarehouseConfig  # noqa: E402


def test_defaults_match_dagster_resource():
    """Bare defaults equal the Dagster WarehouseConfig field defaults."""
    cfg = WarehouseConfig.from_env(environ={})
    assert cfg.warehouse_root == "s3a://socialwarehouse"
    assert cfg.catalog == "socialwarehouse"
    assert cfg.vintage == 2020
    assert cfg.partition_state is None
    assert cfg.hot_window_count == 1


def test_from_env_reads_sw_vars():
    """from_env reads the SW_* env vars when present."""
    cfg = WarehouseConfig.from_env(
        environ={
            "SW_WAREHOUSE_ROOT": "file:///tmp/w",
            "SW_CATALOG": "uk_warehouse",
            "SW_VINTAGE": "2024",
            "SW_PARTITION_STATE": "TX",
            "SW_HOT_WINDOW_COUNT": "3",
        }
    )
    assert cfg.warehouse_root == "file:///tmp/w"
    assert cfg.catalog == "uk_warehouse"
    assert cfg.vintage == 2024
    assert cfg.partition_state == "TX"
    assert cfg.hot_window_count == 3


def test_empty_partition_state_is_none():
    """An empty SW_PARTITION_STATE collapses to None (full-warehouse run)."""
    cfg = WarehouseConfig.from_env(environ={"SW_PARTITION_STATE": ""})
    assert cfg.partition_state is None


def test_bad_vintage_raises():
    """A non-integer SW_VINTAGE fails loudly rather than silently defaulting."""
    with pytest.raises(ValueError, match="SW_VINTAGE must be an integer"):
        WarehouseConfig.from_env(environ={"SW_VINTAGE": "twenty"})


def test_from_airflow_variables_overlays_env(monkeypatch):
    """Airflow Variables take precedence over env; unset ones fall through."""
    monkeypatch.setenv("SW_WAREHOUSE_ROOT", "file:///env-default")
    monkeypatch.setenv("SW_VINTAGE", "2019")

    variables = {"SW_WAREHOUSE_ROOT": "s3a://override", "SW_CATALOG": "ca_warehouse"}

    from airflow.sdk import Variable

    def _fake_get(name, default=None):
        return variables.get(name, default)

    monkeypatch.setattr(Variable, "get", staticmethod(_fake_get))

    cfg = WarehouseConfig.from_airflow_variables()
    # Overridden by Variable:
    assert cfg.warehouse_root == "s3a://override"
    assert cfg.catalog == "ca_warehouse"
    # Not set as a Variable -> falls through to the env value:
    assert cfg.vintage == 2019


def test_as_variables_round_trips_names():
    """as_variables emits SW_* keys and omits partition_state when None."""
    cfg = WarehouseConfig(warehouse_root="file:///w", vintage=2022)
    out = cfg.as_variables()
    assert out[config.ENV_WAREHOUSE_ROOT] == "file:///w"
    assert out[config.ENV_VINTAGE] == 2022
    assert config.ENV_PARTITION_STATE not in out

    cfg2 = WarehouseConfig(partition_state="TX")
    assert cfg2.as_variables()[config.ENV_PARTITION_STATE] == "TX"
