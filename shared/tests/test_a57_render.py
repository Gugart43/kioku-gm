"""Measure phone layouts in a real desktop Qt WebEngine, isolated from Anki."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def test_a57_layouts() -> None:
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QTWEBENGINE_DISABLE_SANDBOX="1")
    subprocess.run([sys.executable, __file__], env=env, timeout=45, check=True)


def measure() -> None:
    from PyQt6.QtCore import QEventLoop, QTimer
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtWidgets import QApplication

    sys.path.append(str(Path(__file__).resolve().parents[1] / "python"))
    from kioku.amoledtheme import AMOLED_BARS_CSS, AMOLED_CANVAS_CSS, AMOLED_CONTROLS_CSS
    from kioku.papertheme import PAPER_BARS_CSS, PAPER_CANVAS_CSS, PAPER_CONTROLS_CSS
    from kioku.webscripts import PHONE_CSS

    app = QApplication(["layout-test"])
    view = QWebEngineView()
    view.show()
    buttons = "".join(
        f'<td><button data-ease="{i}">{label}<span>10 min</span></button></td>'
        for i, label in enumerate(["Novamente", "Difícil", "Bom", "Fácil"], 1)
    )
    html = (
        f"<style>{PHONE_CSS}body{{margin:0}}button{{font-size:15px;white-space:nowrap}}</style>"
        f'<div id="middle"><center><table cellspacing="0" cellpadding="0"><tr>{buttons}</tr></table>'
        '<table cellspacing="0" cellpadding="0"><tr>'
        '<td align="center"><button id="ansbut">Mostrar resposta</button></td>'
        '</tr></table></center></div>'
        '<div id="qa"><img width="1300" height="10">'
        '<table><tr><td style="min-width:1200px">Lab</td></tr></table>'
        '<mjx-container display="true"><div style="width:1200px">x</div></mjx-container>'
        f'<span class="cloze">{"x" * 180}</span></div>'
    )
    probe = """
    (() => {
        const buttons = Array.from(document.querySelectorAll('button[data-ease]'));
        const ans = document.getElementById('ansbut').getBoundingClientRect();
        const ansCentered = Math.abs(ans.left - (innerWidth - ans.right)) <= 2;
        const ansWide = innerWidth <= 583 ? ans.width >= Math.min(innerWidth - 28, 340) : ans.width > 0;
        const wide = Array.from(document.querySelectorAll('#qa table, mjx-container'));
        return [
            innerWidth, document.documentElement.scrollWidth,
            buttons.length, buttons.every(b => b.scrollWidth <= b.clientWidth + 1),
            wide.every(e => getComputedStyle(e).overflowX === 'auto' && e.scrollWidth > e.clientWidth),
            ansCentered, ansWide
        ];
    })()
    """
    for width, height in (
        (295, 648), (316, 648), (384, 842), (411, 842), (432, 936), (450, 975), (686, 316), (892, 411)
    ):
        view.resize(width, height)
        app.processEvents()
        loop = QEventLoop()
        view.loadFinished.connect(loop.quit)
        view.setHtml(html)
        QTimer.singleShot(10000, loop.quit)
        loop.exec()
        view.loadFinished.disconnect(loop.quit)
        result = []
        view.page().runJavaScript(probe, lambda data: (result.append(data), loop.quit()))
        QTimer.singleShot(10000, loop.quit)
        loop.exec()
        assert result == [[width, width, 4, True, True, True, True]], (width, result)

    # Clinical Paper Reviewer check (432dp A57: AnkiMBR body.card #f2f5f9 overridden to #f7f4ec,
    # inner card untouched, button colors + Night Mode isolation)
    paper_html = (
        f"<style>{PAPER_CANVAS_CSS}{PAPER_CONTROLS_CSS}{PHONE_CSS}"
        ".card{background-color:#f2f5f9;}body{margin:0}button{font-size:15px;white-space:nowrap}</style>"
        '<body class="card">'
        f'<div id="middle"><center><table cellspacing="0" cellpadding="0"><tr>{buttons}</tr></table>'
        '<table cellspacing="0" cellpadding="0"><tr>'
        '<td align="center"><button id="ansbut">Mostrar resposta</button></td>'
        '</tr></table></center></div>'
        '<div id="qa"><div class="ambr-card" style="background-color:#ffffff"><img width="1300" height="10"></div></div>'
        "</body>"
    )
    view.resize(432, 936)
    app.processEvents()
    loop = QEventLoop()
    view.loadFinished.connect(loop.quit)
    view.setHtml(paper_html)
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    view.loadFinished.disconnect(loop.quit)
    paper_probe = """
    (() => {
        const htmlBg = getComputedStyle(document.documentElement).backgroundColor;
        const bodyBg = getComputedStyle(document.body).backgroundColor;
        const innerBg = getComputedStyle(document.querySelector('.ambr-card')).backgroundColor;
        const imgFilter = getComputedStyle(document.querySelector('#qa img')).filter;
        const goodColor = getComputedStyle(document.querySelector('button[data-ease="3"]')).color;
        const ansColor = getComputedStyle(document.getElementById('ansbut')).color;
        document.documentElement.classList.add('night-mode');
        const nightBg = getComputedStyle(document.documentElement).backgroundColor;
        return [document.documentElement.scrollWidth, innerWidth, htmlBg, bodyBg, innerBg, imgFilter, goodColor, ansColor, nightBg];
    })()
    """
    paper_res = []
    view.page().runJavaScript(paper_probe, lambda data: (paper_res.append(data), loop.quit()))
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    assert paper_res == [[
        432, 432,
        "rgb(247, 244, 236)",
        "rgb(247, 244, 236)",
        "rgb(255, 255, 255)",
        "none",
        "rgb(22, 101, 52)",
        "rgb(255, 255, 255)",
        "rgba(0, 0, 0, 0)",
    ]], paper_res

    # Toolbar resilience against TopWebView.update_background_image() inline background
    for mode_css, html_cls, expected_bg in (
        (PAPER_BARS_CSS, "", "rgb(241, 237, 226)"),
        (AMOLED_BARS_CSS, ' class="night-mode"', "rgb(0, 0, 0)"),
    ):
        bar_html = (
            f'<!doctype html><html{html_cls}><head><style>{mode_css}{PHONE_CSS}</style></head>'
            '<body class="fancy" style="background: rgb(242, 245, 249);">'
            '<div class="header"><div class="toolbar"><a class="hitem">Baralhos</a></div></div>'
            "</body></html>"
        )
        view.resize(432, 120)
        app.processEvents()
        loop = QEventLoop()
        view.loadFinished.connect(loop.quit)
        view.setHtml(bar_html)
        QTimer.singleShot(10000, loop.quit)
        loop.exec()
        view.loadFinished.disconnect(loop.quit)
        bar_res = []
        view.page().runJavaScript(
            "getComputedStyle(document.body).backgroundColor",
            lambda data: (bar_res.append(data), loop.quit()),
        )
        QTimer.singleShot(10000, loop.quit)
        loop.exec()
        assert bar_res == [expected_bg], (html_cls, bar_res)

    # AMOLED Adapted Dark theme render check (432dp + Light Mode isolation)
    amoled_html = (
        f'<!doctype html><html class="night-mode"><head><style>{AMOLED_CANVAS_CSS}{AMOLED_CONTROLS_CSS}{PHONE_CSS}'
        'body{margin:0}button{font-size:15px;white-space:nowrap}</style></head>'
        f'<body><div id="middle"><center><table cellspacing="0" cellpadding="0"><tr>{buttons}</tr></table></center></div>'
        '<div id="qa"><img width="1300" height="10"></div></body></html>'
    )
    view.resize(432, 936)
    app.processEvents()
    loop = QEventLoop()
    view.loadFinished.connect(loop.quit)
    view.setHtml(amoled_html)
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    view.loadFinished.disconnect(loop.quit)
    amoled_probe = """
    (() => {
        const htmlBg = getComputedStyle(document.documentElement).backgroundColor;
        const imgFilter = getComputedStyle(document.querySelector('#qa img')).filter;
        const overflow = document.documentElement.scrollWidth - innerWidth;
        document.documentElement.classList.remove('night-mode');
        const lightBg = getComputedStyle(document.documentElement).backgroundColor;
        return [overflow, htmlBg, imgFilter, lightBg];
    })()
    """
    amoled_res = []
    view.page().runJavaScript(amoled_probe, lambda data: (amoled_res.append(data), loop.quit()))
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    assert amoled_res == [[0, "rgb(0, 0, 0)", "none", "rgba(0, 0, 0, 0)"]], amoled_res
    view.close()


if __name__ == "__main__":
    measure()
