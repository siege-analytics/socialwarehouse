"""Brand resolution for the report framework.

Maps a spec's ``theme`` (a bundled theme name, a ``siege_utilities`` ``Theme``,
a pre-built ``branding_config`` mapping, or ``None``) to the nested
``branding_config`` dict the siege chart/PDF engines read
(``branding_config['colors']['primary']`` ...).

The ``siege_utilities.reporting.theming`` package is a newer addition and is
*absent* at SocialWarehouse's pinned siege commit, so the theming import is
guarded: when it is unavailable, a neutral default branding is used. This keeps
the framework working on the current pin and lets it pick up real themes the
moment the pin advances.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

__all__ = ["DEFAULT_BRANDING", "resolve_branding", "theming_available"]

# A neutral, non-client-specific default. Matches the shape
# ``Theme.to_branding_config()`` produces so downstream engines read it the
# same way whether it came from a theme or this fallback.
DEFAULT_BRANDING: Dict[str, Any] = {
    "name": "SocialWarehouse",
    "colors": {
        "primary": "#1F2A44",
        "secondary": "#5B6B8C",
        "accent": "#2E7D6B",
        "text_color": "#1A1A1A",
        "header_footer_text_color": "#5B6B8C",
        "background": "#FFFFFF",
    },
    "fonts": {
        "default_font": "Helvetica",
    },
    "page_margins": {"top": 1.0, "bottom": 1.0, "left": 0.75, "right": 0.75},
}


def theming_available() -> bool:
    """Whether the siege theming package is importable at this siege version."""
    try:
        import siege_utilities.reporting.theming  # noqa: F401

        return True
    except Exception:
        return False


def resolve_branding(theme: Any = None) -> Dict[str, Any]:
    """Return a ``branding_config`` mapping for ``theme``.

    * ``None`` -> :data:`DEFAULT_BRANDING`.
    * ``dict`` -> returned as-is (assumed already a ``branding_config``).
    * object with ``.to_branding_config()`` (a siege ``Theme``) -> rendered.
    * ``str`` -> looked up as a bundled theme name when theming is available,
      else :data:`DEFAULT_BRANDING`.
    """
    if theme is None:
        return dict(DEFAULT_BRANDING)

    if isinstance(theme, dict):
        return theme

    to_branding = getattr(theme, "to_branding_config", None)
    if callable(to_branding):
        return to_branding()

    if isinstance(theme, str):
        resolved = _load_named_theme(theme)
        if resolved is not None:
            return resolved
        return dict(DEFAULT_BRANDING)

    # Unknown type: fail safe rather than raise, so a bad theme never breaks a
    # report render.
    return dict(DEFAULT_BRANDING)


def _load_named_theme(name: str) -> Optional[Dict[str, Any]]:
    try:
        from siege_utilities.reporting.theming import get_theme
    except Exception:
        return None
    try:
        return get_theme(name).to_branding_config()
    except Exception:
        return None
