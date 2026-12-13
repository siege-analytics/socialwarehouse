"""Tests for the Delta/PostGIS Asset-URI helpers.

Verifies the AssetKey -> Airflow Asset URI mapping is exactly the one
the Dagster layer uses, so lineage and the Delta-layout coupling carry
over unchanged across the migration.

Skipped when ``airflow`` is not installed (``orchestration-airflow``
extra is opt-in).
"""

from __future__ import annotations

import pytest

pytest.importorskip("airflow")

from airflow.sdk import Asset  # noqa: E402

from socialwarehouse.orchestration_airflow import assets  # noqa: E402


def test_delta_asset_uri_mirrors_dagster_key():
    """delta://warehouse/<layer>/<table> mirrors AssetKey([warehouse,layer,table])."""
    assert assets.delta_asset_uri("silver", "addresses_typed") == (
        "delta://warehouse/silver/addresses_typed"
    )
    assert assets.delta_asset_name("silver", "addresses_typed") == (
        "warehouse.silver.addresses_typed"
    )


def test_delta_asset_builds_airflow_asset_with_extra():
    """delta_asset returns an Asset carrying layer/table in extra."""
    a = assets.delta_asset("gold", "metrics", extra={"owner": "geo"})
    assert isinstance(a, Asset)
    assert a.uri == "delta://warehouse/gold/metrics"
    assert a.name == "warehouse.gold.metrics"
    assert a.extra == {"layer": "gold", "table": "metrics", "owner": "geo"}


def test_parse_delta_asset_uri_round_trips():
    """parse_delta_asset_uri is the inverse of delta_asset_uri."""
    uri = assets.delta_asset_uri("bronze", "addresses_raw")
    assert assets.parse_delta_asset_uri(uri) == ("bronze", "addresses_raw")


def test_parse_delta_asset_uri_rejects_foreign_uri():
    """A non-warehouse URI is rejected rather than silently mis-parsed."""
    with pytest.raises(ValueError):
        assets.parse_delta_asset_uri("postgis://geo/address")
    with pytest.raises(ValueError):
        assets.parse_delta_asset_uri("delta://warehouse/silver")  # missing table


def test_postgis_asset_uri_mirrors_dagster_key():
    """postgis://<app_label>/<model> mirrors AssetKey([postgis,app_label,model])."""
    assert assets.postgis_asset_uri("geo", "Address") == "postgis://geo/address"
    assert assets.postgis_asset_name("geo", "Address") == "postgis.geo.address"


def test_postgis_asset_builds_airflow_asset():
    a = assets.postgis_asset("geo", "Address")
    assert isinstance(a, Asset)
    assert a.uri == "postgis://geo/address"
    assert a.extra == {"app_label": "geo", "model": "address"}


def test_invalid_segments_rejected():
    """Empty or slash-bearing segments are rejected (they'd corrupt the URI)."""
    with pytest.raises(ValueError):
        assets.delta_asset_uri("", "t")
    with pytest.raises(ValueError):
        assets.delta_asset_uri("silver", "a/b")
