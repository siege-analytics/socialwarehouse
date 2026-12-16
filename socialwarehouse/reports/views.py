"""Class-based HTML report view.

``ReportView`` renders a :class:`~socialwarehouse.reports.spec.ReportSpec` to a
branded HTML page (charts embedded as ``<img>`` data URIs, brand colours from
the resolved theme). Subclass it and either set ``spec`` or override
:meth:`ReportView.get_spec`.

The web app is a thin read-only serving layer: this view renders records the
warehouse already produced; it owns no data and declares no models.
"""

from __future__ import annotations

from typing import Any, Dict

from django.template.loader import render_to_string
from django.views.generic import TemplateView

from .rendering import build_report_context
from .spec import ReportSpec

__all__ = ["ReportView", "render_report_html"]

TEMPLATE_NAME = "reports/report.html"


def render_report_html(spec: ReportSpec, chart_format: str = "png") -> str:
    """Render ``spec`` to a branded HTML string."""
    context = build_report_context(spec, chart_format=chart_format)
    return render_to_string(TEMPLATE_NAME, context)


class ReportView(TemplateView):
    """Render a report spec as branded HTML.

    Subclasses provide the spec by setting the ``spec`` attribute or overriding
    :meth:`get_spec` (e.g. to build it from request parameters / a warehouse
    query).
    """

    template_name = TEMPLATE_NAME
    spec: ReportSpec | None = None
    chart_format: str = "png"

    def get_spec(self) -> ReportSpec:
        if self.spec is not None:
            return self.spec
        raise NotImplementedError(
            "ReportView subclasses must set `spec` or override get_spec()"
        )

    def get_context_data(self, **kwargs: Any) -> Dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.update(build_report_context(self.get_spec(), chart_format=self.chart_format))
        return context
