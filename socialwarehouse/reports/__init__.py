"""Reports app — thin Django glue over the siege_utilities reporting engine.

The reusable engine (HTML rendering, CSV/XLSX export, `Argument.links`, font
registration) lives upstream in ``siege_utilities.reporting`` (SU#2160/#2161).
This app is only the web-app layer on top of it:

* :mod:`socialwarehouse.reports.spec` — ``EntityRef`` + ``ReportSpec`` that map
  StoreMinder/warehouse concepts onto siege ``Argument`` + ``ReportLink``.
* :mod:`socialwarehouse.reports.export` — ``export(spec, fmt)`` dispatcher that
  calls the siege engine functions.
* :mod:`socialwarehouse.reports.views` — ``ReportView`` (operator-gated),
  rendering HTML via ``siege_utilities.reporting.render_html_report``.

It owns no data and declares no ORM models (no migrations), honoring
warehouse-first / web-app-last. First downstream consumer: StoreMinder's Daily
Operational Report (storeminder-ai/storeminder#3966, epic #3893).
"""

default_app_config = "socialwarehouse.reports.apps.ReportsConfig"
