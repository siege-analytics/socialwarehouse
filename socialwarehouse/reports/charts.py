"""Chart embedding helpers.

A siege ``Argument.chart`` is a matplotlib ``Figure``. For HTML output the
framework embeds it as an ``<img>`` with a base64 ``data:`` URI (PNG or SVG),
so a rendered report is a single self-contained document with no external image
files. Matplotlib is an optional dependency (it ships with siege's ``reporting``
extra); when it is absent, :func:`figure_to_data_uri` returns an empty string
rather than raising, and the HTML simply omits the image.
"""

from __future__ import annotations

import base64
import io
from typing import Any, Optional

__all__ = ["figure_to_data_uri", "SUPPORTED_IMAGE_FORMATS"]

SUPPORTED_IMAGE_FORMATS = ("png", "svg")

_MIME = {"png": "image/png", "svg": "image/svg+xml"}


def figure_to_data_uri(fig: Any, fmt: str = "png", dpi: int = 150) -> str:
    """Render a matplotlib ``Figure`` to a ``data:`` URI string.

    Args:
        fig: A matplotlib ``Figure`` (or ``None``).
        fmt: ``"png"`` (raster) or ``"svg"`` (vector).
        dpi: Raster resolution for PNG output.

    Returns:
        A ``data:<mime>;base64,<...>`` URI, or ``""`` if ``fig`` is ``None`` or
        matplotlib is unavailable.
    """
    if fig is None:
        return ""
    if fmt not in SUPPORTED_IMAGE_FORMATS:
        raise ValueError(
            f"unsupported image format {fmt!r}; expected one of {SUPPORTED_IMAGE_FORMATS}"
        )

    buffer = io.BytesIO()
    try:
        fig.savefig(
            buffer,
            format=fmt,
            dpi=dpi,
            bbox_inches="tight",
            facecolor="white",
            edgecolor="none",
        )
    except Exception:
        return ""

    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:{_MIME[fmt]};base64,{encoded}"


def resolve_chart_img(chart: Any, fmt: str = "png") -> Optional[str]:
    """Return a data URI for ``chart`` if it is a renderable figure, else None."""
    if chart is None:
        return None
    uri = figure_to_data_uri(chart, fmt=fmt)
    return uri or None
