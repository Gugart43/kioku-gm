"""Anki's web views reach the edges of the screen.

The main window kept out of the phone's whole safe area: the home indicator
(iPhone) or gesture bar (Android) at the bottom and, in landscape, the
notch's side and the one opposite. That left strips of plain window colour
beside and under the pages; a background image (the Custom background
add-on) stopped short of the edges. Now the top bar, the main view and the
bottom bar fill those strips and pad their pages by the same amount, so
text and buttons stay clear of the notch and the home indicator. The menu
bar keeps its margins. While the bottom bar is hidden (Preferences › Hide
bottom bar during review) the window keeps out of the bottom safe area as
before.

Android: while the on-screen keyboard is open the window keeps out of the
part it covers (windows.keyboard_overlap), as Kioku's other windows do. The
window keeps its size (windows._fill_main), so Android 11 to 14 left the
bottom bar (Show Answer) under the keyboard when the reviewer's typing box
had it open.
"""

from __future__ import annotations

from typing import Any, Literal

import aqt
from aqt import gui_hooks
from aqt.qt import QColor, QEvent, QGuiApplication, QObject, QSize, Qt, QTimer, QWidget, sip
from PyQt6.QtWebEngineCore import QWebEngineScript

from . import advanced, amoledtheme, papertheme, windows

STYLE_ID = "kioku-edges"
SIDES = ("left", "right", "bottom")
EVENTS = (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.Hide)

_instance: ScreenEdges | None = None


AMOLED_CANVAS_CSS = amoledtheme.AMOLED_CANVAS_CSS


def _sync_system_bars(light: bool) -> None:
    """Sync Android status/navigation bar icon contrast with Anki's active theme."""
    try:
        import kioku_platform
    except Exception:
        return
    setter = getattr(kioku_platform, "set_system_bars_light", None)
    if setter is None:
        return
    try:
        setter(bool(light))
    except Exception:
        pass


def _is_night_mode() -> bool:
    try:
        from aqt.theme import theme_manager

        return bool(theme_manager.night_mode)
    except Exception:
        return False


def surface_mode(meta: dict | None = None) -> Literal["light", "paper", "night", "amoled"]:
    """Single source of truth for the active visual surface theme."""
    if meta is None:
        mw = getattr(aqt, "mw", None)
        pm = getattr(mw, "pm", None)
        meta = getattr(pm, "meta", None)
    prefs = advanced.display_settings(meta)
    if _is_night_mode():
        return "amoled" if prefs[advanced.DISPLAY_AMOLED_KEY] else "night"
    return "paper" if prefs[advanced.DISPLAY_PAPER_KEY] else "light"


def _apply_surface_to_webview(web_content: Any, context: Any) -> None:
    mw = getattr(aqt, "mw", None)
    pm = getattr(mw, "pm", None)
    prefs = advanced.display_settings(getattr(pm, "meta", None))
    web = getattr(context, "web", None) or getattr(context, "_web", None)
    # The three main window views are managed dynamically by ScreenEdges;
    # avoid duplicating static <style> tags on them so live toggles clean up.
    if mw is not None and web is not None and web in (
        getattr(mw, "toolbarWeb", None),
        getattr(mw, "web", None),
        getattr(mw, "bottomWeb", None),
    ):
        return
    night = _is_night_mode()
    page = web.page() if web is not None and hasattr(web, "page") else None
    if prefs[advanced.DISPLAY_AMOLED_KEY]:
        web_content.head += f'<style id="kioku-amoled">{amoledtheme.AMOLED_WEBVIEW_CSS}</style>'
        if night and page is not None and hasattr(page, "setBackgroundColor"):
            page.setBackgroundColor(QColor("#000000"))
    if prefs[advanced.DISPLAY_PAPER_KEY] and not night:
        web_content.head += f'<style id="kioku-paper">{papertheme.PAPER_WEBVIEW_CSS}</style>'
        if page is not None and hasattr(page, "setBackgroundColor"):
            page.setBackgroundColor(QColor(papertheme.PAPER_BG))


_apply_amoled_to_webview = _apply_surface_to_webview


def _on_theme_did_change(*_args: Any) -> None:
    papertheme.on_theme_did_change()
    if _instance is not None and not sip.isdeleted(_instance):
        _instance._system_bars_light = None
    refresh()


def apply() -> None:
    def _init() -> None:
        global _instance
        _instance = ScreenEdges(aqt.mw)

    papertheme.install()
    gui_hooks.main_window_did_init.append(_init)
    gui_hooks.webview_will_set_content.append(_apply_surface_to_webview)
    if hasattr(gui_hooks, "theme_did_change"):
        gui_hooks.theme_did_change.append(_on_theme_did_change)


def refresh() -> None:
    """Coalesced update hook for modules that toggle top/bottom bars."""
    if _instance is not None and not sip.isdeleted(_instance):
        _instance._schedule()


