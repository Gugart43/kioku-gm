"""Clinical Paper theme for Light Mode (warm low-fatigue reading surfaces)
and unified Qt chrome surface manager for both Paper and AMOLED themes.

Inherits only the core palette from the clinical Paper theme: warm off-white
paper background (#f7f4ec), elevated panels (#fcfaf5 / #efece2), warm ink
(#1c1917 / #44403c / #57534e), warm borders (#ded9cb / #c8c1b0), deep blue
accent (#004eb8), semantic colors (#b91c1c / #15803d / #92400e) and warm
subtle shadows.

All WebView CSS rules are scoped with ``html:not(.night-mode)`` so they apply
from the very first paint without FOUC and never leak into Night Mode or
AMOLED true-black surfaces. Card inner containers (e.g. AnkiMBR v4) and medical
images/lightboxes remain untouched.
"""

from __future__ import annotations

import logging
from typing import Any, Literal

logger = logging.getLogger("kioku.papertheme")

PAPER_BG = "#f7f4ec"
PAPER_PANEL = "#fcfaf5"
PAPER_PANEL_ELEVATED = "#efece2"
PAPER_PANEL_SECONDARY = "#e3dfd2"
PAPER_PANEL_HOVER = "#d5d0c0"
PAPER_BARS_BG = "#f1ede2"

PAPER_TEXT = "#1c1917"
PAPER_TEXT_SECONDARY = "#44403c"
PAPER_TEXT_MUTED = "#57534e"
PAPER_TEXT_FAINT = "#66605a"  # WCAG AA >= 4.5:1 on both #fcfaf5 and #efece2

PAPER_BORDER_SUBTLE = "#ded9cb"
PAPER_BORDER_STRONG = "#c8c1b0"

PAPER_ACCENT = "#004eb8"
PAPER_ACCENT_START = "#0060c2"
PAPER_ACCENT_HOVER = "#003d91"

PAPER_DANGER = "#b91c1c"
PAPER_OK = "#15803d"
PAPER_OK_TEXT = "#166534"  # WCAG AA >= 4.5:1 on tinted paper button/pill and #f1ede2
PAPER_WARN = "#92400e"

