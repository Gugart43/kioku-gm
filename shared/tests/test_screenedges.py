"""kioku.screenedges: Anki's web views reach the screen's edges, their pages
padded by the safe area; while Anki hides the bottom bar (shrinks it to
1 px), the window keeps out of the bottom safe area."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QMargins
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget

from kioku.screenedges import STYLE_ID, ScreenEdges
from kioku.webengine import QWebEngineScriptCollection

app = QApplication.instance() or QApplication([])

PORTRAIT = QMargins(0, 59, 0, 34)
LANDSCAPE = QMargins(59, 0, 59, 20)


class Handle:
    def __init__(self) -> None:
        self.margins = PORTRAIT

    def safeAreaMargins(self) -> QMargins:
        return self.margins


class Page:
    def __init__(self) -> None:
        self._scripts = QWebEngineScriptCollection()

    def scripts(self) -> QWebEngineScriptCollection:
        return self._scripts


class Web(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.hidden = False
        self.heads: list[str] = []
        self.scripts: list[str] = []
        self.adjusted = 0
        self._page = Page()

    def page(self) -> Page:
        return self._page

    def stdHtml(self, body: str, css=None, js=None, head: str = "", context=None) -> None:  # type: ignore[no-untyped-def]
        self.heads.append(head)

    def eval(self, js: str) -> None:
        self.scripts.append(js)

    def adjustHeightToFit(self) -> None:
        self.adjusted += 1


class Main(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.handle = Handle()
        self.toolbarWeb = Web(self)
        self.web = Web(self)
        self.bottomWeb = Web(self)

    def windowHandle(self):  # type: ignore[no-untyped-def]
        return self.handle


def margins(w: QWidget) -> tuple[int, int, int, int]:
    m = w.contentsMargins()
    return (m.left(), m.top(), m.right(), m.bottom())


def test_views_take_the_safe_area() -> None:
    mw = Main()
    edges = ScreenEdges(mw)
    assert margins(mw) == (0, 59, 0, 0)
    assert edges.bottom.insets == {"bottom": 34} and edges.main.insets == {}
    assert mw.bottomWeb.adjusted == 1 and "'34px'" in mw.bottomWeb.scripts[-1]
    # Anki's pages, head passed by keyword or position, get the padding
    mw.bottomWeb.stdHtml("<p>", css=["a.css"], context=None)
    mw.bottomWeb.stdHtml("<p>", ["a.css"], [], "<style>x</style>")
    assert all("padding-bottom: var(--kioku-safe-bottom, 34px)" in h for h in mw.bottomWeb.heads)
    assert mw.bottomWeb.heads[1].startswith("<style>x</style>")
    # pages not made with stdHtml get it from a page script
    assert [s.name() for s in mw.bottomWeb.page().scripts().toList()] == [STYLE_ID]


def test_rotation_moves_the_padding_to_the_sides() -> None:
    mw = Main()
    edges = ScreenEdges(mw)
    mw.handle.margins = LANDSCAPE
    edges.update()
    assert margins(mw) == (0, 0, 0, 0)
    first = mw.menuBar().addMenu("File")
    mw.show()
    assert [w.width() for w in edges.corners.values()] == [59, 59]
    assert mw.menuBar().actionGeometry(first.menuAction()).left() >= 59
    assert edges.top.insets == edges.main.insets == {"left": 59, "right": 59}
    assert edges.bottom.insets == {"left": 59, "right": 59, "bottom": 20}
    mw.web.stdHtml("<p>")
    assert "padding-left: var(--kioku-safe-left, 59px)" in mw.web.heads[-1]
    assert len(mw.web.page().scripts().toList()) == 1  # replaced, not added
    mw.handle.margins = PORTRAIT
    edges.update()
    assert edges.main.insets == {} and "'0px'" in mw.web.scripts[-1]


def test_hidden_bar_leaves_the_bottom_safe_area_alone() -> None:
    mw = Main()
    edges = ScreenEdges(mw)
    mw.bottomWeb.hidden = True  # Anki's BottomWebView.hide()
    edges.update()
    assert margins(mw) == (0, 59, 0, 34) and edges.bottom.insets == {}
    mw.bottomWeb.hidden = False
    edges.update()
    assert margins(mw) == (0, 59, 0, 0) and edges.bottom.insets == {"bottom": 34}


def test_keyboard_keeps_the_bottom_bar_above_it(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Android: the main window keeps its size while the keyboard is open
    (windows._fill_main), so Android 11 to 14 left the reviewer's bottom bar
    (Show Answer) under the keyboard. The window keeps out of the part the
    keyboard covers; the bar drops its gesture bar padding meanwhile."""
    from kioku import screenedges

    overlap = {"px": 0}
    monkeypatch.setattr(screenedges.windows, "keyboard_overlap", lambda w: overlap["px"])
    mw = Main()
    edges = ScreenEdges(mw)
    adjusted = mw.bottomWeb.adjusted
    overlap["px"] = 300
    edges.update()
    assert margins(mw) == (0, 59, 0, 300) and edges.bottom.insets == {}
    assert mw.bottomWeb.adjusted == adjusted + 1  # bar shrinks to its buttons
    overlap["px"] = 0
    edges.update()
    assert margins(mw) == (0, 59, 0, 0) and edges.bottom.insets == {"bottom": 34}
    # Transient IME animation frame smaller than gesture bar must not collapse below safe.bottom()
    overlap["px"] = 12
    edges.update()
    assert margins(mw) == (0, 59, 0, 34) and edges.bottom.insets == {}