def padding_css(
    insets: dict[str, int], sides: tuple[str, ...] = SIDES, extra: str = ""
) -> str:
    """Padding on <html>, which Anki's pages leave alone (the reviewer's
    bottom bar sets body padding to 0). The properties let a rotation change
    it without reloading the page."""
    rules = " ".join(
        f"padding-{side}: var(--kioku-safe-{side}, {insets.get(side, 0)}px);" for side in sides
    )
    return f'<style id="{STYLE_ID}">html {{ {rules} }}{extra}</style>'


def _update_js(
    insets: dict[str, int],
    sides: tuple[str, ...] = SIDES,
    extra: str = "",
    edge: int = 32,
    paper: bool = False,
) -> str:
    """Set the properties on the page shown now, and add the style to pages
    that weren't made with stdHtml (Anki's congrats page)."""
    props = "".join(
        f"s.setProperty('--kioku-safe-{side}', '{insets.get(side, 0)}px');" for side in sides
    )
    css = padding_css(insets, sides, extra).replace(f'<style id="{STYLE_ID}">', "").replace("</style>", "")
    paper_js = "true" if paper else "false"
    return (
        "(function(){var r=document.documentElement;var s=r.style;" + props +
        f"r.classList.toggle('kioku-paper',{paper_js});"
        f"window.__kiokuEdgeMargin={edge};"
        f"var e=document.getElementById('{STYLE_ID}');"
        f"if(!e){{e=document.createElement('style');e.id='{STYLE_ID}';"
        "(document.head||r).appendChild(e);}"
        f"e.textContent={css!r};}})();"
    )


class _View:
    """One of the three web views and the sides it reaches into."""

    def __init__(self, web: Any, sides: tuple[str, ...]) -> None:
        self.web = web
        self.sides = sides
        self.insets: dict[str, int] = {}
        self.script: Any = None
        self.extra = ""
        self.edge = 32
        self.paper = False
        self._saved_bg: QColor | None = None
        self._override_bg: QColor | None = None
        std_html = web.stdHtml

        def with_padding(body: str, *args: Any, **kwargs: Any) -> None:
            # stdHtml(body, css, js, head, context, ...)
            css_tag = padding_css(self.insets, self.sides, self.extra)
            if len(args) >= 3:
                args = args[:2] + (args[2] + css_tag,) + args[3:]
            else:
                kwargs["head"] = kwargs.get("head", "") + css_tag
            std_html(body, *args, **kwargs)

        web.stdHtml = with_padding

    def set(
        self,
        safe: dict[str, int],
        extra: str = "",
        edge: int = 32,
        paper: bool = False,
    ) -> bool:
        insets = {side: safe[side] for side in self.sides if safe[side]}
        if (insets, extra, edge, paper) == (self.insets, self.extra, self.edge, self.paper):
            return False
        self.insets = insets
        self.extra, self.edge, self.paper = extra, edge, paper
        js = _update_js(insets, self.sides, extra, edge, paper)
        scripts = self.web.page().scripts()
        if self.script is not None:
            scripts.remove(self.script)
        self.script = QWebEngineScript()
        self.script.setName(STYLE_ID)
        self.script.setSourceCode(js)
        self.script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        self.script.setRunsOnSubFrames(False)
        scripts.insert(self.script)
        self.web.eval(js)
        return True

    def set_native_background(self, target: QColor | None) -> None:
        page = self.web.page() if hasattr(self.web, "page") else None
        if page is None or not hasattr(page, "setBackgroundColor"):
            return
        cur = QColor(page.backgroundColor()) if hasattr(page, "backgroundColor") else None
        if target is not None:
            if cur is not None and (self._override_bg is None or cur != self._override_bg):
                self._saved_bg = cur
            if cur is None or cur != target or self._override_bg != target:
                page.setBackgroundColor(QColor(target))
            self._override_bg = QColor(target)
        elif self._override_bg is not None:
            # Only restore _saved_bg if Anki didn't already change the canvas
            # synchronously during theme_did_change.
            if self._saved_bg is not None and (cur is None or cur == self._override_bg):
                page.setBackgroundColor(QColor(self._saved_bg))
            self._override_bg = None
            self._saved_bg = None

    def set_native_amoled(self, on: bool) -> None:
        self.set_native_background(QColor("#000000") if on else None)


