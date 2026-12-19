"""Unit tests for the PostGIS materialization load-parity metric (SW#387).

Pure helper, no dagster/Django import, so this RUNS in the default CI lane
(unlike tests/orchestration/* which are all pytest.importorskip-skipped).
"""

from socialwarehouse.warehouse.materialization_metrics import compute_load_parity


def test_empty_target_exact_load_is_parity():
    rows_inserted, is_parity = compute_load_parity(100, 0, 100)
    assert rows_inserted == 100
    assert is_parity is True


def test_nonempty_target_exact_load_is_parity():
    # SW#387 regression: target already holds 5000 rows; a correct 100-row
    # load must still report parity. The old whole-table metric compared
    # source (100) against target_after (5100) and wrongly reported MISMATCH.
    rows_inserted, is_parity = compute_load_parity(100, 5000, 5100)
    assert rows_inserted == 100
    assert is_parity is True
    # Tamper check: the old whole-table comparison is the wrong answer here.
    assert (100 == 5100) is False


def test_short_load_is_mismatch():
    rows_inserted, is_parity = compute_load_parity(100, 5000, 5060)
    assert rows_inserted == 60
    assert is_parity is False


def test_double_write_detectable_as_mismatch():
    # A non-idempotent re-append of a 100-row load doubles the delta; parity
    # correctly flags it (the symptom SW#387 duplication surfaces once the
    # metric is fixed).
    rows_inserted, is_parity = compute_load_parity(100, 5000, 5200)
    assert rows_inserted == 200
    assert is_parity is False