def test_live_display_preferences_and_keyboard(monkeypatch) -> None:
    from types import SimpleNamespace

    from kioku import advanced, screenedges

    mw = Main()
    mw.pm = SimpleNamespace(meta={})
    edges = ScreenEdges(mw)
    mw.pm.meta.update({
        advanced.DISPLAY_EDGE_MARGIN_KEY: 0,
        advanced.DISPLAY_BOTTOM_OFFSET_KEY: 20,
        advanced.DISPLAY_AMOLED_KEY: True,
        advanced.DISPLAY_ANSWER_PRESET_KEY: "tall",
    })
    edges.update()
    assert edges.bottom.insets == {"bottom": 54}
    assert "min-height: 56px" in mw.bottomWeb.scripts[-1]
    assert "night-mode body" not in mw.web.scripts[-1]
    for web in (mw.toolbarWeb, mw.web, mw.bottomWeb):
        assert "window.__kiokuEdgeMargin=0;" in web.scripts[-1]
        assert "html.night-mode" in web.scripts[-1]
        assert len(web.page().scripts().toList()) == 1
    count = mw.bottomWeb.adjusted
    edges.update()
    assert mw.bottomWeb.adjusted == count
    mw.bottomWeb.stdHtml("test")
    assert "min-height: 56px" in mw.bottomWeb.heads[-1]
    monkeypatch.setattr(screenedges.windows, "keyboard_overlap", lambda w: 240)
    edges.update()
    assert margins(mw)[3] == 240 and edges.bottom.insets == {}
    monkeypatch.setattr(screenedges.windows, "keyboard_overlap", lambda w: 0)
    mw.bottomWeb.hidden = True
    edges.update()
    assert margins(mw)[3] == 34 and edges.bottom.insets == {}
    mw.bottomWeb.hidden = False
    mw.pm.meta.clear()
    edges.update()
    assert "night-mode" not in mw.bottomWeb.scripts[-1]
    assert "min-height: 48px" in mw.bottomWeb.scripts[-1]
    assert edges.bottom.insets == {"bottom": 34}


