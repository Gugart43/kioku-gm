"""Use real Qt window containers and stub only the JNI boundary on desktop."""

from __future__ import annotations

import importlib
import json
import os
import sys
import types
from pathlib import Path
from unittest.mock import Mock, call

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6 import sip
from PyQt6.QtCore import QEvent
from PyQt6.QtGui import QWindow
from PyQt6.QtWidgets import QApplication, QWidget

app = QApplication.instance() or QApplication([])


@pytest.fixture
def android_view(monkeypatch):
    root = Path(__file__).resolve().parents[2] / "android/python/kioku_platform"
    package = types.ModuleType("test_android_platform")
    package.__path__ = [str(root)]
    native = Mock()
    native.call.return_value = "null"
    native.view_handle.side_effect = [101, 102, 103]
    monkeypatch.setitem(sys.modules, "_kioku_android", native)
    monkeypatch.setitem(sys.modules, package.__name__, package)
    try:
        module = importlib.import_module(package.__name__ + ".webview")
        monkeypatch.setattr(module, "QWindow", types.SimpleNamespace(fromWinId=lambda _: QWindow()))
        yield module, native, module.WebView()
    finally:
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        for suffix in (".webview", ".bridge"):
            sys.modules.pop(package.__name__ + suffix, None)


def test_handle_lives_until_window_destruction(android_view):
    _, native, view = android_view
    first, second = QWidget(), QWidget()
    view.attach(first)
    assert view._container is not None
    view.detach()
    view.attach(first)
    assert not view._container.isHidden()
    assert native.view_handle.call_count == 1
    view.attach(second)
    native.release_view_handle.assert_not_called()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    native.release_view_handle.assert_called_once_with(101)
    view.close()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert native.release_view_handle.call_args_list == [call(101), call(102)]


def test_host_destroyed_before_page(android_view):
    _, native, view = android_view
    host = QWidget()
    view.attach(host)
    sip.delete(host)
    view.detach()
    view.close()
    native.release_view_handle.assert_called_once_with(101)


@pytest.mark.parametrize("failure", ["null", "exception", "container"])
def test_failed_adoption_releases_once(android_view, monkeypatch, failure):
    module, native, view = android_view
    host = QWidget()
    if failure == "container":
        monkeypatch.setattr(module, "QWidget", types.SimpleNamespace(
            createWindowContainer=Mock(side_effect=RuntimeError("container"))))
    elif failure == "exception":
        module.QWindow.fromWinId = Mock(side_effect=RuntimeError("exception"))
    else:
        module.QWindow.fromWinId = lambda _: None
    if failure == "null":
        view.attach(host)
    else:
        with pytest.raises(RuntimeError, match=failure):
            view.attach(host)
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    view.close()
    native.release_view_handle.assert_called_once_with(101)


def test_bridge_error_preserves_current_container(android_view, monkeypatch):
    module, native, view = android_view
    first, second = QWidget(), QWidget()
    view.attach(first)
    with monkeypatch.context() as patch:
        patch.setattr(module.bridge, "call", Mock(side_effect=RuntimeError("JNI")))
        with pytest.raises(RuntimeError, match="JNI"):
            view.attach(second)
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert view._host is first
    native.release_view_handle.assert_called_once_with(102)
    view.close()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert native.release_view_handle.call_args_list == [call(102), call(101)]


def test_deleted_host_does_not_crash_zoom_or_scripts(android_view):
    _, native, view = android_view
    host = QWidget()
    view.attach(host)
    sip.delete(host)
    # Must not raise RuntimeError on deleted QWidget host
    view.set_zoom(1.3)
    view.set_user_scripts([])
    view.attach(host)
    assert view._host is None
    view.close()
    native.release_view_handle.assert_called_once_with(101)


def test_tap_feedback_stays_in_the_main_frame_when_zoom_changes(android_view):
    module, native, view = android_view
    view.set_user_scripts([("existing()", module.AT_DOCUMENT_END, False)])
    view.set_zoom(1.3)
    view.set_zoom(1.0)

    script_calls = [
        json.loads(args[1])["scripts"]
        for args, _ in native.call.call_args_list
        if args[0] == "webview.scripts"
    ]
    assert [len(scripts) for scripts in script_calls] == [2, 3, 2]
    for scripts in script_calls:
        assert scripts[0] == {"source": "existing()", "when": module.AT_DOCUMENT_END, "mainOnly": False}
        assert scripts[1] == {
            "source": module.TAP_FEEDBACK,
            "when": module.AT_DOCUMENT_END,
            "mainOnly": True,
        }


def test_close_waits_for_container_destruction_before_webview_destroy(android_view):
    _, native, view = android_view
    host = QWidget()
    view.attach(host)
    native.call.reset_mock()
    view.close()
    # webview.destroy must not fire before DeferredDelete tears down the container
    destroy_calls = [c for c in native.call.call_args_list if c.args and c.args[0] == "webview.destroy"]
    assert destroy_calls == []
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    destroy_calls = [c for c in native.call.call_args_list if c.args and c.args[0] == "webview.destroy"]
    assert len(destroy_calls) == 1
    assert json.loads(destroy_calls[0].args[1]) == {"id": view.id}
    # Second close() is a no-op
    view.close()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert len([c for c in native.call.call_args_list if c.args and c.args[0] == "webview.destroy"]) == 1


def test_android_system_bars_appearance_bridge_contract():
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    activity = (root / "android/package/src/io/ankidesk/kioku/KiokuActivity.java").read_text(encoding="utf8")
    bridge_java = (root / "android/package/src/io/ankidesk/kioku/KiokuBridge.java").read_text(encoding="utf8")
    platform_py = (root / "android/python/kioku_platform/__init__.py").read_text(encoding="utf8")

    assert "void setSystemBarsLight(boolean light)" in activity
    assert "systemBarsLightOverride" in activity
    assert "controller.setAppearanceLightStatusBars(light);" in activity
    assert 'case "systemBars.appearance":' in bridge_java
    assert "setSystemBarsLight(light)" in bridge_java
    assert '"set_system_bars_light"' in platform_py
    assert 'bridge.call("systemBars.appearance", light=bool(light))' in platform_py
    assert "view.setScrollBarStyle(View.SCROLLBARS_INSIDE_OVERLAY);" in bridge_java
    assert "view.setScrollbarFadingEnabled(true);" in bridge_java
    assert "setVerticalScrollbarThumbDrawable(" in bridge_java
    assert "setHorizontalScrollbarThumbDrawable(" in bridge_java
    assert "styleScrollbars(p.view, light);" in bridge_java
