"""Tests for two-stage Reviewer answer visual confirmation."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

if __name__ != "__main__":
    import pytest

    from kioku import advanced, answerfeedback, screenedges
else:
    pytest = SimpleNamespace(mark=SimpleNamespace(parametrize=lambda *a, **kw: (lambda fn: fn)))


@pytest.mark.parametrize(
    ("button_count", "ease", "expected"),
    [
        (4, 1, "again"),
        (4, 2, "hard"),
        (4, 3, "good"),
        (4, 4, "easy"),
        (3, 1, "again"),
        (3, 2, "good"),
        (3, 3, "easy"),
        (2, 1, "again"),
        (2, 2, "good"),
        (4, 0, None),
        (4, 5, None),
        (4, -1, None),
        (4, True, None),
        (4, "3", None),
    ],
)
def test_ease_mapping_2_3_and_4_buttons(button_count: int, ease, expected: str | None) -> None:  # type: ignore[no-untyped-def]
    assert answerfeedback.ease_to_rating(ease, button_count) == expected


def test_button_label_cache_sanitization_and_cleanup() -> None:
    raw = (
        (1, '<span class="shortcut">1</span> <b>Novamente</b>'),
        (2, "Dif&iacute;cil  "),
        (3, "<i>Bom</i> &amp; OK"),
        (4, "Fácil"),
    )
    returned = answerfeedback._remember_labels(raw, object(), object())
    assert returned is raw
    assert answerfeedback.resolve_label(1, "again") == "1 Novamente"
    assert answerfeedback.resolve_label(2, "hard") == "Difícil"
    assert answerfeedback.resolve_label(3, "good") == "Bom & OK"
    assert answerfeedback.resolve_label(4, "easy") == "Fácil"
    answerfeedback._clear_labels()
    assert answerfeedback._button_labels == {}


def test_did_answer_card_guards_themes_and_interval(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import aqt
    from aqt.qt import sip

    monkeypatch.setattr(sip, "isdeleted", lambda _w: False)
    evals: list[str] = []

    class FakeWeb:
        def eval(self, js: str) -> None:
            evals.append(js)

    class FakeSched:
        def answerButtons(self, _card) -> int:  # type: ignore[no-untyped-def]
            return 4

        def describe_next_states(self, _states) -> list[str]:  # type: ignore[no-untyped-def]
            return ["<10m", "12h", "4d", "7d"]

    mw = SimpleNamespace(
        state="review",
        web=FakeWeb(),
        pm=SimpleNamespace(meta={advanced.DISPLAY_PAPER_KEY: True}),
        col=SimpleNamespace(conf={"estTimes": True}, sched=FakeSched()),
    )
    reviewer = SimpleNamespace(mw=mw, web=mw.web, _v3=SimpleNamespace(states=object()))
    monkeypatch.setattr(aqt, "mw", mw, raising=False)
    monkeypatch.setattr(screenedges, "_is_night_mode", lambda: False)

    answerfeedback._remember_labels(((1, "Novamente"), (2, "Difícil"), (3, "Bom"), (4, "Fácil")), reviewer, object())
    answerfeedback._on_answer(reviewer, object(), 3)
    assert len(evals) == 1
    assert '"good"' in evals[0]
    assert '"paper"' in evals[0]
    assert '"Bom"' in evals[0]
    assert '"4d"' in evals[0]

    # Respect estTimes=False
    mw.col.conf["estTimes"] = False
    answerfeedback._on_answer(reviewer, object(), 1)
    assert len(evals) == 2
    assert '"<10m"' not in evals[1]

    # No-op outside review state or with deleted web
    mw.state = "deckBrowser"
    answerfeedback._on_answer(reviewer, object(), 3)
    assert len(evals) == 2

    mw.state = "review"
    monkeypatch.setattr(sip, "isdeleted", lambda _w: True)
    answerfeedback._on_answer(reviewer, object(), 3)
    assert len(evals) == 2
    answerfeedback._clear_labels()


def test_stage1_injected_only_for_reviewer_bottom_bar() -> None:
    from aqt.reviewer import ReviewerBottomBar

    class OtherContext:
        pass

    wc1 = SimpleNamespace(head="")
    answerfeedback._inject_bottom_stage1(wc1, OtherContext())
    assert wc1.head == ""

    wc2 = SimpleNamespace(head="")
    ctx = ReviewerBottomBar.__new__(ReviewerBottomBar)
    answerfeedback._inject_bottom_stage1(wc2, ctx)
    assert "kioku-answer-stage1" in wc2.head
    # Idempotent
    once = wc2.head
    answerfeedback._inject_bottom_stage1(wc2, ctx)
    assert wc2.head == once


def test_js_webview87_compat() -> None:
    js = answerfeedback.feedback_js("good", "Bom", theme="paper", interval="4d")
    assert "inset:" not in js
    assert "window.matchMedia&&window.matchMedia" in js
    assert "preventDefault" not in answerfeedback.BOTTOM_FEEDBACK_JS


def test_answer_feedback_render_singleton_xss_and_stage1() -> None:
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QTWEBENGINE_DISABLE_SANDBOX="1")
    subprocess.run([sys.executable, __file__], env=env, timeout=45, check=True)


def _measure() -> None:
    from PyQt6.QtCore import QEventLoop, QTimer
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtWidgets import QApplication

    sys.path.append(str(Path(__file__).resolve().parents[1] / "python"))
    from kioku.answerfeedback import BOTTOM_FEEDBACK_JS, FEEDBACK_HOST_ID, feedback_js
    from kioku.webscripts import PHONE_CSS

    app = QApplication(["answer-feedback-test"])
    view = QWebEngineView()
    view.show()

    def run_js(script: str):
        loop = QEventLoop()
        out = []
        view.page().runJavaScript(script, lambda data: (out.append(data), loop.quit()))
        QTimer.singleShot(10000, loop.quit)
        loop.exec()
        return out[0] if out else None

    def load_html(doc: str, width: int, height: int) -> None:
        view.resize(width, height)
        app.processEvents()
        loop = QEventLoop()
        view.loadFinished.connect(loop.quit)
        view.setHtml(doc)
        QTimer.singleShot(10000, loop.quit)
        loop.exec()
        view.loadFinished.disconnect(loop.quit)

    # 1. Stage 2 pill: 5 rapid answers, XSS escaping, _showQuestion survival, zero overflow at 295px
    load_html('<!doctype html><html><head></head><body class="card"><div id="qa">Card 1</div></body></html>', 295, 648)
    for rating, label, theme, interval in (
        ("again", "Novamente", "light", "<10m"),
        ("hard", "Difícil", "night", "12h"),
        ("good", "Bom", "amoled", "4d"),
        ("easy", '<img src=x onerror="window.__xss=1">Fácil', "paper", "7d"),
        ("good", "Bom " + "X" * 80, "paper", "4d"),
    ):
        run_js(feedback_js(rating, label, theme=theme, interval=interval, duration_ms=120))

    # Simulate Anki's _showQuestion() replacing #qa and rewriting body.className
    state = run_js(
        f"""(() => {{
            document.getElementById('qa').innerHTML = '<div>Card 2</div>';
            document.body.className = 'card nightMode';
            const hosts = document.querySelectorAll('#{FEEDBACK_HOST_ID}');
            const host = hosts[0];
            const sr = host.shadowRoot;
            const pill = sr.querySelector('.pill');
            return {{
                count: hosts.length,
                parentTag: host.parentElement.tagName,
                rating: host.getAttribute('data-rating'),
                theme: host.getAttribute('data-theme'),
                hasShow: pill.classList.contains('kioku-show'),
                label: sr.querySelector('.label').textContent,
                meta: sr.querySelector('.meta').textContent,
                imgsInShadow: sr.querySelectorAll('img').length,
                xss: Boolean(window.__xss),
                pe: getComputedStyle(host).pointerEvents,
                overflow: document.documentElement.scrollWidth - innerWidth
            }};
        }})()"""
    )
    assert state["count"] == 1
    assert state["parentTag"] == "HTML"
    assert state["rating"] == "good"
    assert state["theme"] == "paper"
    assert state["hasShow"] is True
    assert state["label"].startswith("Bom XXX")
    assert state["meta"] == "4d"
    assert state["imgsInShadow"] == 0
    assert state["xss"] is False
    assert state["pe"] == "none"
    assert state["overflow"] == 0

    # Wait deterministically for short timeout cleanup
    run_js(feedback_js("easy", "Fácil", theme="paper", duration_ms=50))
    loop = QEventLoop()
    QTimer.singleShot(140, loop.quit)
    loop.exec()
    hidden = run_js(f"document.getElementById('{FEEDBACK_HOST_ID}').hidden")
    assert hidden is True

    # 2. Stage 1 bottom bar: click marks chosen/dim without changing height or overflowing 295px
    buttons = "".join(
        f'<td><button data-ease="{i}">{label}<span>10m</span></button></td>'
        for i, label in enumerate(("Novamente", "Difícil", "Bom", "Fácil"), 1)
    )
    bottom_doc = (
        f"<!doctype html><html><head><style>{PHONE_CSS}body{{margin:0}}button{{font-size:15px}}</style>"
        f"{BOTTOM_FEEDBACK_JS}</head>"
        f'<body><div id="middle"><center><table cellspacing="0" cellpadding="0"><tr>{buttons}</tr></table></center></div></body></html>'
    )
    load_html(bottom_doc, 295, 200)
    stage1 = run_js(
        """(() => {
            const beforeH = document.documentElement.offsetHeight;
            const btns = Array.from(document.querySelectorAll('#middle button[data-ease]'));
            btns[2].click();
            const afterH = document.documentElement.offsetHeight;
            const rects = btns.map(b => { const r = b.getBoundingClientRect(); return [r.left, r.right]; });
            return {
                beforeH, afterH,
                chosen: btns.map(b => b.classList.contains('kioku-ease-chosen')),
                dim: btns.map(b => b.classList.contains('kioku-ease-dim')),
                inBounds: rects.every(r => r[0] >= 0 && r[1] <= innerWidth + 0.5)
            };
        })()"""
    )
    assert stage1["beforeH"] == stage1["afterH"]
    assert stage1["chosen"] == [False, False, True, False]
    assert stage1["dim"] == [True, True, False, True]
    assert stage1["inBounds"] is True
    view.close()


if __name__ == "__main__":
    _measure()
