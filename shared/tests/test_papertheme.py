"""Tests for the clinical Paper theme (tokens, WCAG contrast, CSS scoping, Qt chrome)."""

from __future__ import annotations

import os
import re

import pytest
from PyQt6.QtGui import QPalette
from PyQt6.QtWidgets import QApplication

from kioku import advanced, papertheme, screenedges

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
app = QApplication.instance() or QApplication([])


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _blend(fg: tuple[int, int, int], alpha: float, bg: tuple[int, int, int]) -> tuple[float, float, float]:
    return tuple(fg[i] * alpha + bg[i] * (1.0 - alpha) for i in range(3))


def _luminance(rgb: tuple[float, float, float]) -> float:
    def channel(v: float) -> float:
        s = v / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(fg: tuple[float, float, float], bg: tuple[float, float, float]) -> float:
    l1, l2 = _luminance(fg), _luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize(
    ("night", "paper", "amoled", "expected"),
    [
        (False, False, False, "light"),
        (False, False, True, "light"),
        (False, True, False, "paper"),
        (False, True, True, "paper"),
        (True, False, False, "night"),
        (True, True, False, "night"),
        (True, False, True, "amoled"),
        (True, True, True, "amoled"),
    ],
)
def test_surface_mode_matrix(monkeypatch, night: bool, paper: bool, amoled: bool, expected: str) -> None:
    monkeypatch.setattr(screenedges, "_is_night_mode", lambda: night)
    meta = {
        advanced.DISPLAY_PAPER_KEY: paper,
        advanced.DISPLAY_AMOLED_KEY: amoled,
    }
    assert screenedges.surface_mode(meta) == expected


def test_paper_css_scopes_and_protects_medical_cards() -> None:
    for css in (papertheme.PAPER_CANVAS_CSS, papertheme.PAPER_BARS_CSS, papertheme.PAPER_CONTROLS_CSS):
        assert ":has(" not in css
        assert "$" not in css
        for decl in re.findall(r"(?<![a-z-])filter\s*:[^;{}]+", css):
            assert "brightness(" in decl or "none" in decl
        selectors = [m.group(1).strip() for m in re.finditer(r"([^{}]+)\{[^}]*\}", css)]
        assert selectors
        for sel in selectors:
            for part in sel.split(","):
                assert "html:not(.night-mode)" in part, part
    # Main canvas CSS must never force #qa, dialog, or img filters; the only
    # allowed body rule is the surgical light-mode body.card backdrop rule.
    assert not re.search(r"(?<![a-z-])filter\s*:", papertheme.PAPER_CANVAS_CSS)
    assert "#qa" not in papertheme.PAPER_CANVAS_CSS
    assert "dialog" not in papertheme.PAPER_CANVAS_CSS
    body_rules = [
        (m.group(1).strip(), m.group(2).strip())
        for m in re.finditer(r"([^{}]+)\{([^}]*)\}", papertheme.PAPER_CANVAS_CSS)
        if "body" in m.group(1)
    ]
    assert body_rules == [
        ("html:not(.night-mode) body.card:not(.nightMode):not(.night_mode)", "background-color: #f7f4ec !important;")
    ]
    assert "background-color: #f1ede2 !important;" in papertheme.PAPER_BARS_CSS
    assert "--kioku-sb-thumb: rgba(68, 64, 60, 0.24);" in papertheme.PAPER_CANVAS_CSS
    assert "QScrollBar:vertical" in papertheme.PAPER_QSS


