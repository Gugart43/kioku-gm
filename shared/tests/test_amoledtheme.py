"""Tests for the AMOLED Adapted Dark theme (tokens, WCAG contrast, scoping, Qt chrome)."""

from __future__ import annotations

import os
import re

from PyQt6.QtGui import QPalette
from PyQt6.QtWidgets import QApplication

from kioku import amoledtheme, papertheme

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


def test_amoled_css_scopes_and_protects_medical_cards() -> None:
    for css in (amoledtheme.AMOLED_CANVAS_CSS, amoledtheme.AMOLED_BARS_CSS, amoledtheme.AMOLED_CONTROLS_CSS):
        assert ":has(" not in css
        assert "$" not in css
        assert not re.search(r"(?<![a-z-])filter\s*:", css)
        selectors = [m.group(1).strip() for m in re.finditer(r"([^{}]+)\{[^}]*\}", css)]
        assert selectors
        for sel in selectors:
            for part in sel.split(","):
                assert "html.night-mode" in part, part
    # Main canvas CSS must never force body, #qa, or dialog styles
    assert "body" not in amoledtheme.AMOLED_CANVAS_CSS
    assert "#qa" not in amoledtheme.AMOLED_CANVAS_CSS
    assert "dialog" not in amoledtheme.AMOLED_CANVAS_CSS
    assert "background-color: #000000 !important;" in amoledtheme.AMOLED_BARS_CSS
    assert "--kioku-sb-thumb: rgba(238, 241, 245, 0.20);" in amoledtheme.AMOLED_CANVAS_CSS
    assert "QScrollBar:vertical" in amoledtheme.AMOLED_QSS


def test_amoled_wcag_aa_contrast_ratios() -> None:
    black = _hex_to_rgb(amoledtheme.AMOLED_BG)
    card = _hex_to_rgb(amoledtheme.AMOLED_CARD)
    button = _hex_to_rgb(amoledtheme.AMOLED_BUTTON)
    row = _hex_to_rgb(amoledtheme.AMOLED_ROW_CURRENT)

    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_TEXT), black) >= 15.0
    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_TEXT), card) >= 15.0
    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_TEXT), button) >= 15.0
    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_TEXT_SUBTLE), card) >= 7.0
    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_TEXT_DISABLED), row) >= 4.5
    # Zero counts must pass WCAG AA on both card background and selected row
    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_TEXT_FAINT), card) >= 4.5
    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_TEXT_FAINT), row) >= 4.5
    # Deck counters & accent badge
    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_STATE_NEW), row) >= 7.0
    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_STATE_LEARN), row) >= 4.5
    assert _contrast(_hex_to_rgb(amoledtheme.AMOLED_STATE_REVIEW), row) >= 7.0
    assert _contrast(_hex_to_rgb("#ffffff"), _hex_to_rgb(amoledtheme.AMOLED_ACCENT)) >= 4.5
    # Reviewer tonal buttons on pure black
    assert _contrast(_hex_to_rgb("#93c5fd"), _blend((96, 165, 250), 0.18, black)) >= 7.0
    assert _contrast(_hex_to_rgb("#fca5a5"), _blend((248, 113, 113), 0.16, black)) >= 7.0
    assert _contrast(_hex_to_rgb("#fcd34d"), _blend((251, 191, 36), 0.16, black)) >= 7.0
    assert _contrast(_hex_to_rgb("#86efac"), _blend((74, 222, 128), 0.16, black)) >= 7.0
    assert _contrast(_hex_to_rgb("#7dd3fc"), _blend((56, 189, 248), 0.16, black)) >= 7.0


def test_unified_qt_surface_cycle_paper_amoled_and_restore(monkeypatch) -> None:
    monkeypatch.setattr(papertheme, "_apply_anki_theme_style", lambda _app, restore_palette: False)
    orig_window = app.palette().color(QPalette.ColorRole.Window).name()
    orig_qss = app.styleSheet()

    try:
        # Paper -> AMOLED -> Paper -> Night (restore) -> AMOLED -> Light (restore)
        assert papertheme.sync_qt_surface(None, "paper") is True
        assert app.palette().color(QPalette.ColorRole.Window).name() == papertheme.PAPER_BG
        assert papertheme.PAPER_QSS in app.styleSheet()
        assert amoledtheme.AMOLED_QSS not in app.styleSheet()

        assert papertheme.sync_qt_surface(None, "amoled") is True
        assert app.palette().color(QPalette.ColorRole.Window).name() == amoledtheme.AMOLED_BG
        assert app.palette().color(QPalette.ColorRole.Base).name() == amoledtheme.AMOLED_ELEVATED
        assert app.palette().color(QPalette.ColorRole.WindowText).name() == amoledtheme.AMOLED_TEXT
        hi_bg = app.palette().color(QPalette.ColorRole.Highlight).lightnessF()
        hi_fg = app.palette().color(QPalette.ColorRole.HighlightedText).lightnessF()
        assert abs(hi_bg - hi_fg) >= 0.4
        assert amoledtheme.AMOLED_QSS in app.styleSheet()
        assert papertheme.PAPER_QSS not in app.styleSheet()

        # Idempotent
        assert papertheme.sync_qt_surface(None, "amoled") is False

        # Restore to default Night
        assert papertheme.sync_qt_surface(None, "night") is True
        assert app.palette().color(QPalette.ColorRole.Window).name() == orig_window
        assert app.styleSheet() == orig_qss

        # Back to AMOLED then restore to Light
        assert papertheme.sync_qt_surface(None, "amoled") is True
        assert papertheme.sync_qt_surface(None, "light") is True
        assert app.palette().color(QPalette.ColorRole.Window).name() == orig_window
        assert app.styleSheet() == orig_qss
    finally:
        papertheme.sync_qt_surface(None, "light", force=True)


def test_style_did_init_hook_appends_matching_surface_qss(monkeypatch) -> None:
    monkeypatch.setattr(papertheme, "_current_surface_mode", lambda meta=None: "light")
    assert papertheme._append_surface_qss("base") == "base"
    monkeypatch.setattr(papertheme, "_current_surface_mode", lambda meta=None: "night")
    assert papertheme._append_surface_qss("base") == "base"
    monkeypatch.setattr(papertheme, "_current_surface_mode", lambda meta=None: "paper")
    assert papertheme._append_surface_qss("base") == "base" + papertheme.PAPER_QSS
    monkeypatch.setattr(papertheme, "_current_surface_mode", lambda meta=None: "amoled")
    assert papertheme._append_surface_qss("base") == "base" + amoledtheme.AMOLED_QSS
