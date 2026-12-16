"""ReportView tests: operator gating + HTML render (no database needed)."""

from __future__ import annotations

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.test import RequestFactory

from socialwarehouse.reports.views import ReportView

from ._fixtures import sample_spec


class _DemoReportView(ReportView):
    spec = sample_spec()


def _get(user):
    request = RequestFactory().get("/webapp/reports/demo/")
    request.user = user
    return _DemoReportView.as_view()(request)


def test_staff_user_gets_html_200():
    resp = _get(User(username="op", is_staff=True, is_active=True))
    assert resp.status_code == 200
    body = resp.content.decode("utf-8")
    assert "<title>Operational Report</title>" in body
    assert "Daily Operations" in body


def test_non_operator_forbidden_403():
    resp = _get(User(username="plain", is_staff=False, is_active=True))
    assert resp.status_code == 403


def test_anonymous_redirected_to_login():
    resp = _get(AnonymousUser())
    # LoginRequiredMixin redirects unauthenticated users.
    assert resp.status_code in (301, 302)


def test_get_spec_requires_spec():
    view = ReportView()
    with pytest.raises(NotImplementedError):
        view.get_spec(None)


def test_is_operator_default_is_staff():
    view = ReportView()
    assert view.is_operator(User(username="a", is_staff=True)) is True
    assert view.is_operator(User(username="b", is_staff=False)) is False
