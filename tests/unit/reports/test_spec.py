"""Spec-layer tests: EntityRef link abstraction + Argument/TableType reuse."""

from __future__ import annotations

import pandas as pd

from socialwarehouse.reports.spec import (
    Argument,
    EntityRef,
    ReportItem,
    ReportSpec,
    TableType,
)


def test_entityref_fields():
    ref = EntityRef(kind="store", id="202", label="Store 202", url="https://x.test")
    assert ref.kind == "store"
    assert ref.id == "202"
    assert ref.label == "Store 202"
    assert ref.url == "https://x.test"


def test_entityref_url_optional():
    ref = EntityRef(kind="org", id="1", label="Example")
    assert ref.url is None


def test_reportitem_of_builds_siege_argument():
    df = pd.DataFrame({"a": [1]})
    item = ReportItem.of(
        headline="H",
        narrative="N",
        table=df,
        table_type=TableType.RANKING,
        links=[EntityRef(kind="k", id="i", label="L")],
    )
    assert isinstance(item.argument, Argument)
    assert item.argument.headline == "H"
    assert item.argument.table_type is TableType.RANKING
    assert len(item.links) == 1


def test_reportspec_from_arguments_and_arguments_property():
    arg = Argument(
        headline="H",
        narrative="N",
        table=pd.DataFrame({"a": [1]}),
        table_type=TableType.SINGLE_RESPONSE,
    )
    spec = ReportSpec.from_arguments("T", [arg], client_name="C")
    assert spec.title == "T"
    assert spec.client_name == "C"
    assert spec.arguments == [arg]
    assert all(isinstance(a, Argument) for a in spec.arguments)


def test_tabletype_is_reexported_from_siege():
    # The spec layer reuses siege's taxonomy rather than defining its own.
    from siege_utilities.reporting.pages.page_models import TableType as SiegeTableType

    assert TableType is SiegeTableType