class _Spacer(QWidget):
    """The menu bar sizes corner widgets by their size hint."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.hint = QSize(0, 0)
        self.setFixedSize(self.hint)

    def sizeHint(self) -> QSize:
        return self.hint


class ScreenEdges(QObject):
    def __init__(self, mw: Any) -> None:
        super().__init__(mw)
        self.mw = mw
        self.top = _View(mw.toolbarWeb, ("left", "right"))
        self.main = _View(mw.web, ("left", "right"))
        self.bottom = _View(mw.bottomWeb, SIDES)
        # the menu bar lays its menus out ignoring contents margins; empty
        # corner widgets keep them clear of the notch
        self.corners: dict[Qt.Corner, _Spacer] = {}
        bar = mw.menuBar()
        for corner in (Qt.Corner.TopLeftCorner, Qt.Corner.TopRightCorner):
            if bar.cornerWidget(corner) is None:
                spacer = _Spacer(bar)
                bar.setCornerWidget(spacer, corner)
                spacer.show()
                self.corners[corner] = spacer
        self.watching = False
        self._pending = False
        self._system_bars_light: bool | None = None
        mw.installEventFilter(self)
        mw.bottomWeb.installEventFilter(self)
        im = QGuiApplication.inputMethod()
        if im is not None:
            for changed in (im.keyboardRectangleChanged, im.visibleChanged):
                changed.connect(self._schedule)
        self.update()

    def _schedule(self, *_args: Any) -> None:
        if not self._pending:
            self._pending = True
            QTimer.singleShot(0, self.update)

    def eventFilter(self, obj: Any, event: Any) -> bool:
        if event.type() in EVENTS:
            self._schedule()
        return False

    def update(self) -> None:
        self._pending = False
        mw = self.mw
        if sip.isdeleted(mw) or sip.isdeleted(mw.bottomWeb):
            return
        from aqt.qt import QMargins

        handle = mw.windowHandle()
        has_safe = handle is not None and hasattr(handle, "safeAreaMargins")
        if has_safe and not self.watching:
            self.watching = True
            mw.setAttribute(Qt.WidgetAttribute.WA_ContentsMarginsRespectsSafeArea, False)
            if hasattr(handle, "safeAreaMarginsChanged"):
                handle.safeAreaMarginsChanged.connect(self._schedule)
        safe = handle.safeAreaMargins() if has_safe else QMargins(0, 0, 0, 0)
        bar = mw.bottomWeb
        # Anki "hides" the bar by shrinking it to 1 px (`hidden`)
        covered = not bar.isHidden() and not getattr(bar, "hidden", False)
        shown = covered
        keyboard = windows.keyboard_overlap(mw)
        if keyboard:
            # the bar sits on the keyboard, which covers the gesture bar
            covered = False
        bottom = max(keyboard, 0 if covered else safe.bottom())
        mw.setContentsMargins(0, safe.top(), 0, bottom)
        self._pad_menu_bar(safe.left(), safe.right())
        sides = {"left": safe.left(), "right": safe.right(), "bottom": safe.bottom()}
        pm = getattr(mw, "pm", None)
        meta = getattr(pm, "meta", None)
        prefs = advanced.display_settings(meta)
        edge = prefs[advanced.DISPLAY_EDGE_MARGIN_KEY]
        # Keep the card template's own background and foreground intact.
        canvas = bars = bottom_extra = ""
        amoled = prefs[advanced.DISPLAY_AMOLED_KEY]
        paper = prefs[advanced.DISPLAY_PAPER_KEY]
        if amoled:
            canvas += amoledtheme.AMOLED_CANVAS_CSS
            bars += amoledtheme.AMOLED_BARS_CSS
            bottom_extra += amoledtheme.AMOLED_CONTROLS_CSS
        if paper:
            canvas += papertheme.PAPER_CANVAS_CSS
            bars += papertheme.PAPER_BARS_CSS
            bottom_extra += papertheme.PAPER_CONTROLS_CSS
        mode = surface_mode(meta)
        if mode == "amoled":
            native_bg: QColor | None = QColor("#000000")
        elif mode == "paper":
            native_bg = QColor(papertheme.PAPER_BG)
        else:
            native_bg = None
        self.top.set_native_background(native_bg)
        self.main.set_native_background(native_bg)
        self.bottom.set_native_background(native_bg)
        paper_active = mode == "paper"
        papertheme.sync_qt_surface(mw, mode)
        light_bars = mode in ("light", "paper")
        if light_bars != self._system_bars_light:
            self._system_bars_light = light_bars
            _sync_system_bars(light_bars)
        self.top.set(sides, bars, edge, paper=paper_active)
        self.main.set(sides, canvas, edge, paper=paper_active)
        height = advanced.ANSWER_HEIGHTS[prefs[advanced.DISPLAY_ANSWER_PRESET_KEY]]
        controls = (
            "html #middle #ansbut, html #middle button[data-ease] "
            f"{{ min-height: {height}px; box-sizing: border-box; }}"
        )
        # The IME already moves the bar up. Never add reach padding twice.
        offset = prefs[advanced.DISPLAY_BOTTOM_OFFSET_KEY] if covered else 0
        bottom_sides = {**sides, "bottom": safe.bottom() + offset if covered else 0}
        if self.bottom.set(bottom_sides, bars + bottom_extra + controls, edge, paper=paper_active) and shown:
            bar.adjustHeightToFit()

    def _pad_menu_bar(self, left: int, right: int) -> None:
        widths = {Qt.Corner.TopLeftCorner: left, Qt.Corner.TopRightCorner: right}
        changed = False
        for corner, spacer in self.corners.items():
            if spacer.hint.width() != widths[corner]:
                spacer.hint = QSize(widths[corner], 0)
                spacer.setFixedSize(spacer.hint)
                changed = True
        if changed:
            bar = self.mw.menuBar()
            # re-place the corner widgets and menus
            bar.resize(bar.width() + 1, bar.height())
            bar.resize(bar.width() - 1, bar.height())
