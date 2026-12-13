"""Asset-URI helpers mapping Dagster AssetKeys to Airflow 3.x Assets.

The Dagster orchestration layer keys every warehouse table by
``AssetKey(["warehouse", layer, table])`` (see
``socialwarehouse.orchestration.asset_factories``). To preserve lineage
and the Delta-layout coupling across the migration, the Airflow layer
maps that key 1:1 to an Airflow Asset:

- **URI**:  ``delta://warehouse/<layer>/<table>``
- **name**: ``warehouse.<layer>.<table>`` (dotted form of the key path)

PostGIS materializations mirror the Dagster
``AssetKey(["postgis", app_label, model])`` as:

- **URI**:  ``postgis://<app_label>/<model>``
- **name**: ``postgis.<app_label>.<model>``

Keeping the naming identical means upstream-sync + lineage do not churn
when an instance fork moves from Dagster to Airflow.
"""

from __future__ import annotations

from typing import Optional

from airflow.sdk import Asset

DELTA_SCHEME = "delta"
POSTGIS_SCHEME = "postgis"
WAREHOUSE_AUTHORITY = "warehouse"


def delta_asset_uri(layer: str, table: str) -> str:
    """Return ``delta://warehouse/<layer>/<table>`` for a Delta table.

    Mirrors the Dagster ``AssetKey(["warehouse", layer, table])``.
    """
    _require(layer, "layer")
    _require(table, "table")
    return f"{DELTA_SCHEME}://{WAREHOUSE_AUTHORITY}/{layer}/{table}"


def delta_asset_name(layer: str, table: str) -> str:
    """Return the dotted Asset name ``warehouse.<layer>.<table>``."""
    _require(layer, "layer")
    _require(table, "table")
    return f"{WAREHOUSE_AUTHORITY}.{layer}.{table}"


def delta_asset(layer: str, table: str, *, extra: Optional[dict] = None) -> Asset:
    """Build the Airflow ``Asset`` for a Delta ``(layer, table)``.

    The ``extra`` payload always carries ``layer``/``table`` so a
    downstream listener can recover the key without re-parsing the URI.
    """
    payload = {"layer": layer, "table": table}
    if extra:
        payload.update(extra)
    return Asset(
        name=delta_asset_name(layer, table),
        uri=delta_asset_uri(layer, table),
        extra=payload,
    )


def parse_delta_asset_uri(uri: str) -> tuple[str, str]:
    """Inverse of :func:`delta_asset_uri`: ``(layer, table)`` from a URI.

    Raises:
        ValueError: if the URI is not a ``delta://warehouse/<layer>/<table>``.
    """
    prefix = f"{DELTA_SCHEME}://{WAREHOUSE_AUTHORITY}/"
    if not uri.startswith(prefix):
        raise ValueError(f"Not a warehouse Delta asset URI: {uri!r}")
    rest = uri[len(prefix) :]
    parts = rest.split("/")
    if len(parts) != 2 or not all(parts):
        raise ValueError(f"Expected 'delta://warehouse/<layer>/<table>', got {uri!r}")
    return parts[0], parts[1]


def postgis_asset_uri(app_label: str, model_name: str) -> str:
    """Return ``postgis://<app_label>/<model>`` for a PostGIS materialization.

    Mirrors the Dagster ``AssetKey(["postgis", app_label, model.lower()])``.
    """
    _require(app_label, "app_label")
    _require(model_name, "model_name")
    return f"{POSTGIS_SCHEME}://{app_label}/{model_name.lower()}"


def postgis_asset_name(app_label: str, model_name: str) -> str:
    """Return the dotted Asset name ``postgis.<app_label>.<model>``."""
    _require(app_label, "app_label")
    _require(model_name, "model_name")
    return f"{POSTGIS_SCHEME}.{app_label}.{model_name.lower()}"


def postgis_asset(app_label: str, model_name: str, *, extra: Optional[dict] = None) -> Asset:
    """Build the Airflow ``Asset`` for a PostGIS materialization target."""
    payload = {"app_label": app_label, "model": model_name.lower()}
    if extra:
        payload.update(extra)
    return Asset(
        name=postgis_asset_name(app_label, model_name),
        uri=postgis_asset_uri(app_label, model_name),
        extra=payload,
    )


def _require(value: str, field: str) -> None:
    if not isinstance(value, str) or not value or "/" in value:
        raise ValueError(f"{field} must be a non-empty string without '/', got {value!r}")
