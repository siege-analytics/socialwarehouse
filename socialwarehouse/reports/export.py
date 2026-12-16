"""Export dispatcher: ``export(spec, fmt) -> bytes``.

One entry point that renders a :class:`~socialwarehouse.reports.spec.ReportSpec`
to a document in a requested format:

* ``csv``  — stdlib :mod:`csv`, one section per report item.
* ``xlsx`` — :mod:`openpyxl`, one worksheet per report item.
* ``pdf``  — siege ``ReportGenerator.generate_pdf_report`` (reportlab).
* ``pptx`` / ``idml`` — wired into the dispatcher as ``NotImplementedError``
  stubs for a fast-follow.

Every exporter returns ``bytes``. ``export(spec, fmt, path=...)`` additionally
writes those bytes to ``path``. This module is Django-free.
"""

from __future__ import annotations

import csv
import io
import os
import tempfile
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

from .spec import ReportSpec

__all__ = ["export", "SUPPORTED_FORMATS", "STUB_FORMATS", "normalize_table"]

SUPPORTED_FORMATS = ("csv", "xlsx", "pdf")
STUB_FORMATS = ("pptx", "idml")


def export(spec: ReportSpec, fmt: str, path: Optional[str] = None) -> bytes:
    """Render ``spec`` to ``fmt`` and return the document bytes.

    Args:
        spec: The report to render.
        fmt: One of :data:`SUPPORTED_FORMATS` (or a :data:`STUB_FORMATS` value,
            which raises ``NotImplementedError``).
        path: If given, the bytes are also written to this filesystem path.

    Raises:
        ValueError: If ``fmt`` is unknown.
        NotImplementedError: If ``fmt`` is a not-yet-implemented stub format.
    """
    fmt = fmt.lower()
    exporter = _EXPORTERS.get(fmt)
    if exporter is None:
        known = ", ".join(sorted(set(SUPPORTED_FORMATS) | set(STUB_FORMATS)))
        raise ValueError(f"unknown export format {fmt!r}; known formats: {known}")

    data = exporter(spec, path)
    if path is not None and data is not None:
        # PDF writes the file itself (needs a real path); other exporters
        # produce bytes we persist here.
        if not os.path.exists(path) or fmt != "pdf":
            with open(path, "wb") as handle:
                handle.write(data)
    return data


# ---------------------------------------------------------------------------
# Table normalization
# ---------------------------------------------------------------------------

def normalize_table(table: Any) -> pd.DataFrame:
    """Coerce a report item's ``table`` to a flat ``DataFrame``.

    Accepts a siege ``Chain`` (via ``.to_dataframe()``), a ``DataFrame``, a
    mapping, a list of rows/records, or ``None``. A named index (e.g. a
    ``Chain``'s row-variable categories) is promoted to a leading column so it
    survives flat exports.
    """
    if table is None:
        return pd.DataFrame()
    if isinstance(table, pd.DataFrame):
        df = table
    elif hasattr(table, "to_dataframe"):
        df = table.to_dataframe()
    elif isinstance(table, dict):
        df = pd.DataFrame(table)
    elif isinstance(table, (list, tuple)):
        df = pd.DataFrame(list(table))
    else:
        raise TypeError(f"cannot normalize table of type {type(table).__name__}")

    if df.index.name is not None:
        df = df.reset_index()
    return df


# ---------------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------------

def _export_csv(spec: ReportSpec, path: Optional[str]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([spec.title])
    if spec.subtitle:
        writer.writerow([spec.subtitle])

    for item in spec.items:
        arg = item.argument
        writer.writerow([])
        writer.writerow([arg.headline])
        if arg.narrative:
            writer.writerow([arg.narrative])
        df = normalize_table(arg.table)
        if not df.empty:
            writer.writerow([str(c) for c in df.columns])
            for row in df.itertuples(index=False, name=None):
                writer.writerow(list(row))
        for link in item.links:
            writer.writerow([f"{link.kind}: {link.label}", link.url or ""])

    return buffer.getvalue().encode("utf-8")


# ---------------------------------------------------------------------------
# XLSX
# ---------------------------------------------------------------------------

def _export_xlsx(spec: ReportSpec, path: Optional[str]) -> bytes:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
    except Exception as exc:  # pragma: no cover - openpyxl is a declared dep
        raise RuntimeError(
            "openpyxl is required for xlsx export; install siege-utilities[reporting] "
            "or add openpyxl to the environment"
        ) from exc

    workbook = Workbook()
    workbook.remove(workbook.active)  # drop the default empty sheet

    used_titles: set = set()
    for index, item in enumerate(spec.items, start=1):
        arg = item.argument
        title = _safe_sheet_title(arg.headline or f"Item {index}", index, used_titles)
        sheet = workbook.create_sheet(title=title)

        sheet["A1"] = arg.headline
        sheet["A1"].font = Font(bold=True)
        row_cursor = 3

        df = normalize_table(arg.table)
        if not df.empty:
            headers = [str(c) for c in df.columns]
            for col, header in enumerate(headers, start=1):
                cell = sheet.cell(row=row_cursor, column=col, value=header)
                cell.font = Font(bold=True)
            row_cursor += 1
            for record in df.itertuples(index=False, name=None):
                for col, value in enumerate(record, start=1):
                    sheet.cell(row=row_cursor, column=col, value=_cell_value(value))
                row_cursor += 1

    if not workbook.sheetnames:
        # An empty report still yields a valid, openable workbook.
        workbook.create_sheet(title="Report")

    stream = io.BytesIO()
    workbook.save(stream)
    return stream.getvalue()


def _safe_sheet_title(raw: str, index: int, used: set) -> str:
    # Excel: <=31 chars, none of []:*?/\
    cleaned = "".join("_" if ch in "[]:*?/\\" else ch for ch in raw).strip() or f"Item {index}"
    cleaned = cleaned[:28]
    title = cleaned
    suffix = 1
    while title.lower() in used:
        title = f"{cleaned[:25]}_{suffix}"
        suffix += 1
    used.add(title.lower())
    return title


def _cell_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (int, float, str, bool)):
        return value
    if pd.isna(value):  # NaN / NaT
        return None
    return str(value)


