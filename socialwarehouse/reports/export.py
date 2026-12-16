"""Export dispatcher — thin glue over the siege reporting engine.

``export(spec, fmt) -> bytes`` routes to the upstream siege functions:

* ``csv`` / ``xlsx`` — ``siege_utilities.reporting.export_arguments``.
* ``html`` — ``siege_utilities.reporting.render_html_report``.
* ``pdf``  — ``siege_utilities.reporting.ReportGenerator.generate_pdf_report``.
* ``pptx`` / ``idml`` — ``NotImplementedError`` stubs (fast-follow).

Django-free.
"""

from __future__ import annotations

import os
import tempfile
from typing import Any, Dict, List, Optional

from .spec import ReportSpec

__all__ = ["export", "SUPPORTED_FORMATS", "STUB_FORMATS"]

SUPPORTED_FORMATS = ("csv", "xlsx", "html", "pdf")
STUB_FORMATS = ("pptx", "idml")


def export(spec: ReportSpec, fmt: str, path: Optional[str] = None) -> bytes:
    """Render ``spec`` to ``fmt`` bytes via the siege engine.

    Raises:
        ValueError: unknown format.
        NotImplementedError: not-yet-implemented stub format.
    """
    fmt = fmt.lower()
    if fmt in ("csv", "xlsx"):
        return _export_tabular(spec, fmt, path)
    if fmt == "html":
        return _export_html(spec, path)
    if fmt == "pdf":
        return _export_pdf(spec, path)
    if fmt in STUB_FORMATS:
        raise NotImplementedError(
            f"{fmt} export is a fast-follow (SW#382 S2); wire the siege "
            f"{'powerpoint_generator' if fmt == 'pptx' else 'idml_export'} engine here"
        )
    known = ", ".join(sorted(set(SUPPORTED_FORMATS) | set(STUB_FORMATS)))
    raise ValueError(f"unknown export format {fmt!r}; known formats: {known}")


def _export_tabular(spec: ReportSpec, fmt: str, path: Optional[str]) -> bytes:
    from siege_utilities.reporting import export_arguments

    return export_arguments(spec.arguments, fmt, path=path)


def _export_html(spec: ReportSpec, path: Optional[str]) -> bytes:
    data = render_report_html(spec).encode("utf-8")
    if path is not None:
        with open(path, "wb") as handle:
            handle.write(data)
    return data


def render_report_html(spec: ReportSpec, chart_format: str = "png") -> str:
    """Render ``spec`` to a branded HTML string via the siege engine."""
    from siege_utilities.reporting import render_html_report

    return render_html_report(
        spec.arguments,
        title=spec.title,
        subtitle=spec.subtitle or None,
        theme=spec.theme,
        client_name=spec.client_name or None,
        prepared_by=spec.prepared_by or None,
        source_note=spec.source_note or None,
        chart_format=chart_format,
        executive_summary=spec.executive_summary,
        glossary=spec.glossary,
    )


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
    """Instantiate ReportGenerator, passing theme/branding only when supported."""
    import inspect
    from pathlib import Path

    params = inspect.signature(report_generator_cls.__init__).parameters
    kwargs: Dict[str, Any] = {"output_dir": Path(output_dir)}
    if "theme" in params and spec.theme is not None and not isinstance(spec.theme, dict):
        kwargs["theme"] = spec.theme
    elif "branding_config" in params and isinstance(spec.theme, dict):
        kwargs["branding_config"] = spec.theme
    return report_generator_cls(spec.client_name, **kwargs)


def _build_report_content(spec: ReportSpec) -> Dict[str, Any]:
    from siege_utilities.reporting import table_to_dataframe

    sections: List[Dict[str, Any]] = []
    for arg in spec.arguments:
        sections.append(
            {"type": "text", "title": arg.headline, "content": arg.narrative or "", "level": 1}
        )
        df = table_to_dataframe(arg.table)
        if not df.empty:
            sections.append(
                {
                    "type": "table",
                    "title": "",
                    "content": {"data": df, "headers": [str(c) for c in df.columns]},
                }
            )
        if arg.chart is not None:
            sections.append({"type": "charts", "title": "", "content": {"charts": [arg.chart]}})
    return {
        "metadata": {
            "title": spec.title,
            "subtitle": spec.subtitle,
            "author": spec.prepared_by,
            "client": spec.client_name,
        },
        "sections": sections,
    }
