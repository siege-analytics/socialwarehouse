# Reusable report framework / SW#382 — thin web-app glue (design)

**Status:** Design v2 — upstream-first. The reusable engine moved to
`siege_utilities`; this app is the thin Django consumer.

**Parent:** SW#382 (reusable report framework).
**Upstream dependency:** siege_utilities#2160/#2161 — the reporting-engine
additions (HTML renderer, CSV/XLSX export, `Argument.links`, font helper).
**First downstream consumer:** StoreMinder Daily Operational Report
(storeminder-ai/storeminder#3966, epic #3893).

## Architecture — engine upstream, glue here

Per Dheeraj's re-scope (2026-12-16), the **generic reporting engine lives in
`siege_utilities.reporting`** (so every siege consumer can reuse it), and
SocialWarehouse's `reports` app is only the web-app glue on top:

| Concern | Where it lives |
|---|---|
| HTML render (Argument → branded standalone HTML) | siege `reporting.render_html_report` |
| CSV / XLSX export (Chain/DataFrame → bytes/path) | siege `reporting.export_arguments` / `export_table` |
| Link/anchor abstraction on an `Argument` | siege `reporting.ReportLink` + `Argument.links` |
| Font registration (reportlab + matplotlib) | siege `reporting.register_report_fonts` |
| PDF | siege `reporting.ReportGenerator.generate_pdf_report` |
| **Web-app spec, operator gating, HTTP view, export dispatch** | **`socialwarehouse.reports` (this app)** |

This keeps *warehouse-first / web-app-last* (`docs/architecture.md`): the app
owns no data and declares **no ORM models** (no migrations). It is a serving
layer over records the warehouse already produced.

## This app (`socialwarehouse/reports/`)

```
reports/
├── apps.py     ReportsConfig (label sw_reports); no models.py → no migrations
├── spec.py     EntityRef (→ siege ReportLink), make_argument(), ReportSpec
├── export.py   export(spec, fmt[, path]) dispatcher → siege engine functions
├── views.py    ReportView (operator-gated) → siege render_html_report
└── urls.py     app_name + extension point (consumers register concrete routes)
```

- **`EntityRef(kind, id, label, url)`** is a web-app-friendly domain link that
  maps to siege's generic `ReportLink` via `.to_report_link()`. `make_argument`
  attaches those links to the siege `Argument.links` field (new upstream).
- **`export(spec, fmt)`** routes: `csv`/`xlsx` → `export_arguments`; `html` →
  `render_html_report`; `pdf` → `ReportGenerator`; `pptx`/`idml` →
  `NotImplementedError` (fast-follow).
- **`ReportView`** is operator-gated: `LoginRequiredMixin` + an overridable
  `is_operator(user)` (default `is_staff`). A non-operator gets `403`; the view
  returns the siege-rendered HTML as an `HttpResponse`. No Django template is
  needed — siege emits a complete standalone document.

## Dependency pin

`pyproject.toml` and `docker/python-computation/requirements.txt` pin
`siege-utilities[geo,reporting]` to the **SU#2161 feature-branch commit**
(interim) so SW builds and tests against the engine it consumes. Re-pin to a
`develop`/release commit once that SU PR merges. `openpyxl` is no longer a
direct SW dependency — it arrives transitively via siege (a core siege dep).

## Tests

`tests/unit/reports/` — all DB-free:

- `test_spec.py` — `EntityRef → ReportLink` mapping, `make_argument` link
  attachment, siege re-exports.
- `test_export.py` — csv/xlsx/html/pdf dispatch delegating to siege, unknown
  format `ValueError`, pptx/idml `NotImplementedError`.
- `test_views.py` — operator gating (staff 200, non-operator 403, anonymous
  redirect) and the `get_spec`/`is_operator` contract (via `RequestFactory`,
  no database).

## Fast-follows (not in this PR)

- Re-pin siege to a merged `develop`/release commit once SU#2161 lands.
- Implement `pptx`/`idml` once the siege engine exposes those export helpers.
- A concrete StoreMinder Daily Operational Report `ReportView` subclass (#3966)
  with its warehouse-query `get_spec`.