# Main webview (mw.web) & shared Anki CSS variables.
# Warms only the outer Reviewer backdrop (body.card in light mode) using
# background-color only (never shorthand background, color, #qa, img, dialog,
# or [data-ambr-zoom]) so AnkiMBR v4 inner cards & ECGs remain intact.
PAPER_CANVAS_CSS = (
    "html:not(.night-mode) {"
    " color-scheme: light;"
    " --canvas: #f7f4ec;"
    " --canvas-elevated: #fcfaf5;"
    " --canvas-inset: #efece2;"
    " --canvas-overlay: #fcfaf5;"
    " --canvas-code: #efece2;"
    " --canvas-glass: rgba(252, 250, 245, 0.88);"
    " --border-radius-medium: 16px;"
    " --kioku-deck-shadow: 0 8px 24px -6px rgba(28, 25, 23, 0.08),"
    " 0 2px 6px -1px rgba(28, 25, 23, 0.04), inset 0 1px 0 0 rgba(255, 255, 255, 0.78);"
    " --fg: #1c1917;"
    " --fg-subtle: #44403c;"
    " --fg-disabled: #57534e;"
    " --fg-faint: #66605a;"
    " --fg-link: #004eb8;"
    " --border: #c8c1b0;"
    " --border-subtle: #ded9cb;"
    " --border-strong: #c8c1b0;"
    " --border-focus: #004eb8;"
    " --button-bg: #fcfaf5;"
    " --button-gradient-start: #fcfaf5;"
    " --button-gradient-end: #efece2;"
    " --button-hover-border: #c8c1b0;"
    " --button-disabled: rgba(227, 223, 210, 0.65);"
    " --button-primary-bg: #004eb8;"
    " --button-primary-gradient-start: #0060c2;"
    " --button-primary-gradient-end: #004eb8;"
    " --button-primary-disabled: rgba(0, 78, 184, 0.42);"
    " --highlight-bg: rgba(0, 78, 184, 0.14);"
    " --highlight-fg: #1c1917;"
    " --selected-bg: rgba(0, 78, 184, 0.12);"
    " --selected-fg: #1c1917;"
    " --shadow: rgba(28, 25, 23, 0.09);"
    " --shadow-inset: rgba(28, 25, 23, 0.07);"
    " --shadow-subtle: rgba(28, 25, 23, 0.05);"
    " --shadow-focus: rgba(0, 78, 184, 0.28);"
    " --scrollbar-bg: rgba(68, 64, 60, 0.24);"
    " --scrollbar-bg-hover: rgba(68, 64, 60, 0.38);"
    " --scrollbar-bg-active: rgba(68, 64, 60, 0.50);"
    " --kioku-sb-thumb: rgba(68, 64, 60, 0.24);"
    " --accent-card: #004eb8;"
    " --accent-note: #15803d;"
    " --accent-danger: #b91c1c;"
    " --state-new: #004eb8;"
    " --state-learn: #b91c1c;"
    " --state-review: #15803d;"
    " --state-buried: #92400e;"
    " background-color: #f7f4ec;"
    " background-image: radial-gradient(ellipse 85% 42% at 50% -10%, rgba(0, 78, 184, 0.055), transparent 70%);"
    " background-attachment: fixed;"
    "}"
    "html:not(.night-mode) body.card:not(.nightMode):not(.night_mode) { background-color: #f7f4ec !important; }"
    "html:not(.night-mode) a.deck { color: #1c1917; }"
    "html:not(.night-mode) tr.deck td { border-bottom: 1px solid rgba(28, 25, 23, 0.05); }"
    "html:not(.night-mode) tr.current td,"
    " html:not(.night-mode) tr.deck:hover td {"
    " background: rgba(239, 236, 226, 0.86);"
    " box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.65), inset 0 -1px 0 rgba(28, 25, 23, 0.04); }"
    "html:not(.night-mode) tr.deck:active td { background: rgba(227, 223, 210, 0.92); }"
    "html:not(.night-mode) .zero-count { color: #66605a; }"
    "html:not(.night-mode) .gears { opacity: 0.65; }"
    "html:not(.night-mode) .callout {"
    " background: rgba(239, 236, 226, 0.84); border: 1px solid rgba(200, 193, 176, 0.62);"
    " border-radius: 12px; box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.65);"
    " backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); }"
)

# Top toolbar & bottom bar chrome (never injected into mw.web)
PAPER_BARS_CSS = (
    PAPER_CANVAS_CSS
    + "html:not(.night-mode) { --canvas-glass: #f1ede2; }"
    "html:not(.night-mode) body { background-color: #f1ede2 !important; }"
    "html:not(.night-mode) body.fancy { margin-bottom: 0; }"
    "html:not(.night-mode) .header {"
    " background-color: #f1ede2; border-bottom: 1px solid rgba(200, 193, 176, 0.58);"
    " box-shadow: inset 0 -1px 0 rgba(255, 255, 255, 0.45); }"
    "html:not(.night-mode) body.fancy .toolbar,"
    " html:not(.night-mode) body.fancy:not(.flat) .toolbar {"
    " flex: 1 1 auto; background: transparent; border: none; border-radius: 0;"
    " box-shadow: none; backdrop-filter: none; box-sizing: border-box; }"
    "html:not(.night-mode) body.fancy .hitem,"
    " html:not(.night-mode) body.fancy:not(.flat) .hitem {"
    " background: transparent; color: #1c1917; border: 1px solid transparent;"
    " border-radius: 8px; box-shadow: none; }"
    "html:not(.night-mode) body.fancy .hitem:hover { background: #e9e4d7; border-color: transparent; }"
    "html:not(.night-mode) body.fancy .hitem:active { background: #e3dfd2; border-color: transparent; box-shadow: none; }"
    "html:not(.night-mode) body.fancy .hitem.normal-sync { color: #004eb8 !important; font-weight: 700; }"
    "html:not(.night-mode) body.fancy .hitem.full-sync { color: #b91c1c !important; font-weight: 700; }"
    "html:not(.night-mode) #outer {"
    " border-top: 1px solid rgba(200, 193, 176, 0.60); background-color: #f1ede2;"
    " box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.72); }"
    "html:not(.night-mode) #outer > #header button {"
    " background: rgba(252, 250, 245, 0.90); color: #1c1917; border: 1px solid rgba(200, 193, 176, 0.65);"
    " border-radius: 14px;"
    " box-shadow: 0 2px 6px rgba(28, 25, 23, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.82); }"
    "html:not(.night-mode) #outer > #header button:hover {"
    " background: #fcfaf5; border-color: #c8c1b0;"
    " box-shadow: 0 3px 10px rgba(28, 25, 23, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.88); }"
    "html:not(.night-mode) #outer > #header button:active {"
    " background: #e3dfd2; border-color: #b8b09d; box-shadow: inset 0 1px 2px rgba(28, 25, 23, 0.08); }"
)

