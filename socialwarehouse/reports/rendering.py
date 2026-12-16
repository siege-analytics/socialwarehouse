"""Build a template context from a report spec.

Django-free so it can be unit-tested without the template engine. The HTML view
(:mod:`socialwarehouse.reports.views`) feeds this context to
``render_to_string``; the context is a plain dict of already-rendered strings
(table HTML, chart ``data:`` URIs, resolved brand colours).
"""

from __future__ import annotations

from typing import Any, Dict, List

from .branding import resolve_branding
from .charts import resolve_chart_img
from .export import normalize_table
from .spec import ReportSpec

__all__ = ["build_report_context"]


def build_report_context(spec: ReportSpec, chart_format: str = "png") -> Dict[str, Any]:
    """Return the template context dict for ``spec``."""
    branding = resolve_branding(spec.theme)
    colors = branding.get("colors", {})
    fonts = branding.get("fonts", {})

    items: List[Dict[str, Any]] = []
    for item in spec.items:
        arg = item.argument
        df = normalize_table(arg.table)
        table_html = "" if df.empty else df.to_html(index=False, border=0, escape=True)
        items.append(
            {
                "headline": arg.headline,
                "narrative": arg.narrative,
                "base_note": arg.base_note or "",
                "source_note": arg.source_note or "",
                "table_html": table_html,
                "chart_img": resolve_chart_img(arg.chart, fmt=chart_format),
                "links": [
                    {
                        "kind": link.kind,
                        "id": link.id,
                        "label": link.label,
                        "url": link.url,
                    }
                    for link in item.links
                ],
            }
        )

    return {
        "title": spec.title,
        "subtitle": spec.subtitle,
        "client_name": spec.client_name,
        "prepared_by": spec.prepared_by,
        "source_note": spec.source_note,
        "colors": {
            "primary": colors.get("primary", "#1F2A44"),
            "secondary": colors.get("secondary", "#5B6B8C"),
            "accent": colors.get("accent", "#2E7D6B"),
            "text": colors.get("text_color", "#1A1A1A"),
            "background": colors.get("background", "#FFFFFF"),
        },
        "font_family": fonts.get("default_font", "Helvetica, Arial, sans-serif"),
        "items": items,
        "report_links": [
            {"kind": link.kind, "id": link.id, "label": link.label, "url": link.url}
            for link in spec.links
        ],
    }