# ---------------------------------------------------------------------------
# PDF (siege ReportGenerator)
# ---------------------------------------------------------------------------

def _export_pdf(spec: ReportSpec, path: Optional[str]) -> bytes:
    from siege_utilities.reporting.report_generator import ReportGenerator

    report_content = _build_report_content(spec)

    target = path
    tmp_dir: Optional[str] = None
    if target is None:
        tmp_dir = tempfile.mkdtemp(prefix="sw-report-")
        target = os.path.join(tmp_dir, "report.pdf")

    generator = _make_generator(ReportGenerator, spec, os.path.dirname(target) or ".")
    generator.generate_pdf_report(report_content, target)

    with open(target, "rb") as handle:
        data = handle.read()

    if tmp_dir is not None:
        try:
            os.remove(target)
            os.rmdir(tmp_dir)
        except OSError:
            pass
    return data


def _make_generator(report_generator_cls, spec: ReportSpec, output_dir: str):
    """Instantiate ReportGenerator, passing a theme/branding only if this siege
    version's constructor accepts it (the pinned version does not)."""
    import inspect

    from .branding import resolve_branding

    params = inspect.signature(report_generator_cls.__init__).parameters
    kwargs: Dict[str, Any] = {"output_dir": _as_path(output_dir)}
    if "theme" in params and spec.theme is not None and not isinstance(spec.theme, dict):
        kwargs["theme"] = spec.theme
    elif "branding_config" in params:
        kwargs["branding_config"] = resolve_branding(spec.theme)
    return report_generator_cls(spec.client_name, **kwargs)


def _as_path(output_dir: str):
    from pathlib import Path

    return Path(output_dir)


def _build_report_content(spec: ReportSpec) -> Dict[str, Any]:
    sections: List[Dict[str, Any]] = []
    for item in spec.items:
        arg = item.argument
        sections.append(
            {
                "type": "text",
                "title": arg.headline,
                "content": arg.narrative or "",
                "level": 1,
            }
        )
        df = normalize_table(arg.table)
        if not df.empty:
            sections.append(
                {
                    "type": "table",
                    "title": "",
                    "content": {"data": df, "headers": [str(c) for c in df.columns]},
                }
            )
        if arg.chart is not None:
            sections.append(
                {"type": "charts", "title": "", "content": {"charts": [arg.chart]}}
            )
    return {
        "metadata": {
            "title": spec.title,
            "subtitle": spec.subtitle,
            "author": spec.prepared_by,
            "client": spec.client_name,
        },
        "sections": sections,
    }


# ---------------------------------------------------------------------------
# Stubs (fast-follow)
# ---------------------------------------------------------------------------

def _export_pptx(spec: ReportSpec, path: Optional[str]) -> bytes:
    raise NotImplementedError(
        "pptx export is a fast-follow (SW#382 S2); wire siege "
        "reporting.powerpoint_generator here"
    )


def _export_idml(spec: ReportSpec, path: Optional[str]) -> bytes:
    raise NotImplementedError(
        "idml export is a fast-follow (SW#382 S2); wire siege reporting.idml_export here"
    )


_EXPORTERS: Dict[str, Callable[[ReportSpec, Optional[str]], bytes]] = {
    "csv": _export_csv,
    "xlsx": _export_xlsx,
    "pdf": _export_pdf,
    "pptx": _export_pptx,
    "idml": _export_idml,
}
