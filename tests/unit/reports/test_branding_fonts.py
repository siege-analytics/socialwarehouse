"""Branding resolution + no-op-safe font registration tests."""

from __future__ import annotations

from socialwarehouse.reports.branding import (
    DEFAULT_BRANDING,
    resolve_branding,
)
from socialwarehouse.reports.fonts import (
    DEFAULT_FAMILIES,
    find_font_file,
    register_report_fonts,
)


# --------------------------------------------------------------------------- branding

def test_resolve_branding_none_returns_default():
    out = resolve_branding(None)
    assert out["colors"]["primary"] == DEFAULT_BRANDING["colors"]["primary"]
    # a copy, not the shared mutable default
    assert out is not DEFAULT_BRANDING


def test_resolve_branding_dict_passthrough():
    custom = {"colors": {"primary": "#123456"}}
    assert resolve_branding(custom) is custom


def test_resolve_branding_theme_object():
    class _Theme:
        def to_branding_config(self):
            return {"colors": {"primary": "#abcdef"}}

    assert resolve_branding(_Theme())["colors"]["primary"] == "#abcdef"


def test_resolve_branding_unknown_name_falls_back_safely():
    # With theming absent (pinned siege) or an unknown name, fall back to the
    # neutral default rather than raising.
    out = resolve_branding("definitely-not-a-real-theme-xyz")
    assert out["colors"]["primary"] == DEFAULT_BRANDING["colors"]["primary"]


def test_resolve_branding_unknown_type_falls_back():
    assert resolve_branding(12345)["colors"]["primary"] == DEFAULT_BRANDING["colors"]["primary"]


# --------------------------------------------------------------------------- fonts

def test_register_report_fonts_no_dir_is_noop():
    assert register_report_fonts(None) == []


def test_register_report_fonts_missing_dir_is_noop():
    assert register_report_fonts("/no/such/dir/anywhere") == []


def test_default_families_present():
    assert "Alexandria" in DEFAULT_FAMILIES
    assert "Sora" in DEFAULT_FAMILIES


def test_find_font_file_locates_ttf(tmp_path):
    (tmp_path / "Alexandria.ttf").write_bytes(b"not-a-real-font")
    found = find_font_file("Alexandria", str(tmp_path))
    assert found is not None
    assert found.endswith("Alexandria.ttf")


def test_register_report_fonts_invalid_ttf_is_noop_safe(tmp_path):
    # A present-but-invalid font file must not raise: the contract is that
    # registration failures are swallowed and a list is always returned.
    (tmp_path / "Alexandria.ttf").write_bytes(b"not-a-real-font")
    result = register_report_fonts(str(tmp_path), families=["Alexandria"])
    assert isinstance(result, list)
