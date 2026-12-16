"""URL wiring for the reports app.

``ReportView`` is abstract (a subclass supplies the spec / warehouse query), so
this module ships no concrete routes. A downstream report registers its own::

    # socialwarehouse/urls.py
    path("webapp/reports/", include("socialwarehouse.reports.urls")),

    # socialwarehouse/reports/urls.py (a consumer's copy)
    from .views import ReportView
    urlpatterns = [path("daily/", MyDailyReportView.as_view(), name="daily")]
"""

from __future__ import annotations

app_name = "reports"

urlpatterns: list = []
