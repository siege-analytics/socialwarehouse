"""Export-dispatcher tests: delegates to the siege engine (csv/xlsx/html/pdf)."""

from __future__ import annotations

import io

import pytest

from socialwarehouse.reports.export import (
    STUB_FORMATS,
    SUPPORTED_FORMATS,
    export,
    render_report_html,
)

from ._fixtures import sample_spec


def test_csv_export_delegates_and_contains_data():
    text = export(sample_spec(), "csv").decode("utf-8")
    assert "Daily Operations" in text
    assert "metric" in text and "Sales" in text and "1200" in text
    # EntityRef -> ReportLink rendered by the siege csv exporter
    assert "store: Store 202" in text


def test_xlsx_export_opens():
    openpyxl = pytest.importorskip("openpyxl")
    data = export(sample_spec(), "xlsx")
    wb = openpyxl.load_workbook(io.BytesIO(data))
    values = [c.value for row in wb[wb.sheetnames[0]].iter_rows() for c in row]
    assert "metric" in values and "Sales" in values


def test_html_export_returns_branded_html_bytes():
    data = export(sample_spec(), "html")
    assert isinstance(data, bytes)
    html = data.decode("utf-8")
    assert "<title>Operational Report</title>" in html
    assert "Daily Operations" in html
    assert 'href="https://example.test/stores/202"' in html


def test_render_report_html_escapes():
    from socialwarehouse.reports.spec import ReportSpec, TableType, make_argument
    import pandas as pd

    arg = make_argument("XSS", "<script>bad</script>", pd.DataFrame({"a": [1]}),
                        TableType.SINGLE_RESPONSE)
    html = render_report_html(ReportSpec(title="T", arguments=[arg]))
    assert "<script>bad</script>" not in html
    assert "&lt;script&gt;" in html


def test_csv_writes_to_path(tmp_path):
    out = tmp_path / "r.csv"
    export(sample_spec(), "csv", path=str(out))
    assert out.exists() and "Daily Operations" in out.read_text(encoding="utf-8")


def test_pdf_export_returns_pdf_bytes():
    pytest.importorskip("reportlab")
    data = export(sample_spec(), "pdf")
    assert data[:4] == b"%PDF"


def test_html_executive_summary_and_glossary_rendered():
    from socialwarehouse.reports.spec import ReportSpec, TableType, make_argument
    import pandas as pd

    arg = make_argument("Sec", "narr", pd.DataFrame({"a": [1]}), TableType.SINGLE_RESPONSE)
    spec = ReportSpec(
        title="T",
        arguments=[arg],
        executive_summary="Winner is A.",
        glossary=[("Footfall", "visitors counted")],
    )
    html = render_report_html(spec)
    assert 'class="exec-summary"' in html and "Winner is A." in html
    assert 'class="glossary"' in html and "Footfall" in html


def test_make_argument_caption_and_honesty_tag_rendered():
    from socialwarehouse.reports.spec import ReportSpec, TableType, make_argument
    import pandas as pd

    arg = make_argument(
        "Decision", "pick A", pd.DataFrame({"a": [1]}), TableType.SINGLE_RESPONSE,
        caption="Fig 1.", honesty_tag="VERDICT",
    )
    assert arg.caption == "Fig 1." and arg.honesty_tag == "VERDICT"
    html = render_report_html(ReportSpec(title="T", arguments=[arg]))
    assert "honesty-tag tag-verdict" in html and "Fig 1." in html


def test_unknown_format_raises():
    with pytest.raises(ValueError):
        export(sample_spec(), "json")


@pytest.mark.parametrize("fmt", STUB_FORMATS)
def test_stub_formats_raise_notimplemented(fmt):
    with pytest.raises(NotImplementedError):
        export(sample_spec(), fmt)


def test_formats_disjoint():
    assert not (set(SUPPORTED_FORMATS) & set(STUB_FORMATS))
