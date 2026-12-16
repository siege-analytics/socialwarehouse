"""HTML rendering tests (Django template; no database needed).

These exercise the branded HTML serving layer via ``render_report_html`` and
``build_report_context``. They do not touch the ORM, so they run without a
test database.
"""

from __future__ import annotations

import pandas as pd
import pytest

from socialwarehouse.reports.rendering import build_report_context
from socialwarehouse.reports.spec import EntityRef, ReportItem, ReportSpec, TableType
from socialwarehouse.reports.views import ReportView, render_report_html

from ._fixtures import sample_spec


def test_build_report_context_shape():
    ctx = build_report_context(sample_spec())
    assert ctx["title"] == "Operational Report"
    assert ctx["colors"]["primary"].startswith("#")
    assert len(ctx["items"]) == 1
    item = ctx["items"][0]
    assert item["headline"] == "Daily Operations"
    assert "<table" in item["table_html"]
    assert item["links"][0]["label"] == "Store 202"


def test_render_report_html_contains_title_table_and_links():
    html = render_report_html(sample_spec())
    assert "<title>Operational Report</title>" in html
    assert "Daily Operations" in html
    assert "<table" in html
    assert "Sales" in html
    # entity link rendered as an anchor
    assert 'href="https://example.test/stores/202"' in html
    assert "Store 202" in html


def test_render_report_html_escapes_narrative():
    item = ReportItem.of(
        headline="XSS",
        narrative="<script>alert(1)</script>",
        table=pd.DataFrame({"a": [1]}),
        table_type=TableType.SINGLE_RESPONSE,
    )
    html = render_report_html(ReportSpec(title="T", items=[item]))
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_render_report_html_entity_without_url_is_plain_text():
    item = ReportItem.of(
        headline="H",
        narrative="",
        table=pd.DataFrame({"a": [1]}),
        table_type=TableType.SINGLE_RESPONSE,
        links=[EntityRef(kind="store", id="9", label="No Link Store")],
    )
    html = render_report_html(ReportSpec(title="T", items=[item]))
    assert "No Link Store" in html


def test_reportview_get_spec_requires_spec():
    view = ReportView()
    with pytest.raises(NotImplementedError):
        view.get_spec()


def test_reportview_returns_set_spec():
    spec = sample_spec()
    view = ReportView()
    view.spec = spec
    assert view.get_spec() is spec
