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
    from kioku.papertheme import PAPER_BARS_CSS, PAPER_CONTROLS_CSS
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
        const wide = Array.from(document.querySelectorAll('#qa table, mjx-container'));
        return [
            innerWidth, document.documentElement.scrollWidth,
            buttons.length, buttons.every(b => b.scrollWidth <= b.clientWidth + 1),
            wide.every(e => getComputedStyle(e).overflowX === 'auto' && e.scrollWidth > e.clientWidth),
            ansCentered
        ];
    })()
    """
    for width, height in ((295, 648), (316, 648), (384, 842), (411, 842), (686, 316), (892, 411)):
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
        assert result == [[width, width, 4, True, True, True]], (width, result)

    # Clinical Paper theme render check (384dp A57 portrait + Night Mode isolation)
    paper_html = (
        f"<style>{PAPER_BARS_CSS}{PAPER_CONTROLS_CSS}{PHONE_CSS}"
        "body{margin:0}button{font-size:15px;white-space:nowrap}</style>"
        f'<div id="middle"><center><table cellspacing="0" cellpadding="0"><tr>{buttons}</tr></table>'
        '<table cellspacing="0" cellpadding="0"><tr>'
        '<td align="center"><button id="ansbut">Mostrar resposta</button></td>'
        '</tr></table></center></div>'
        '<div id="qa"><img width="1300" height="10"></div>'
    )
    view.resize(384, 842)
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
        const imgFilter = getComputedStyle(document.querySelector('#qa img')).filter;
        const goodColor = getComputedStyle(document.querySelector('button[data-ease="3"]')).color;
        document.documentElement.classList.add('night-mode');
        const nightBg = getComputedStyle(document.documentElement).backgroundColor;
        return [document.documentElement.scrollWidth, innerWidth, htmlBg, imgFilter, goodColor, nightBg];
    })()
    """
    paper_res = []
    view.page().runJavaScript(paper_probe, lambda data: (paper_res.append(data), loop.quit()))
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    assert paper_res == [[384, 384, "rgb(247, 244, 236)", "none", "rgb(22, 101, 52)", "rgba(0, 0, 0, 0)"]], paper_res
    view.close()


if __name__ == "__main__":
    measure()
