"""kioku.fullscreen: a swipe to the right asks whether to exit full screen."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import aqt
import aqt.main
import aqt.utils
from aqt.qt import QApplication, QWidget

from kioku import fullscreen

app = QApplication.instance() or QApplication([])


class Content:
    head = ""


class MainWindow(QWidget):
    def __init__(self, full: bool) -> None:
        super().__init__()
        self.fullscreen = full


def test_script_in_pages() -> None:
    content = Content()
    fullscreen._add_swipe(content, object())
    assert fullscreen.COMMAND in content.head


def test_other_messages_pass_through(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(aqt, "mw", MainWindow(True), raising=False)
    assert fullscreen._on_message((False, None), "ans", None) == (False, None)


def test_menu_only_in_full_screen(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    shown: list = []
    monkeypatch.setattr(fullscreen, "_confirm", shown.append)

    monkeypatch.setattr(aqt, "mw", MainWindow(False), raising=False)
    assert fullscreen._on_message((False, None), fullscreen.COMMAND, None) == (True, None)
    assert shown == []

    monkeypatch.setattr(aqt, "mw", MainWindow(True), raising=False)
    fullscreen._on_message((False, None), fullscreen.COMMAND, None)
    assert shown == [aqt.mw]


def test_confirm_exits_or_stays(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    left: list = []
    monkeypatch.setattr(fullscreen, "_exit", left.append)
    mw = MainWindow(True)

    fullscreen._confirm(mw)
    box = mw._kioku_full_screen_box
    fullscreen._confirm(mw)  # a second swipe while it is open
    assert mw._kioku_full_screen_box is box
    box.button(box.StandardButton.Cancel).click()
    assert left == [] and mw._kioku_full_screen_box is None

    fullscreen._confirm(mw)
    box = mw._kioku_full_screen_box
    next(b for b in box.buttons() if b.text() == "Exit Full Screen").click()
    assert left == [mw]


def test_toggle_without_active_window(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """The iPad's menu bar has the focus: Anki's toggle gets the main window."""
    toggled: list = []
    monkeypatch.setattr(
        aqt.main.AnkiQt,
        "on_toggle_full_screen",
        lambda self: toggled.append(self.app.activeWindow()),
    )
    monkeypatch.setattr(aqt.main.AnkiQt, "show_menubar", lambda self: None)
    monkeypatch.setattr(aqt.utils, "closeTooltip", lambda: None)
    hooks = type("Hooks", (), {})()
    hooks.webview_will_set_content = hooks.webview_did_receive_js_message = []
    monkeypatch.setattr(fullscreen, "gui_hooks", hooks)
    fullscreen.apply()

    mw = MainWindow(False)
    mw.app = app
    assert app.activeWindow() is None
    aqt.main.AnkiQt.on_toggle_full_screen(mw)
    assert toggled == [mw]
    assert app.activeWindow() is None  # the real one again


def test_swipe_off(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """The iPad: no swipe script, its message shows nothing."""
    shown: list = []
    monkeypatch.setattr(fullscreen, "_confirm", shown.append)
    monkeypatch.setattr(fullscreen, "SWIPE", False)
    content = Content()
    fullscreen._add_swipe(content, object())
    assert fullscreen.COMMAND not in content.head
    monkeypatch.setattr(aqt, "mw", MainWindow(True), raising=False)
    assert fullscreen._on_message((False, None), fullscreen.COMMAND, None) == (True, None)
    assert shown == []


def test_a57_edge_margin_and_interactive_guards() -> None:
    """BF4-04: zoom-normalized edge exclusion, interactive targets, bubble touchend."""
    script = fullscreen.SWIPE_RIGHT
    assert "__kiokuEdgeMargin" in script
    assert "__kiokuZoom" in script
    assert 'input[type="range"]' in script
    assert "canvas" in script
    assert "e.defaultPrevented" in script
    assert "capture: false" in script


def test_zero_edge_margin_and_zoom(monkeypatch) -> None:
    import subprocess
    from types import SimpleNamespace

    from kioku.advanced import DISPLAY_EDGE_MARGIN_KEY

    pm = SimpleNamespace(meta={DISPLAY_EDGE_MARGIN_KEY: 0})
    monkeypatch.setattr(aqt, "mw", SimpleNamespace(pm=pm), raising=False)
    content = Content()
    fullscreen._add_swipe(content, None)
    js = """
    global.window = global;
    const handlers = {};
    global.document = {addEventListener: (k, cb) => handlers[k] = cb};
    window.getSelection = () => "";
    window.innerWidth = 384;
    window.__kiokuZoom = 2;
    let hits = 0;
    global.pycmd = () => hits++;
    """ + content.head.replace("<script>", "").replace("</script>", "") + """
    function swipe(x) {
        handlers.touchstart({touches:[{clientX:x,clientY:100}]});
        handlers.touchend({touches:[],changedTouches:[{clientX:x+80,clientY:100}]});
    }
    swipe(1);
    if (hits !== 1) throw Error('zero must disable the margin');
    window.__kiokuEdgeMargin = 32;
    swipe(15);
    if (hits !== 1) throw Error('edge swipe leaked');
    swipe(17);
    if (hits !== 2) throw Error('zoom not applied');
    """
    subprocess.run(["node", "-e", js], timeout=15, check=True)


def test_default_prevented_clears_swipe_start() -> None:
    """A57-01: defaultPrevented touchend must clear start so the next touchend cannot fire."""
    assert "if (e.defaultPrevented) { start = null; return; }" in fullscreen.SWIPE_RIGHT