# Bottom review buttons (wins over PHONE_CSS by specificity: html:not(.night-mode) #middle ...)
PAPER_CONTROLS_CSS = (
    "html:not(.night-mode) #middle #ansbut {"
    " background: linear-gradient(180deg, #0060c2 0%, #004eb8 100%);"
    " color: #ffffff; border: 1px solid #003d91;"
    " box-shadow: 0 2px 6px rgba(0, 78, 184, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.16); }"
    "html:not(.night-mode) #middle #ansbut:hover {"
    " background: linear-gradient(180deg, #0058b3 0%, #0044a3 100%); border-color: #003580; }"
    "html:not(.night-mode) #middle #ansbut:active {"
    " background: linear-gradient(180deg, #004eb8 0%, #003d91 100%); border-color: #003278;"
    " box-shadow: inset 0 1px 3px rgba(0, 20, 60, 0.28); filter: none; }"
    "html:not(.night-mode) #middle #ansbut > .stattxt { color: #44403c; opacity: 1; }"
    "html:not(.night-mode) #middle #ansbut > .stattxt .review-count { color: #166534; }"
    "html:not(.night-mode) #middle table td > .nobold { color: #44403c; opacity: 0.90; }"
    "html:not(.night-mode) #middle button[data-ease] {"
    " box-shadow: 0 2px 5px rgba(28, 25, 23, 0.05), inset 0 1px 0 rgba(255, 255, 255, 0.55); }"
    'html:not(.night-mode) #middle button[data-ease="1"] {'
    " background: rgba(185, 28, 28, 0.11); color: #b91c1c; border-color: rgba(185, 28, 28, 0.32); }"
    'html:not(.night-mode) #middle button[data-ease="2"] {'
    " background: rgba(146, 64, 14, 0.11); color: #92400e; border-color: rgba(146, 64, 14, 0.32); }"
    'html:not(.night-mode) #middle button[data-ease="3"] {'
    " background: rgba(21, 128, 61, 0.11); color: #166534; border-color: rgba(21, 128, 61, 0.32); }"
    'html:not(.night-mode) #middle button[data-ease="4"] {'
    " background: rgba(0, 78, 184, 0.11); color: #004eb8; border-color: rgba(0, 78, 184, 0.32); }"
    "html:not(.night-mode) #middle button[data-ease]:active { filter: brightness(0.96); }"
    'html:not(.night-mode) #middle button[data-ease="1"].kioku-ease-chosen {'
    " --kioku-ease-ring: rgba(185, 28, 28, 0.45); background: rgba(185, 28, 28, 0.18);"
    " box-shadow: inset 0 0 0 1.5px currentColor, 0 0 0 2px var(--kioku-ease-ring); }"
    'html:not(.night-mode) #middle button[data-ease="2"].kioku-ease-chosen {'
    " --kioku-ease-ring: rgba(146, 64, 14, 0.45); background: rgba(146, 64, 14, 0.18);"
    " box-shadow: inset 0 0 0 1.5px currentColor, 0 0 0 2px var(--kioku-ease-ring); }"
    'html:not(.night-mode) #middle button[data-ease="3"].kioku-ease-chosen {'
    " --kioku-ease-ring: rgba(21, 128, 61, 0.45); background: rgba(21, 128, 61, 0.18);"
    " box-shadow: inset 0 0 0 1.5px currentColor, 0 0 0 2px var(--kioku-ease-ring); }"
    'html:not(.night-mode) #middle button[data-ease="4"].kioku-ease-chosen {'
    " --kioku-ease-ring: rgba(0, 78, 184, 0.48); background: rgba(0, 78, 184, 0.18);"
    " box-shadow: inset 0 0 0 1.5px currentColor, 0 0 0 2px var(--kioku-ease-ring); }"
)

