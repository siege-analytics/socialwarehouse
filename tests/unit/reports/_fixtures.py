"""Shared fixtures for the reports-glue tests (Django-free)."""

from __future__ import annotations

import pandas as pd

from socialwarehouse.reports.spec import EntityRef, ReportSpec, TableType, make_argument


def sample_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        {"metric": ["Sales", "Footfall", "Conversion"], "value": [1200, 3400, 0.35]}
    )


def sample_spec() -> ReportSpec:
    arg = make_argument(
        headline="Daily Operations",
        narrative="Sales held steady while footfall rose.",
        table=sample_dataframe(),
        table_type=TableType.SINGLE_RESPONSE,
        base_note="n=1 store-day",
        source_note="Source: warehouse gold tier",
        links=[
            EntityRef(kind="store", id="202", label="Store 202",
                      url="https://example.test/stores/202"),
        ],
    )
    return ReportSpec(
        title="Operational Report",
        subtitle="Store 202 — 2026-12-16",
        client_name="Example Co",
        prepared_by="SocialWarehouse",
        arguments=[arg],
    )
