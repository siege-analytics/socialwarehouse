"""Export dispatcher tests: spec -> csv/xlsx/pdf round-trips + stubs."""

from __future__ import annotations

import io

import pandas as pd
import pytest

from socialwarehouse.reports.export import (
    STUB_FORMATS,
    SUPPORTED_FORMATS,
    export,
    normalize_table,
)
from socialwarehouse.reports.spec import ReportItem, ReportSpec, TableType

from ._fixtures import _ChainLike, sample_spec


# --------------------------------------------------------------------------- normalize

def test_normalize_table_none_is_empty():
    assert normalize_table(None).empty


def test_normalize_table_dataframe_passthrough():
    df = pd.DataFrame({"a": [1, 2]})
    assert list(normalize_table(df)["a"]) == [1, 2]


def test_normalize_table_list_of_records():
    out = normalize_table([{"a": 1, "b": 2}, {"a": 3, "b": 4}])
    assert list(out.columns) == ["a", "b"]
    assert out.shape == (2, 2)


def test_normalize_table_chain_like_promotes_named_index():
    df = pd.DataFrame({"county": [1, 2]}, index=pd.Index(["dem", "gop"], name="party"))
    out = normalize_table(_ChainLike(df))
    # The named index (row-variable categories) survives as a column.
    assert "party" in out.columns
    assert list(out["party"]) == ["dem", "gop"]


def test_normalize_table_bad_type_raises():
    with pytest.raises(TypeError):
        normalize_table(object())


# --------------------------------------------------------------------------- csv

def test_csv_roundtrip_contains_structure():
    data = export(sample_spec(), "csv")
    assert isinstance(data, bytes)
    text = data.decode("utf-8")
    assert "Operational Report" in text
    assert "Daily Operations" in text
    assert "metric" in text and "value" in text
    assert "Sales" in text and "1200" in text
    # entity link rendered
    assert "store: Store 202" in text
    assert "https://example.test/stores/202" in text


def test_csv_writes_to_path(tmp_path):
    out = tmp_path / "r.csv"
    export(sample_spec(), "csv", path=str(out))
    assert out.exists()
    assert "Daily Operations" in out.read_text(encoding="utf-8")


# --------------------------------------------------------------------------- xlsx

def test_xlsx_roundtrip_opens_and_has_values():
    openpyxl = pytest.importorskip("openpyxl")
    data = export(sample_spec(), "xlsx")
    assert isinstance(data, bytes)
    wb = openpyxl.load_workbook(io.BytesIO(data))
    assert len(wb.sheetnames) == 1
    sheet = wb[wb.sheetnames[0]]
    assert sheet["A1"].value == "Daily Operations"
    # header row + first data cell
    values = [c.value for row in sheet.iter_rows() for c in row]
    assert "metric" in values
    assert "Sales" in values


def test_xlsx_sheet_title_sanitized():
    openpyxl = pytest.importorskip("openpyxl")
    item = ReportItem.of(
        headline="Q1: sales/revenue [West]*?",
        narrative="",
        table=pd.DataFrame({"a": [1]}),
        table_type=TableType.SINGLE_RESPONSE,
    )
    spec = ReportSpec(title="T", items=[item])
    wb = openpyxl.load_workbook(io.BytesIO(export(spec, "xlsx")))
    title = wb.sheetnames[0]
    assert len(title) <= 31
    assert not (set(title) & set("[]:*?/\\"))


def test_xlsx_empty_report_still_valid():
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.load_workbook(io.BytesIO(export(ReportSpec(title="Empty"), "xlsx")))
    assert wb.sheetnames  # at least one sheet


# --------------------------------------------------------------------------- pdf

def test_pdf_export_returns_pdf_bytes():
    pytest.importorskip("reportlab")
    data = export(sample_spec(), "pdf")
    assert isinstance(data, bytes)
    assert data[:4] == b"%PDF"


def test_pdf_writes_to_path(tmp_path):
    pytest.importorskip("reportlab")
    out = tmp_path / "r.pdf"
    export(sample_spec(), "pdf", path=str(out))
    assert out.exists()
    assert out.read_bytes()[:4] == b"%PDF"


# --------------------------------------------------------------------------- dispatch

def test_unknown_format_raises_valueerror():
    with pytest.raises(ValueError):
        export(sample_spec(), "json")


@pytest.mark.parametrize("fmt", STUB_FORMATS)
def test_stub_formats_raise_notimplemented(fmt):
    with pytest.raises(NotImplementedError):
        export(sample_spec(), fmt)


def test_supported_and_stub_formats_disjoint():
    assert not (set(SUPPORTED_FORMATS) & set(STUB_FORMATS))
