"""Spec-glue tests: EntityRef -> siege ReportLink, make_argument, ReportSpec."""

from __future__ import annotations

import pandas as pd

from siege_utilities.reporting.pages.page_models import Argument as SiegeArgument
from siege_utilities.reporting.pages.page_models import ReportLink

from socialwarehouse.reports.spec import (
    Argument,
    EntityRef,
    ReportSpec,
    TableType,
    make_argument,
)


def test_entityref_to_report_link_maps_fields():
    ref = EntityRef(kind="store", id="202", label="Store 202", url="https://x.test/202")
    link = ref.to_report_link()
    assert isinstance(link, ReportLink)
    assert link.label == "Store 202"
    assert link.url == "https://x.test/202"
    assert link.kind == "store"
    assert link.id == "202"


def test_entityref_without_url_maps_to_empty_url():
    link = EntityRef(kind="org", id="1", label="Example").to_report_link()
    assert link.url == ""


def test_make_argument_attaches_links_to_siege_argument():
    arg = make_argument(
        headline="H",
        narrative="N",
        table=pd.DataFrame({"a": [1]}),
        table_type=TableType.RANKING,
        links=[EntityRef(kind="store", id="9", label="Nine", url="https://x.test/9")],
    )
    assert isinstance(arg, SiegeArgument)
    assert arg.links is not None and len(arg.links) == 1
    assert arg.links[0].label == "Nine"


def test_make_argument_without_links_is_none():
    arg = make_argument("H", "N", pd.DataFrame({"a": [1]}), TableType.SINGLE_RESPONSE)
    assert arg.links is None


def test_argument_and_tabletype_reexported_from_siege():
    assert Argument is SiegeArgument
    from siege_utilities.reporting.pages.page_models import TableType as SiegeTableType

    assert TableType is SiegeTableType


def test_reportspec_holds_arguments():
    arg = make_argument("H", "N", pd.DataFrame({"a": [1]}), TableType.SINGLE_RESPONSE)
    spec = ReportSpec(title="T", arguments=[arg], client_name="C")
    assert spec.title == "T"
    assert spec.arguments == [arg]
