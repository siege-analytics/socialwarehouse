"""Reusable report framework (SW#382).

A thin, generic web-app serving layer on top of the ``siege_utilities``
reporting engine. It does not own data or declare ORM models; it renders
records the warehouse already produced into branded HTML and exportable
documents (CSV / XLSX / PDF, with PPTX / IDML stubbed for a fast-follow).

The public surface is:

* :mod:`socialwarehouse.reports.spec` — ``EntityRef``, ``ReportItem``,
  ``ReportSpec`` (wrapping siege ``Argument`` / ``Chain`` / ``TableType``).
* :mod:`socialwarehouse.reports.export` — ``export(spec, fmt)`` dispatcher.
* :mod:`socialwarehouse.reports.views` — ``ReportView`` (class-based HTML).

First downstream consumer: StoreMinder's Daily Operational Report
(storeminder-ai/storeminder#3966, epic #3893). Built generic, not
StoreMinder-specific.
"""

default_app_config = "socialwarehouse.reports.apps.ReportsConfig"
