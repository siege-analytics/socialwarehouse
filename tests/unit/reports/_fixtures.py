"""Shared fixtures for the reports-framework tests (Django-free)."""

from __future__ import annotations

import pandas as pd

from socialwarehouse.reports.spec import (
    EntityRef,
    ReportItem,
    ReportSpec,
    TableType,
)


def sample_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "metric": ["Sales", "Footfall", "Conversion"],
            "value": [1200, 3400, 0.35],
        }
    )


def sample_spec() -> ReportSpec:
    df = sample_dataframe()
    item = ReportItem.of(
        headline="Daily Operations",
        narrative="Sales held steady while footfall rose.",
        table=df,
        table_type=TableType.SINGLE_RESPONSE,
        base_note="n=1 store-day",
        source_note="Source: warehouse gold tier",
        links=[
            EntityRef(
                kind="store",
                id="202",
                label="Store 202",
                url="https://example.test/stores/202",
            )
        ],
    )
    return ReportSpec(
        title="Operational Report",
        subtitle="Store 202 — 2026-12-16",
        client_name="Example Co",
        prepared_by="SocialWarehouse",
        items=[item],
        links=[EntityRef(kind="org", id="1", label="Example Co", url=None)],
    )


class _ChainLike:
    """Minimal stand-in for a siege ``Chain`` (has ``to_dataframe``)."""

    def __init__(self, df: pd.DataFrame):
        self._df = df

    def to_dataframe(self) -> pd.DataFrame:
        return self._df
