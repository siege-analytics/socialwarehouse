# Reusable report framework / SW#382 — skeleton (design)

**Status:** Design v1 — S1 skeleton (this PR). S2–S5 are fast-follows.

**Parent:** SW#382 (reusable report framework).
**First downstream consumer:** StoreMinder Daily Operational Report
(storeminder-ai/storeminder#3966, epic #3893). Built generic, not
StoreMinder-specific.

## Goal

A thin, reusable web-app serving layer that renders records the warehouse has
already produced into branded reports — HTML in the browser and downloadable
documents (CSV / XLSX / PDF today; PPTX / IDML stubbed). It is built **on top of
the `siege_utilities` reporting engine**, reusing its primitives rather than
reinventing them.

This respects `docs/architecture.md`'s *warehouse-first, web-app-last* rule: the
`reports` app owns no data and declares **no ORM models**. It is a pure serving
layer over already-modelled records, so it adds no migrations and cannot invert
the design order.

## What is reused vs. what is new

Reused from `siege_utilities` (no reinvention):

| Concern | siege primitive |
|---|---|
| Atomic report unit (headline → narrative → table → chart) | `reporting.pages.page_models.Argument` |
| Table taxonomy | `reporting.pages.page_models.TableType` |
| Crosstab table | `survey.models.Chain` (+ `survey.build_chain`, `chain_to_argument`) |
| Chart rendering | `reporting.chart_generator.ChartGenerator` (matplotlib figures) |
| PDF generation | `reporting.report_generator.ReportGenerator.generate_pdf_report` |
| Brand tokens | `reporting.theming.theme.Theme` (when available — see pin note) |

New at the SW layer (what siege lacks):

- **`EntityRef(kind, id, label, url)`** — a typed link abstraction. siege's
  `Argument` has no link field, so links to domain entities (a store, an
  address, a geography) live at the spec layer.
- **`ReportItem`** — pairs a reused `Argument` with its `EntityRef` links
  without mutating siege's dataclass.
- **`ReportSpec`** — a render-agnostic report description consumed by both the
  HTML view and the export dispatcher.
- **`ReportView`** — a class-based Django view rendering a spec to branded HTML.
- **`export(spec, fmt)`** — a one-entry-point format dispatcher.

## Module layout (`socialwarehouse/reports/`)

```
reports/
├── apps.py        ReportsConfig (label sw_reports); no models.py → no migrations
├── spec.py        EntityRef, ReportItem, ReportSpec (+ re-exports Argument/TableType/build_chain)
├── branding.py    resolve_branding(theme) → siege branding_config dict (theming-optional)
├── fonts.py       register_report_fonts() — reportlab + matplotlib; no-op-safe
├── charts.py      figure_to_data_uri() — matplotlib Figure → <img> data: URI
├── export.py      export(spec, fmt[, path]) → bytes; csv/xlsx/pdf + pptx/idml stubs
├── rendering.py   build_report_context() — Django-free context builder
├── views.py       ReportView, render_report_html() — Django
└── templates/reports/report.html   branded, self-contained HTML
```

`spec` / `branding` / `fonts` / `charts` / `export` / `rendering` are
deliberately **Django-free** so the spec and exporters unit-test without the ORM
or a database. Only `views.py` imports Django.

## Export dispatcher

`export(spec, fmt, path=None) -> bytes`:

- **csv** — stdlib `csv`, one section per report item (headline, narrative,
  table, entity links).
- **xlsx** — `openpyxl`, one worksheet per report item (sheet titles sanitized
  to Excel's constraints).
- **pdf** — delegates to siege `ReportGenerator.generate_pdf_report`; text +
  table + chart sections per item. Charts are passed as matplotlib figures,
  which siege's `_process_chart_list` accepts directly.
- **pptx / idml** — registered in the dispatcher but raise `NotImplementedError`
  (fast-follow, S2). Keeping them in the registry means the dispatcher's shape
  is final; only the bodies change.

Tables are normalized via `normalize_table()`: a `Chain` (`.to_dataframe()`), a
`DataFrame`, a mapping, or a list of records all become a flat `DataFrame`; a
named index (a `Chain`'s row-variable categories) is promoted to a column so it
survives flat exports.

## Theming and the siege pin (important)

SocialWarehouse pins `siege-utilities` to commit `d77c54c8` (a v3.23.0 hotfix).
**That pinned commit predates `siege_utilities.reporting.theming`** — the
theming package does not exist there. So:

- `branding.resolve_branding()` **guards** the theming import. With theming
  absent it returns a neutral default `branding_config`; with it present (a
  future pin) it uses `get_theme(name).to_branding_config()` or a passed
  `Theme`. A pre-built `branding_config` dict is always accepted.
- `export._make_generator()` inspects `ReportGenerator.__init__` and passes a
  `theme` / `branding_config` only if that siege version's constructor accepts
  it. The pinned constructor takes only `(client_name, output_dir)`, so PDF
  builds use siege's default branding until the pin advances — then themed PDFs
  light up with no SW code change.

This is why the dep bump keeps the **same pinned commit** (`[geo]` →
`[geo,reporting]`): it pulls siege's reporting extra (reportlab, matplotlib,
etc.) onto the pinned tree without moving the pin. `openpyxl` (xlsx) is added as
a direct SW dependency since siege's reporting extra does not cover it.

Font registration (`register_report_fonts`, Alexandria/Sora) is **no-op-safe**:
SW does not yet vendor the brand TTFs, so with no font files present it registers
nothing and returns `[]`, never raising. Dropping TTFs into a directory and
passing it as `font_dir` activates registration against both reportlab's
`pdfmetrics` and matplotlib's font manager.

## Tests

`tests/unit/reports/` — all DB-free:

- `test_spec.py` — `EntityRef`, `ReportItem.of`, `ReportSpec`, siege re-exports.
- `test_export.py` — csv / xlsx / pdf round-trips, `normalize_table` variants,
  unknown-format `ValueError`, pptx/idml `NotImplementedError`.
- `test_branding_fonts.py` — branding resolution (default / dict / theme /
  unknown) and no-op-safe font registration.
- `test_charts.py` — figure → data URI (png/svg), None/bad-format handling.
- `test_html_render.py` — template render: title, table, chart `<img>`, entity
  anchor, and HTML escaping; `ReportView.get_spec` contract.

The pdf/chart tests `importorskip` reportlab/matplotlib; CI installs siege's
reporting extra, so they run (not skip) there, keeping the accepted-skip count
at its baseline of 8.

## Fast-follows (not in this PR)

- **S2** — implement pptx (siege `powerpoint_generator`) and idml
  (`idml_export`) exporters; wire charts into themed PDFs once the pin carries
  theming.
- **S3–S5** — per SW#382: richer layout controls, a StoreMinder Daily
  Operational Report built on this framework (#3966), and warehouse-query
  adapters that turn gold-tier rows into `ReportSpec`s.
