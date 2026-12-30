"""AMOLED Adapted Dark theme for Night Mode (true-black OLED hierarchy).

Replaces Anki's flat gray Night Mode surfaces (#2c2c2c / #363636) with a
calibrated OLED elevation ramp on top of pure black (#000000):

- Pure black canvas & system chrome (#000000) for zero glow around bezels/status bar
- Subtle elevated cards (#0d0f13 / #0e1014) separated by crisp dark hairlines (#1f232c)
- High-comfort off-white ink (#eef1f5) avoiding pure-white OLED halation
- WCAG AA compliant zero-counts (#7b8494) and deck counters (#7ab8ff / #f87171 / #4ade80)

All WebView CSS rules are strictly scoped with ``html.night-mode``. The main
canvas block never touches ``body``, ``#qa``, ``body.card``, ``dialog`` or
``[data-ambr-zoom]`` so custom medical templates (AnkiMBR v4) stay intact.
"""

from __future__ import annotations

from typing import Any

AMOLED_BG = "#000000"
AMOLED_CARD = "#0d0f13"
AMOLED_ELEVATED = "#0e1014"
AMOLED_OVERLAY = "#101216"
AMOLED_BUTTON = "#12151b"
AMOLED_INSET = "#161920"
AMOLED_ROW_CURRENT = "#181c24"
AMOLED_ROW_ACTIVE = "#202530"

AMOLED_BORDER_SUBTLE = "#1f232c"
AMOLED_BORDER = "#2b303c"
AMOLED_BORDER_STRONG = "#3a4050"

AMOLED_TEXT = "#eef1f5"
AMOLED_TEXT_SUBTLE = "#a3abb8"
AMOLED_TEXT_DISABLED = "#7d8696"
AMOLED_TEXT_FAINT = "#7b8494"

AMOLED_LINK = "#7cb8ff"
AMOLED_ACCENT = "#1d4ed8"
AMOLED_ACCENT_FOCUS = "#60a5fa"

AMOLED_STATE_NEW = "#7ab8ff"
AMOLED_STATE_LEARN = "#f87171"
AMOLED_STATE_REVIEW = "#4ade80"
AMOLED_STATE_BURIED = "#fbbf24"

# Main webview (mw.web) & shared CSS vars. Never contains "body", "#qa",
# "dialog", or "filter:" so card templates and test_screenedges invariants hold.
AMOLED_CANVAS_CSS = (
    "html.night-mode {"
    " color-scheme: dark;"
    " --canvas: #000000;"
    " --canvas-elevated: #0e1014;"
    " --canvas-inset: #161920;"
    " --canvas-overlay: #101216;"
    " --canvas-code: #12151b;"
    " --canvas-glass: rgba(14, 16, 22, 0.88);"
    " --border-radius-medium: 16px;"
    " --kioku-deck-shadow: 0 10px 28px -8px rgba(0, 0, 0, 0.72), inset 0 1px 0 0 rgba(255, 255, 255, 0.09);"
    " --fg: #eef1f5;"
    " --fg-subtle: #a3abb8;"
    " --fg-disabled: #7d8696;"
    " --fg-faint: #7b8494;"
    " --fg-link: #7cb8ff;"
    " --border: #2b303c;"
    " --border-subtle: #1f232c;"
    " --border-strong: #3a4050;"
    " --border-focus: #60a5fa;"
    " --button-bg: #12151b;"
    " --button-gradient-start: #181c24;"
    " --button-gradient-end: #12151b;"
    " --button-hover-border: #3a4050;"
    " --button-disabled: rgba(22, 25, 32, 0.72);"
    " --button-primary-bg: #1d4ed8;"
    " --button-primary-gradient-start: #2563eb;"
    " --button-primary-gradient-end: #1d4ed8;"
    " --button-primary-disabled: rgba(29, 78, 216, 0.45);"
    " --highlight-bg: rgba(96, 165, 250, 0.22);"
    " --highlight-fg: #eef1f5;"
    " --selected-bg: rgba(96, 165, 250, 0.22);"
    " --selected-fg: #eef1f5;"
    " --shadow: rgba(0, 0, 0, 0.65);"
    " --shadow-inset: rgba(0, 0, 0, 0.55);"
    " --shadow-subtle: rgba(0, 0, 0, 0.40);"
    " --shadow-focus: rgba(96, 165, 250, 0.35);"
    " --scrollbar-bg: rgba(238, 241, 245, 0.20);"
    " --scrollbar-bg-hover: rgba(238, 241, 245, 0.34);"
    " --scrollbar-bg-active: rgba(238, 241, 245, 0.48);"
    " --kioku-sb-thumb: rgba(238, 241, 245, 0.20);"
    " --accent-card: #1d4ed8;"
    " --accent-note: #4ade80;"
    " --accent-danger: #f87171;"
    " --state-new: #7ab8ff;"
    " --state-learn: #f87171;"
    " --state-review: #4ade80;"
    " --state-buried: #fbbf24;"
    " --state-suspended: #fde047;"
    " --state-marked: #c084fc;"
    " background-color: #000000;"
    "}"
    "html.night-mode a.deck { color: #eef1f5; }"
    "html.night-mode tr.deck td { border-bottom: 1px solid rgba(255, 255, 255, 0.04); }"
    "html.night-mode tr.current td,"
    " html.night-mode tr.deck:hover td {"
    " background: rgba(24, 28, 36, 0.90);"
    " box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08), inset 0 -1px 0 rgba(0, 0, 0, 0.35); }"
    "html.night-mode tr.deck:active td { background: rgba(32, 37, 48, 0.94); }"
    "html.night-mode .zero-count { color: #7b8494; }"
    "html.night-mode .gears { opacity: 0.72; }"
    "html.night-mode .callout {"
    " background: rgba(16, 18, 24, 0.86); border: 1px solid rgba(255, 255, 255, 0.09);"
    " border-radius: 12px; box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.07);"
    " backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); }"
)