def test_amoled_sets_and_restores_native_background_in_night_mode(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from types import SimpleNamespace
    from PyQt6.QtGui import QColor

    from kioku import advanced, screenedges

    class BgPage(Page):
        def __init__(self) -> None:
            super().__init__()
            self._bg = QColor("#2c2c2c")

        def backgroundColor(self) -> QColor:
            return self._bg

        def setBackgroundColor(self, color: QColor) -> None:
            self._bg = QColor(color)

    mw = Main()
    for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
        w._page = BgPage()
    mw.pm = SimpleNamespace(meta={advanced.DISPLAY_AMOLED_KEY: True})
    night = {"on": True}
    monkeypatch.setattr(screenedges, "_is_night_mode", lambda: night["on"])
    edges = ScreenEdges(mw)
    for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
        assert w.page().backgroundColor().name() == "#000000"
    # Turning off night mode restores original native surface color
    night["on"] = False
    edges.update()
    for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
        assert w.page().backgroundColor().name() == "#2c2c2c"


def test_paper_and_amoled_native_background_and_cleanup(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from types import SimpleNamespace
    from PyQt6.QtGui import QColor

    from kioku import advanced, papertheme, screenedges

    class BgPage(Page):
        def __init__(self, initial: str = "#f5f5f5") -> None:
            super().__init__()
            self._bg = QColor(initial)

        def backgroundColor(self) -> QColor:
            return self._bg

        def setBackgroundColor(self, color: QColor) -> None:
            self._bg = QColor(color)

    mw = Main()
    for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
        w._page = BgPage("#f5f5f5")
    mw.pm = SimpleNamespace(meta={
        advanced.DISPLAY_PAPER_KEY: True,
        advanced.DISPLAY_AMOLED_KEY: True,
    })
    night = {"on": False}
    monkeypatch.setattr(screenedges, "_is_night_mode", lambda: night["on"])
    try:
        edges = ScreenEdges(mw)
        assert screenedges.surface_mode(mw.pm.meta) == "paper"
        for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
            assert w.page().backgroundColor().name() == "#f7f4ec"
            assert "#f7f4ec" in w.scripts[-1]
            assert len(w.page().scripts().toList()) == 1
        assert "html:not(.night-mode) body {" not in mw.web.scripts[-1]
        assert "body.card:not(.nightMode):not(.night_mode)" in mw.web.scripts[-1]
        # Idempotent update must not re-measure bottomWeb
        adjusted = mw.bottomWeb.adjusted
        edges.update()
        assert mw.bottomWeb.adjusted == adjusted

        # Switch to Night Mode (Anki synchronously changes canvas to #2c2c2c first)
        night["on"] = True
        for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
            w.page().setBackgroundColor(QColor("#2c2c2c"))
        edges.update()
        assert screenedges.surface_mode(mw.pm.meta) == "amoled"
        for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
            assert w.page().backgroundColor().name() == "#000000"

        # Disable AMOLED while staying in Night Mode -> restores #2c2c2c (not stale #f5f5f5)
        mw.pm.meta[advanced.DISPLAY_AMOLED_KEY] = False
        edges.update()
        assert screenedges.surface_mode(mw.pm.meta) == "night"
        for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
            assert w.page().backgroundColor().name() == "#2c2c2c"

        # Back to Light Mode with Paper still on (Anki sets #f5f5f5 first)
        night["on"] = False
        for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
            w.page().setBackgroundColor(QColor("#f5f5f5"))
        edges.update()
        assert screenedges.surface_mode(mw.pm.meta) == "paper"
        for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
            assert w.page().backgroundColor().name() == "#f7f4ec"

        # Clear prefs -> restores #f5f5f5 and strips paper/night CSS
        mw.pm.meta.clear()
        edges.update()
        assert screenedges.surface_mode(mw.pm.meta) == "light"
        for w in (mw.toolbarWeb, mw.web, mw.bottomWeb):
            assert w.page().backgroundColor().name() == "#f5f5f5"
            assert "#f7f4ec" not in w.scripts[-1]
    finally:
        papertheme.sync_qt_surface(mw, "light", force=True)


def test_system_bars_icon_contrast_syncs_and_deduplicates(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import sys
    from types import SimpleNamespace

    from kioku import advanced, papertheme, screenedges

    calls: list[bool] = []
    fake_platform = SimpleNamespace(set_system_bars_light=lambda light: calls.append(light))
    monkeypatch.setitem(sys.modules, "kioku_platform", fake_platform)

    mw = Main()
    mw.pm = SimpleNamespace(meta={
        advanced.DISPLAY_PAPER_KEY: True,
        advanced.DISPLAY_AMOLED_KEY: True,
    })
    night = {"on": False}
    monkeypatch.setattr(screenedges, "_is_night_mode", lambda: night["on"])
    try:
        edges = ScreenEdges(mw)
        # Light + Paper -> dark icons on light bars (light=True)
        assert calls == [True]
        # Repeated update with same mode must not spam JNI
        edges.update()
        assert calls == [True]
        # Night + AMOLED -> light icons on dark bars (light=False)
        night["on"] = True
        edges.update()
        assert calls == [True, False]
        # theme_did_change resets instance cache and re-syncs
        monkeypatch.setattr(screenedges, "_instance", edges)
        screenedges._on_theme_did_change()
        edges.update()
        assert calls == [True, False, False]
        # Back to Light normal (no Paper) -> light=True
        night["on"] = False
        mw.pm.meta.clear()
        edges.update()
        assert calls == [True, False, False, True]
    finally:
        papertheme.sync_qt_surface(mw, "light", force=True)


def test_secondary_webview_surface_hook_respects_night_mode(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from types import SimpleNamespace
    from PyQt6.QtGui import QColor

    from kioku import advanced, screenedges

    class BgPage(Page):
        def __init__(self) -> None:
            super().__init__()
            self._bg = QColor("#ffffff")

        def backgroundColor(self) -> QColor:
            return self._bg

        def setBackgroundColor(self, color: QColor) -> None:
            self._bg = QColor(color)

    mw = Main()
    mw.pm = SimpleNamespace(meta={
        advanced.DISPLAY_PAPER_KEY: True,
        advanced.DISPLAY_AMOLED_KEY: True,
    })
    monkeypatch.setattr(screenedges.aqt, "mw", mw, raising=False)
    night = {"on": False}
    monkeypatch.setattr(screenedges, "_is_night_mode", lambda: night["on"])

    # Main window webviews are skipped by the secondary hook
    main_content = SimpleNamespace(head="")
    screenedges._apply_surface_to_webview(main_content, SimpleNamespace(web=mw.web))
    assert main_content.head == ""

    # Secondary webview in Light+Paper gets Paper CSS + #f7f4ec background
    sec_web = SimpleNamespace(page=lambda p=BgPage(): p)
    sec_content = SimpleNamespace(head="")
    screenedges._apply_surface_to_webview(sec_content, SimpleNamespace(web=sec_web))
    assert 'id="kioku-paper"' in sec_content.head
    assert sec_web.page().backgroundColor().name() == "#f7f4ec"

    # Secondary webview in Night+AMOLED gets AMOLED CSS + #000000 (never Paper bg)
    night["on"] = True
    sec_web2 = SimpleNamespace(page=lambda p=BgPage(): p)
    sec_content2 = SimpleNamespace(head="")
    screenedges._apply_surface_to_webview(sec_content2, SimpleNamespace(web=sec_web2))
    assert 'id="kioku-amoled"' in sec_content2.head
    assert 'id="kioku-paper"' not in sec_content2.head
    assert sec_web2.page().backgroundColor().name() == "#000000"