# Secondary WebViews (Previewer, Browser, Editor, Stats)
PAPER_WEBVIEW_CSS = PAPER_CANVAS_CSS

PAPER_QSS = (
    "\n/* Kioku clinical Paper theme */\n"
    "QMenuBar { background: #f1ede2; color: #1c1917; border-bottom: 1px solid #e5e0d4; }\n"
    "QMenuBar::item:selected { background: #e3dfd2; border-radius: 6px; }\n"
    "QMenu { background: rgba(252, 250, 245, 0.96); color: #1c1917; border: 1px solid #c8c1b0; border-radius: 12px; padding: 4px; }\n"
    "QMenu::item { padding: 7px 14px; border-radius: 8px; }\n"
    "QMenu::item:selected { background: rgba(0, 78, 184, 0.12); color: #003d91; }\n"
    "QGroupBox { background: #fcfaf5; border: 1px solid #ded9cb; border-radius: 12px; color: #1c1917; }\n"
    "QLineEdit, QComboBox, QSpinBox, QPlainTextEdit, QTextEdit {"
    " background: #fcfaf5; color: #1c1917; border: 1px solid #c8c1b0; border-radius: 9px; }\n"
    "QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: #004eb8; }\n"
    "QPushButton { background: #fcfaf5; color: #1c1917; border: 1px solid #c8c1b0; border-radius: 10px; }\n"
    "QPushButton:hover { background: #e3dfd2; border-color: #c8c1b0; }\n"
    "QPushButton:pressed { background: #d5d0c0; }\n"
    "QToolTip { background: rgba(252, 250, 245, 0.96); color: #1c1917; border: 1px solid #c8c1b0; border-radius: 8px; }\n"
    "QScrollBar:vertical { background: transparent; width: 6px; margin: 2px 1px; }\n"
    "QScrollBar:horizontal { background: transparent; height: 6px; margin: 1px 2px; }\n"
    "QScrollBar::handle:vertical, QScrollBar::handle:horizontal {"
    " background: rgba(68, 64, 60, 0.24); border-radius: 3px; min-height: 28px; min-width: 28px; }\n"
    "QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover { background: rgba(68, 64, 60, 0.38); }\n"
    "QScrollBar::handle:vertical:pressed, QScrollBar::handle:horizontal:pressed { background: rgba(68, 64, 60, 0.50); }\n"
    "QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; background: none; border: none; }\n"
    "QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }\n"
)

_installed = False
_qt_chrome_mode: Literal["default", "paper", "amoled"] = "default"
_saved_palette: Any = None
_saved_qss: str | None = None


def _current_surface_mode(meta: dict | None = None) -> str:
    from . import screenedges

    return screenedges.surface_mode(meta)


def _is_paper_active(meta: dict | None = None) -> bool:
    return _current_surface_mode(meta) == "paper"


def _append_surface_qss(buf: str) -> str:
    from . import amoledtheme

    mode = _current_surface_mode()
    if mode == "paper":
        return buf + PAPER_QSS
    if mode == "amoled":
        return buf + amoledtheme.AMOLED_QSS
    return buf


def _append_paper_qss(buf: str) -> str:
    """Backward-compatible wrapper for Paper QSS style_did_init hook."""
    if _is_paper_active():
        return buf + PAPER_QSS
    return buf


def install() -> None:
    global _installed
    if _installed:
        return
    from aqt import gui_hooks

    if hasattr(gui_hooks, "style_did_init"):
        gui_hooks.style_did_init.append(_append_surface_qss)
    _installed = True