# Top toolbar & bottom bar chrome (never injected into mw.web)
AMOLED_BARS_CSS = (
    AMOLED_CANVAS_CSS
    + "html.night-mode body { background-color: #000000 !important; }"
    "html.night-mode body.fancy { margin-bottom: 0; }"
    "html.night-mode .header { background-color: #000000; border-bottom: 1px solid rgba(255, 255, 255, 0.08); }"
    "html.night-mode body.fancy .toolbar,"
    " html.night-mode body.fancy:not(.flat) .toolbar {"
    " flex: 1 1 auto; background: #000000; border: none; border-radius: 0;"
    " box-shadow: none; backdrop-filter: none; box-sizing: border-box; }"
    "html.night-mode body.fancy .hitem,"
    " html.night-mode body.fancy:not(.flat) .hitem {"
    " background: transparent; color: #eef1f5; border: 1px solid transparent;"
    " border-radius: 8px; box-shadow: none; }"
    "html.night-mode body.fancy .hitem:hover { background: #12151b; border-color: #1f232c; }"
    "html.night-mode body.fancy .hitem:active { background: #181c24; border-color: #2b303c; box-shadow: none; }"
    "html.night-mode body.fancy .hitem.normal-sync { color: #7ab8ff !important; font-weight: 700; }"
    "html.night-mode body.fancy .hitem.full-sync { color: #f87171 !important; font-weight: 700; }"
    "html.night-mode #outer {"
    " border-top: 1px solid rgba(255, 255, 255, 0.09); background-color: #000000;"
    " box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05); }"
    "html.night-mode #outer > #header button {"
    " background: rgba(20, 23, 30, 0.90); color: #eef1f5; border: 1px solid rgba(255, 255, 255, 0.11);"
    " border-radius: 14px;"
    " box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.09), 0 2px 8px rgba(0, 0, 0, 0.50); }"
    "html.night-mode #outer > #header button:hover {"
    " background: rgba(26, 30, 40, 0.94); border-color: rgba(255, 255, 255, 0.16); }"
    "html.night-mode #outer > #header button:active {"
    " background: #1c212b; border-color: rgba(255, 255, 255, 0.18); box-shadow: none; }"
)

# Bottom review controls refinements on pure black OLED
AMOLED_CONTROLS_CSS = (
    "html.night-mode #middle #ansbut,"
    " html.night-mode #middle button[data-ease] { box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.10); }"
    "html.night-mode #middle button[data-ease].kioku-ease-chosen {"
    " box-shadow: inset 0 0 0 1.5px currentColor, 0 0 0 2px var(--kioku-ease-ring, currentColor); }"
    "html.night-mode #middle #ansbut > .stattxt { color: #a3abb8; opacity: 1; }"
    "html.night-mode #middle table td > .nobold { color: #a3abb8; opacity: 0.92; }"
)

