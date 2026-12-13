"""Warehouse configuration for the Airflow orchestration layer.

The Airflow analog of the Dagster ``WarehouseConfig`` resource
(``socialwarehouse.orchestration.resources.WarehouseConfig``). The
Dagster version is a ``ConfigurableResource`` injected into assets; the
Airflow version is a plain dataclass resolved from the same ``SW_*``
env vars, with an optional Airflow **Variables** overlay so an operator
can retune a deployment without a code change.

Field parity with the Dagster resource is deliberate: both default to
the same env vars ``socialwarehouse.delta.config`` reads, so the Dagster
orchestration, the Airflow orchestration, and the existing Django +
Spark code all see the same warehouse by default.

Resolution order (lowest to highest precedence):

1. Hard-coded defaults (identical to the Dagster resource).
2. ``SW_*`` environment variables.
3. Airflow Variables of the same name (only via :meth:`WarehouseConfig.from_airflow_variables`).
4. Explicit keyword arguments to the constructor.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, replace
from typing import Optional

# Public env-var / Airflow-Variable names. Kept identical to the Dagster
# resource's field-level env defaults so the two layers never diverge.
ENV_WAREHOUSE_ROOT = "SW_WAREHOUSE_ROOT"
ENV_CATALOG = "SW_CATALOG"
ENV_VINTAGE = "SW_VINTAGE"
ENV_PARTITION_STATE = "SW_PARTITION_STATE"
ENV_HOT_WINDOW_COUNT = "SW_HOT_WINDOW_COUNT"

DEFAULT_WAREHOUSE_ROOT = "s3a://socialwarehouse"
DEFAULT_CATALOG = "socialwarehouse"
DEFAULT_VINTAGE = 2020
DEFAULT_HOT_WINDOW_COUNT = 1


@dataclass(frozen=True)
class WarehouseConfig:
    """Instance-level warehouse configuration for Airflow DAGs.

    Construct from the environment with :meth:`from_env`, or overlay
    Airflow Variables with :meth:`from_airflow_variables`. Instance
    projects override per deployment by setting the ``SW_*`` Variables
    (the Airflow analog of passing a different ``WarehouseConfig`` to a
    Dagster ``Definitions``).
    """

    warehouse_root: str = DEFAULT_WAREHOUSE_ROOT
    catalog: str = DEFAULT_CATALOG
    vintage: int = DEFAULT_VINTAGE
    partition_state: Optional[str] = None
    hot_window_count: int = DEFAULT_HOT_WINDOW_COUNT

    @classmethod
    def from_env(cls, environ: Optional[dict] = None) -> "WarehouseConfig":
        """Build config from ``SW_*`` env vars, falling back to defaults.

        Args:
            environ: mapping to read from (defaults to ``os.environ``);
                injectable for tests.
        """
        env = os.environ if environ is None else environ
        return cls(
            warehouse_root=env.get(ENV_WAREHOUSE_ROOT, DEFAULT_WAREHOUSE_ROOT),
            catalog=env.get(ENV_CATALOG, DEFAULT_CATALOG),
            vintage=_coerce_int(env.get(ENV_VINTAGE), DEFAULT_VINTAGE, ENV_VINTAGE),
            partition_state=env.get(ENV_PARTITION_STATE) or None,
            hot_window_count=_coerce_int(
                env.get(ENV_HOT_WINDOW_COUNT), DEFAULT_HOT_WINDOW_COUNT, ENV_HOT_WINDOW_COUNT
            ),
        )

    @classmethod
    def from_airflow_variables(cls) -> "WarehouseConfig":
        """Build config from env, then overlay any Airflow Variables set.

        An Airflow Variable of the same name (e.g. ``SW_WAREHOUSE_ROOT``)
        takes precedence over the env var. Variables that are unset fall
        through to the env/default value, so a deployment only needs to
        set the ones it wants to override.

        Requires Airflow to be importable (the ``orchestration-airflow``
        extra). Import is lazy so the rest of this module stays usable
        without Airflow installed.
        """
        from airflow.sdk import Variable

        base = cls.from_env()

        def _var(name: str) -> Optional[str]:
            value = Variable.get(name, default=None)
            if value is None:
                return None
            value = str(value).strip()
            return value or None

        root = _var(ENV_WAREHOUSE_ROOT)
        catalog = _var(ENV_CATALOG)
        vintage = _var(ENV_VINTAGE)
        partition_state = _var(ENV_PARTITION_STATE)
        hot_window = _var(ENV_HOT_WINDOW_COUNT)

        return replace(
            base,
            warehouse_root=root if root is not None else base.warehouse_root,
            catalog=catalog if catalog is not None else base.catalog,
            vintage=_coerce_int(vintage, base.vintage, ENV_VINTAGE)
            if vintage is not None
            else base.vintage,
            partition_state=partition_state if partition_state is not None else base.partition_state,
            hot_window_count=_coerce_int(hot_window, base.hot_window_count, ENV_HOT_WINDOW_COUNT)
            if hot_window is not None
            else base.hot_window_count,
        )

    def as_variables(self) -> dict:
        """Return the config as a ``SW_*`` dict (e.g. for ``params`` / logging)."""
        out = {
            ENV_WAREHOUSE_ROOT: self.warehouse_root,
            ENV_CATALOG: self.catalog,
            ENV_VINTAGE: self.vintage,
            ENV_HOT_WINDOW_COUNT: self.hot_window_count,
        }
        if self.partition_state is not None:
            out[ENV_PARTITION_STATE] = self.partition_state
        return out


def _coerce_int(value, default: int, name: str) -> int:
    """Coerce a string/None to int; raise a clear error on a bad value.

    A malformed ``SW_VINTAGE=twenty`` must fail loudly rather than
    silently falling back — a wrong vintage silently materializes the
    wrong data-year.
    """
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an integer, got {value!r}") from exc
