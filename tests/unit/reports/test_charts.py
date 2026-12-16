"""Chart embedding tests (matplotlib Figure -> data: URI)."""

from __future__ import annotations

import pytest

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from socialwarehouse.reports.charts import (  # noqa: E402
    figure_to_data_uri,
    resolve_chart_img,
)


def _make_figure():
    fig, ax = plt.subplots()
    ax.plot([0, 1, 2], [1, 3, 2])
    return fig


def test_figure_to_data_uri_png():
    fig = _make_figure()
    try:
        uri = figure_to_data_uri(fig, fmt="png")
    finally:
        plt.close(fig)
    assert uri.startswith("data:image/png;base64,")
    assert len(uri) > 64


def test_figure_to_data_uri_svg():
    fig = _make_figure()
    try:
        uri = figure_to_data_uri(fig, fmt="svg")
    finally:
        plt.close(fig)
    assert uri.startswith("data:image/svg+xml;base64,")


def test_figure_to_data_uri_none_is_empty():
    assert figure_to_data_uri(None) == ""


def test_figure_to_data_uri_bad_format_raises():
    fig = _make_figure()
    try:
        with pytest.raises(ValueError):
            figure_to_data_uri(fig, fmt="gif")
    finally:
        plt.close(fig)


def test_resolve_chart_img_none_returns_none():
    assert resolve_chart_img(None) is None


def test_resolve_chart_img_figure_returns_uri():
    fig = _make_figure()
    try:
        assert resolve_chart_img(fig).startswith("data:image/png;base64,")
    finally:
        plt.close(fig)
