"""Operator-gated HTML report view.

``ReportView`` renders a :class:`~socialwarehouse.reports.spec.ReportSpec` to
branded HTML using the upstream siege engine
(``siege_utilities.reporting.render_html_report``). Access is gated: the
requester must be authenticated (``LoginRequiredMixin``) and pass
:meth:`ReportView.is_operator` (default: ``is_staff``). Subclass and set
``spec`` or override :meth:`get_spec`.

The web app is a thin read-only serving layer: this view renders records the
warehouse already produced; it owns no data and declares no models.
"""

from __future__ import annotations

from typing import Optional

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse, HttpResponseForbidden
from django.views import View

from .export import render_report_html
from .spec import ReportSpec

__all__ = ["ReportView", "render_report_html"]


class ReportView(LoginRequiredMixin, View):
    """Render a report spec as operator-gated branded HTML."""

    spec: Optional[ReportSpec] = None
    chart_format: str = "png"

    def get_spec(self, request) -> ReportSpec:
        if self.spec is not None:
            return self.spec
        raise NotImplementedError(
            "ReportView subclasses must set `spec` or override get_spec()"
        )

    def is_operator(self, user) -> bool:
        """Whether ``user`` may view reports. Default: staff users."""
        return bool(getattr(user, "is_staff", False))

    def get(self, request, *args, **kwargs) -> HttpResponse:
        if not self.is_operator(request.user):
            return HttpResponseForbidden("Reports are restricted to operators.")
        html = render_report_html(self.get_spec(request), chart_format=self.chart_format)
        return HttpResponse(html)