def build_paper_palette(base: Any) -> Any:
    """Return a warm clinical Paper QPalette based on *base*."""
    from aqt.qt import QColor, QPalette

    pal = QPalette(base)
    window = QColor(PAPER_BG)
    panel = QColor(PAPER_PANEL)
    button = QColor(PAPER_PANEL_ELEVATED)
    text = QColor(PAPER_TEXT)
    muted = QColor(PAPER_TEXT_MUTED)
    mid = QColor(PAPER_BORDER_SUBTLE)
    dark = QColor(PAPER_BORDER_STRONG)
    accent = QColor(PAPER_ACCENT)
    on_accent = QColor("#ffffff")

    pal.setColor(QPalette.ColorRole.Window, window)
    pal.setColor(QPalette.ColorRole.AlternateBase, window)
    pal.setColor(QPalette.ColorRole.Base, panel)
    pal.setColor(QPalette.ColorRole.ToolTipBase, panel)
    pal.setColor(QPalette.ColorRole.Button, button)
    pal.setColor(QPalette.ColorRole.WindowText, text)
    pal.setColor(QPalette.ColorRole.Text, text)
    pal.setColor(QPalette.ColorRole.ButtonText, text)
    pal.setColor(QPalette.ColorRole.ToolTipText, text)
    if hasattr(QPalette.ColorRole, "PlaceholderText"):
        pal.setColor(QPalette.ColorRole.PlaceholderText, muted)
    pal.setColor(QPalette.ColorRole.Mid, mid)
    pal.setColor(QPalette.ColorRole.Dark, dark)
    pal.setColor(QPalette.ColorRole.Link, accent)
    pal.setColor(QPalette.ColorRole.Highlight, accent)
    pal.setColor(QPalette.ColorRole.HighlightedText, on_accent)

    disabled = QPalette.ColorGroup.Disabled
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        pal.setColor(disabled, role, muted)
    return pal


def _apply_anki_theme_style(app: Any, restore_palette: bool) -> bool:
    """Ask Anki's ThemeManager to re-apply its palette/stylesheet if initialized."""
    try:
        from aqt.theme import theme_manager
    except Exception:
        return False
    if getattr(theme_manager, "_current_widget_style", None) is None:
        return False
    try:
        if restore_palette and hasattr(theme_manager, "_apply_palette"):
            theme_manager._apply_palette(app)
        if hasattr(theme_manager, "_apply_style"):
            theme_manager._apply_style(app)
        return True
    except Exception:
        logger.exception("re-applying Anki theme style")
        return False


def sync_qt_surface(
    mw: Any,
    mode: Literal["light", "paper", "night", "amoled"],
    *,
    force: bool = False,
) -> bool:
    """Unified, idempotent Qt QPalette/QSS controller for Paper and AMOLED."""
    global _qt_chrome_mode, _saved_palette, _saved_qss
    target: Literal["default", "paper", "amoled"] = (
        mode if mode in ("paper", "amoled") else "default"
    )
    if not force and target == _qt_chrome_mode:
        return False

    from aqt.qt import QApplication, QPalette

    from . import amoledtheme

    app = QApplication.instance()
    if app is None:
        _qt_chrome_mode = target
        return False

    if target in ("paper", "amoled"):
        if _qt_chrome_mode == "default":
            _saved_palette = QPalette(app.palette())
            _saved_qss = app.styleSheet()
        _qt_chrome_mode = target
        base_pal = _saved_palette if _saved_palette is not None else app.palette()
        if target == "paper":
            pal = build_paper_palette(base_pal)
            extra_qss = PAPER_QSS
        else:
            pal = amoledtheme.build_amoled_palette(base_pal)
            extra_qss = amoledtheme.AMOLED_QSS
        app.setPalette(pal)
        if not _apply_anki_theme_style(app, restore_palette=False):
            base_qss = _saved_qss if _saved_qss is not None else app.styleSheet()
            app.setStyleSheet(base_qss + extra_qss)
        return True

    was_custom = _qt_chrome_mode != "default"
    _qt_chrome_mode = "default"
    if not was_custom and not force:
        return False
    if not _apply_anki_theme_style(app, restore_palette=True):
        if _saved_palette is not None:
            app.setPalette(_saved_palette)
        if _saved_qss is not None:
            app.setStyleSheet(_saved_qss)
    _saved_palette = None
    _saved_qss = None
    return True


def sync_qt_theme(mw: Any, active: bool, *, force: bool = False) -> bool:
    """Backward-compatible wrapper for syncing Paper Light Qt chrome."""
    return sync_qt_surface(mw, "paper" if active else "light", force=force)


def on_theme_did_change() -> None:
    """Reset Qt chrome state when Anki switches between Light and Night themes."""
    global _qt_chrome_mode, _saved_palette, _saved_qss
    _qt_chrome_mode = "default"
    _saved_palette = None
    _saved_qss = None