# Secondary WebViews (Previewer, Browser, Editor, Stats)
AMOLED_WEBVIEW_CSS = AMOLED_CANVAS_CSS

AMOLED_QSS = (
    "\n/* Kioku AMOLED OLED dark theme */\n"
    "QMenuBar { background: #000000; color: #eef1f5; border-bottom: 1px solid #1e222b; }\n"
    "QMenuBar::item:selected { background: #161920; border-radius: 6px; }\n"
    "QMenu { background: rgba(16, 18, 22, 0.96); color: #eef1f5; border: 1px solid #2b303c; border-radius: 12px; padding: 4px; }\n"
    "QMenu::item { padding: 7px 14px; border-radius: 8px; }\n"
    "QMenu::item:selected { background: rgba(96, 165, 250, 0.22); color: #eef1f5; }\n"
    "QGroupBox { background: #0e1014; border: 1px solid #1f232c; border-radius: 12px; color: #eef1f5; }\n"
    "QLineEdit, QComboBox, QSpinBox, QPlainTextEdit, QTextEdit {"
    " background: #0e1014; color: #eef1f5; border: 1px solid #2b303c; border-radius: 9px; }\n"
    "QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: #60a5fa; }\n"
    "QPushButton { background: #12151b; color: #eef1f5; border: 1px solid #2b303c; border-radius: 10px; }\n"
    "QPushButton:hover { background: #181c24; border-color: #3a4050; }\n"
    "QPushButton:pressed { background: #1c212b; }\n"
    "QToolTip { background: rgba(16, 18, 22, 0.96); color: #eef1f5; border: 1px solid #2b303c; border-radius: 8px; }\n"
    "QScrollBar:vertical { background: transparent; width: 6px; margin: 2px 1px; }\n"
    "QScrollBar:horizontal { background: transparent; height: 6px; margin: 1px 2px; }\n"
    "QScrollBar::handle:vertical, QScrollBar::handle:horizontal {"
    " background: rgba(238, 241, 245, 0.20); border-radius: 3px; min-height: 28px; min-width: 28px; }\n"
    "QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover { background: rgba(238, 241, 245, 0.34); }\n"
    "QScrollBar::handle:vertical:pressed, QScrollBar::handle:horizontal:pressed { background: rgba(238, 241, 245, 0.48); }\n"
    "QScrollBar::add-line, QScrollBar::sub-line { width: 0px; height: 0px; background: none; border: none; }\n"
    "QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }\n"
)


def build_amoled_palette(base: Any) -> Any:
    """Return a true-black OLED QPalette based on *base*."""
    from aqt.qt import QColor, QPalette

    pal = QPalette(base)
    window = QColor(AMOLED_BG)
    panel = QColor(AMOLED_ELEVATED)
    overlay = QColor(AMOLED_OVERLAY)
    button = QColor(AMOLED_BUTTON)
    text = QColor(AMOLED_TEXT)
    muted = QColor(AMOLED_TEXT_DISABLED)
    mid = QColor(AMOLED_BORDER_SUBTLE)
    dark = QColor(AMOLED_BORDER)
    link = QColor(AMOLED_LINK)
    accent = QColor(AMOLED_ACCENT)
    on_accent = QColor("#ffffff")

    pal.setColor(QPalette.ColorRole.Window, window)
    pal.setColor(QPalette.ColorRole.AlternateBase, window)
    pal.setColor(QPalette.ColorRole.Base, panel)
    pal.setColor(QPalette.ColorRole.ToolTipBase, overlay)
    pal.setColor(QPalette.ColorRole.Button, button)
    pal.setColor(QPalette.ColorRole.WindowText, text)
    pal.setColor(QPalette.ColorRole.Text, text)
    pal.setColor(QPalette.ColorRole.ButtonText, text)
    pal.setColor(QPalette.ColorRole.ToolTipText, text)
    if hasattr(QPalette.ColorRole, "PlaceholderText"):
        pal.setColor(QPalette.ColorRole.PlaceholderText, muted)
    pal.setColor(QPalette.ColorRole.Mid, mid)
    pal.setColor(QPalette.ColorRole.Dark, dark)
    pal.setColor(QPalette.ColorRole.Link, link)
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
