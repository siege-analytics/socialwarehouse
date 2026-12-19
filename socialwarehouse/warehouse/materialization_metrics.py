"""Pure metrics helpers for PostGIS materialization monitoring.

Co-located with ``MaterializationRecord`` (``warehouse.models.monitoring``)
but deliberately free of any Django / dagster / pyspark import, so it is
unit-testable in the default CI lane. The orchestration package eagerly
imports dagster via its ``__init__``, so a helper living there could not be
imported (and tested) without the optional ``orchestration`` extra.
"""

from __future__ import annotations


def compute_load_parity(
    source_row_count: int,
    target_rows_before: int,
    target_rows_after: int,
) -> tuple[int, bool]:
    """Return ``(rows_inserted, is_parity)`` for one PostGIS materialization load.

    ``rows_inserted`` is the DELTA in the target table's row count across the
    load (``after - before``); ``is_parity`` is whether that delta equals the
    number of rows read from the source.

    SW#387: the previous metric compared ``source_row_count`` against the
    target's whole-table ``COUNT(*)`` (``target_rows_after`` alone). That is
    only correct when the target was empty before and exactly one load ever
    ran; against a target that already holds rows (a prior load, or rows the
    app wrote in place) it reported a false ``MISMATCH`` for a perfectly
    correct load. Measuring the delta compares this-load-written vs
    this-load-read, which is the intended signal.
    """
    rows_inserted = target_rows_after - target_rows_before
    return rows_inserted, (rows_inserted == source_row_count)