def test_paper_wcag_aa_contrast_ratios() -> None:
    paper_bg = _hex_to_rgb(papertheme.PAPER_BG)
    panel_bg = _hex_to_rgb(papertheme.PAPER_PANEL)
    elev_bg = _hex_to_rgb(papertheme.PAPER_PANEL_ELEVATED)
    bars_bg = _hex_to_rgb(papertheme.PAPER_BARS_BG)

    assert _contrast(_hex_to_rgb(papertheme.PAPER_TEXT), paper_bg) >= 7.0
    assert _contrast(_hex_to_rgb(papertheme.PAPER_TEXT_SECONDARY), paper_bg) >= 7.0
    assert _contrast(_hex_to_rgb(papertheme.PAPER_TEXT_MUTED), paper_bg) >= 4.5
    assert _contrast(_hex_to_rgb(papertheme.PAPER_TEXT_FAINT), panel_bg) >= 4.5
    assert _contrast(_hex_to_rgb(papertheme.PAPER_TEXT_FAINT), elev_bg) >= 4.5
    assert _contrast(_hex_to_rgb(papertheme.PAPER_ACCENT), paper_bg) >= 4.5
    assert _contrast(_hex_to_rgb("#ffffff"), _hex_to_rgb(papertheme.PAPER_ACCENT_START)) >= 4.5
    assert _contrast(_hex_to_rgb("#ffffff"), _hex_to_rgb(papertheme.PAPER_ACCENT)) >= 7.0

    # .stattxt & .review-count over #f1ede2 bottom bar must pass WCAG AA
    assert _contrast(_hex_to_rgb(papertheme.PAPER_TEXT_SECONDARY), bars_bg) >= 7.0
    assert _contrast(_hex_to_rgb(papertheme.PAPER_OK_TEXT), bars_bg) >= 4.5

    # Review ease buttons over tinted #f1ede2 bottom bar must all meet WCAG AA (>= 4.5:1)
    assert _contrast(_hex_to_rgb("#b91c1c"), _blend((185, 28, 28), 0.11, bars_bg)) >= 4.5
    assert _contrast(_hex_to_rgb("#92400e"), _blend((146, 64, 14), 0.11, bars_bg)) >= 4.5
    assert _contrast(_hex_to_rgb("#166534"), _blend((21, 128, 61), 0.11, bars_bg)) >= 4.5
    assert _contrast(_hex_to_rgb("#004eb8"), _blend((0, 78, 184), 0.11, bars_bg)) >= 4.5


def test_paper_qt_palette_apply_idempotent_and_restores(monkeypatch) -> None:
    # Ensure Anki ThemeManager doesn't short-circuit the fallback QPalette/QSS path
    monkeypatch.setattr(papertheme, "_apply_anki_theme_style", lambda _app, restore_palette: False)
    orig_window = app.palette().color(QPalette.ColorRole.Window).name()
    orig_qss = app.styleSheet()

    try:
        assert papertheme.sync_qt_theme(None, True) is True
        assert app.palette().color(QPalette.ColorRole.Window).name() == papertheme.PAPER_BG
        assert app.palette().color(QPalette.ColorRole.Base).name() == papertheme.PAPER_PANEL
        assert app.palette().color(QPalette.ColorRole.WindowText).name() == papertheme.PAPER_TEXT
        # Verify Highlight/HighlightedText luminance gap >= 0.4 (patches._fix_highlighted_text)
        hi_bg = app.palette().color(QPalette.ColorRole.Highlight).lightnessF()
        hi_fg = app.palette().color(QPalette.ColorRole.HighlightedText).lightnessF()
        assert abs(hi_bg - hi_fg) >= 0.4
        assert papertheme.PAPER_QSS in app.styleSheet()

        # Idempotent second call
        assert papertheme.sync_qt_theme(None, True) is False

        # Clean restoration
        assert papertheme.sync_qt_theme(None, False) is True
        assert app.palette().color(QPalette.ColorRole.Window).name() == orig_window
        assert app.styleSheet() == orig_qss
    finally:
        papertheme.sync_qt_theme(None, False, force=True)


def test_style_did_init_hook_only_appends_in_paper_light(monkeypatch) -> None:
    monkeypatch.setattr(papertheme, "_is_paper_active", lambda meta=None: False)
    assert papertheme._append_paper_qss("base") == "base"
    monkeypatch.setattr(papertheme, "_is_paper_active", lambda meta=None: True)
    assert papertheme._append_paper_qss("base") == "base" + papertheme.PAPER_QSS
