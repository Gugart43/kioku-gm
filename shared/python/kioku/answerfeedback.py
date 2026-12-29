"""Two-stage visual confirmation when answering a card in the Reviewer.

Stage 1 (bottomWeb, 0 ms):
    Delegated click listener injected into ``ReviewerBottomBar`` via
    ``webview_will_set_content`` (never adds an extra QWebEngineScript or DOM
    node, preserving barsize.py invariants). Adds ``.kioku-ease-chosen`` to the
    tapped button and ``.kioku-ease-dim`` to sibling answer buttons, with an
    automatic 250 ms cleanup fallback.

Stage 2 (mw.web, ~580 ms):
    Triggered on ``gui_hooks.reviewer_did_answer_card`` so it remains visible
    even after Anki swaps ``#middle`` back to "Show Answer" or ``hidebars``
    collapses ``bottomWeb``, and works identically for touch, keyboard (1-4),
    gamepad, and auto-advance. Mounts a single Shadow-DOM host
    ``#kioku-answer-feedback`` on ``document.documentElement`` (outside ``#qa``
    and ``document.body`` so it survives ``_showQuestion()``).
"""

from __future__ import annotations

import html
import json
import logging
import re
from typing import Any

logger = logging.getLogger("kioku.answerfeedback")

FEEDBACK_HOST_ID = "kioku-answer-feedback"
DEFAULT_DURATION_MS = 580

_VALID_RATINGS = ("again", "hard", "good", "easy")
_VALID_THEMES = ("light", "paper", "night", "amoled")
_FALLBACK_LABELS = {
    "again": "Again",
    "hard": "Hard",
    "good": "Good",
    "easy": "Easy",
}
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")

# Cached sanitized labels for the currently displayed answer buttons (ease -> label).
# Never holds references to Card or Reviewer objects.
_button_labels: dict[int, str] = {}

# Stage 1: injected into ReviewerBottomBar <head>. Pure ES5 for WebView 87 compat.
BOTTOM_FEEDBACK_JS = (
    '<script id="kioku-answer-stage1">'
    "(function(){"
    "if(window.__kiokuAnswerStage1)return;"
    "window.__kiokuAnswerStage1=true;"
    "var clearTimer=null;"
    "function clearState(){"
    "clearTimer=null;"
    "var all=document.querySelectorAll('#middle button[data-ease]');"
    "for(var i=0;i<all.length;i++){"
    "all[i].classList.remove('kioku-ease-chosen');"
    "all[i].classList.remove('kioku-ease-dim');"
    "}"
    "}"
    "document.addEventListener('click',function(e){"
    "var t=e&&e.target;"
    "if(!t||!t.closest)return;"
    "var btn=t.closest('#middle button[data-ease]');"
    "if(!btn)return;"
    "if(clearTimer){clearTimeout(clearTimer);clearTimer=null;}"
    "var all=document.querySelectorAll('#middle button[data-ease]');"
    "for(var i=0;i<all.length;i++){"
    "if(all[i]===btn){"
    "all[i].classList.add('kioku-ease-chosen');"
    "all[i].classList.remove('kioku-ease-dim');"
    "}else{"
    "all[i].classList.add('kioku-ease-dim');"
    "all[i].classList.remove('kioku-ease-chosen');"
    "}"
    "}"
    "clearTimer=setTimeout(clearState,250);"
    "},false);"
    "})();"
    "</script>"
)

# Inline 15x15 stroke SVG icons (no external fonts; WCAG 1.4.1 non-color cue).
_ICON_PATHS = {
    "again": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
    "hard": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "good": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "easy": '<path d="M2.5 12.5l4 4L15 8"/><path d="M10.5 15l2 2 9-9"/>',
}

_PILL_SHADOW_CSS = (
    ":host{"
    "position:fixed;left:0;right:0;bottom:16px;"
    "display:flex;justify-content:center;"
    "pointer-events:none !important;"
    "user-select:none !important;-webkit-user-select:none !important;"
    "touch-action:none !important;"
    "z-index:2147483000;contain:layout style;"
    "}"
    ":host([hidden]){display:none !important;}"
    ".pill{"
    "display:inline-flex;align-items:center;gap:7px;"
    "min-height:34px;max-width:calc(100vw - 32px);box-sizing:border-box;"
    "padding:7px 14px 7px 11px;border-radius:999px;"
    "border:1px solid var(--pill-border);"
    "background:var(--pill-bg);color:var(--pill-fg);"
    "box-shadow:var(--pill-shadow);"
    "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;"
    "font-size:13.5px;font-weight:600;line-height:1.2;letter-spacing:0.01em;"
    "white-space:nowrap;overflow:hidden;text-overflow:ellipsis;"
    "backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);"
    "opacity:0;transform:translateY(8px) scale(0.96);"
    "will-change:opacity,transform;"
    "}"
    ".pill.kioku-show{animation:kioku-pill-life var(--pill-dur,580ms) cubic-bezier(0.2,0.8,0.2,1) forwards;}"
    ".pill.kioku-show.kioku-reduced{animation-name:kioku-pill-fade;}"
    "@keyframes kioku-pill-life{"
    "0%{opacity:0;transform:translateY(8px) scale(0.96);}"
    "18%{opacity:1;transform:translateY(0) scale(1);}"
    "74%{opacity:1;transform:translateY(0) scale(1);}"
    "100%{opacity:0;transform:translateY(-4px) scale(0.98);}"
    "}"
    "@keyframes kioku-pill-fade{"
    "0%{opacity:0;transform:none;}"
    "18%{opacity:1;transform:none;}"
    "76%{opacity:1;transform:none;}"
    "100%{opacity:0;transform:none;}"
    "}"
    "@media (prefers-reduced-motion:reduce){"
    ".pill{transform:none;}"
    ".pill.kioku-show{animation-name:kioku-pill-fade;}"
    "}"
    ".icon{display:inline-flex;flex:0 0 auto;color:var(--pill-icon);}"
    ".label{overflow:hidden;text-overflow:ellipsis;}"
    ".sep{color:var(--pill-meta);opacity:0.7;flex:0 0 auto;}"
    ".meta{color:var(--pill-meta);font-size:12px;font-weight:500;"
    "font-variant-numeric:tabular-nums;flex:0 0 auto;}"
    ".sep[hidden],.meta[hidden]{display:none !important;}"
    # Light theme
    ':host([data-theme="light"]){--pill-meta:#475569;--pill-shadow:0 4px 14px rgba(15,23,42,0.12);}'
    ':host([data-theme="light"][data-rating="again"]){--pill-bg:rgba(254,242,242,0.96);--pill-border:rgba(220,38,38,0.34);--pill-fg:#991b1b;--pill-icon:#dc2626;}'
    ':host([data-theme="light"][data-rating="hard"]){--pill-bg:rgba(255,251,235,0.96);--pill-border:rgba(217,119,6,0.36);--pill-fg:#92400e;--pill-icon:#d97706;}'
    ':host([data-theme="light"][data-rating="good"]){--pill-bg:rgba(240,253,244,0.96);--pill-border:rgba(22,163,74,0.34);--pill-fg:#166534;--pill-icon:#16a34a;}'
    ':host([data-theme="light"][data-rating="easy"]){--pill-bg:rgba(240,249,255,0.96);--pill-border:rgba(2,132,199,0.34);--pill-fg:#075985;--pill-icon:#0284c7;}'
    # Night theme
    ':host([data-theme="night"]){--pill-meta:#a1a1aa;--pill-shadow:0 6px 18px rgba(0,0,0,0.45);}'
    ':host([data-theme="night"][data-rating="again"]){--pill-bg:rgba(43,22,25,0.96);--pill-border:rgba(248,113,113,0.42);--pill-fg:#fecaca;--pill-icon:#f87171;}'
    ':host([data-theme="night"][data-rating="hard"]){--pill-bg:rgba(43,33,19,0.96);--pill-border:rgba(251,191,36,0.42);--pill-fg:#fde68a;--pill-icon:#fbbf24;}'
    ':host([data-theme="night"][data-rating="good"]){--pill-bg:rgba(19,41,29,0.96);--pill-border:rgba(74,222,128,0.42);--pill-fg:#bbf7d0;--pill-icon:#4ade80;}'
    ':host([data-theme="night"][data-rating="easy"]){--pill-bg:rgba(17,36,51,0.96);--pill-border:rgba(56,189,248,0.42);--pill-fg:#bae6fd;--pill-icon:#38bdf8;}'
    # AMOLED true-black theme
    ':host([data-theme="amoled"]){--pill-meta:#a1a1aa;--pill-shadow:0 6px 20px rgba(0,0,0,0.72);}'
    ':host([data-theme="amoled"][data-rating="again"]){--pill-bg:rgba(28,14,16,0.97);--pill-border:rgba(248,113,113,0.48);--pill-fg:#fecaca;--pill-icon:#f87171;}'
    ':host([data-theme="amoled"][data-rating="hard"]){--pill-bg:rgba(28,21,10,0.97);--pill-border:rgba(251,191,36,0.48);--pill-fg:#fde68a;--pill-icon:#fbbf24;}'
    ':host([data-theme="amoled"][data-rating="good"]){--pill-bg:rgba(11,28,18,0.97);--pill-border:rgba(74,222,128,0.48);--pill-fg:#bbf7d0;--pill-icon:#4ade80;}'
    ':host([data-theme="amoled"][data-rating="easy"]){--pill-bg:rgba(9,24,36,0.97);--pill-border:rgba(56,189,248,0.48);--pill-fg:#bae6fd;--pill-icon:#38bdf8;}'
    # Paper clinical theme
    ':host([data-theme="paper"]){--pill-meta:#57534e;--pill-shadow:0 4px 14px rgba(28,25,23,0.09);}'
    ':host([data-theme="paper"][data-rating="again"]){--pill-bg:rgba(248,237,232,0.96);--pill-border:rgba(185,28,28,0.32);--pill-fg:#991b1b;--pill-icon:#b91c1c;}'
    ':host([data-theme="paper"][data-rating="hard"]){--pill-bg:rgba(246,238,226,0.96);--pill-border:rgba(146,64,14,0.32);--pill-fg:#78350f;--pill-icon:#92400e;}'
    ':host([data-theme="paper"][data-rating="good"]){--pill-bg:rgba(234,241,231,0.96);--pill-border:rgba(21,128,61,0.32);--pill-fg:#166534;--pill-icon:#15803d;}'
    ':host([data-theme="paper"][data-rating="easy"]){--pill-bg:rgba(232,238,247,0.96);--pill-border:rgba(0,78,184,0.32);--pill-fg:#003d91;--pill-icon:#004eb8;}'
)


def sanitize_label(text: Any) -> str:
    """Strip HTML tags, unescape entities, and collapse whitespace."""
    if not isinstance(text, str):
        return ""
    stripped = _HTML_TAG_RE.sub("", text)
    unescaped = html.unescape(stripped)
    return _WHITESPACE_RE.sub(" ", unescaped).strip()


def ease_to_rating(ease: Any, button_count: int = 4) -> str | None:
    """Map an Anki ease button number (1..4) to a semantic rating name."""
    if isinstance(ease, bool) or not isinstance(ease, int):
        return None
    if ease < 1 or ease > 4:
        return None
    if button_count <= 2:
        return {1: "again", 2: "good", 3: "good", 4: "easy"}[ease]
    if button_count == 3:
        return {1: "again", 2: "good", 3: "easy", 4: "easy"}[ease]
    return {1: "again", 2: "hard", 3: "good", 4: "easy"}[ease]


def _translated_label(rating: str) -> str:
    try:
        from aqt.utils import tr

        lookup = {
            "again": tr.studying_again,
            "hard": tr.studying_hard,
            "good": tr.studying_good,
            "easy": tr.studying_easy,
        }
        fn = lookup.get(rating)
        if fn is not None:
            text = sanitize_label(fn())
            if text:
                return text
    except Exception:
        pass
    return _FALLBACK_LABELS[rating]


def resolve_label(ease: int, rating: str) -> str:
    cached = _button_labels.get(ease)
    if cached:
        return cached
    return _translated_label(rating)


def feedback_js(
    rating: str,
    label: str,
    theme: str = "light",
    interval: str = "",
    duration_ms: int = DEFAULT_DURATION_MS,
) -> str:
    """Build ES5-safe JS that shows/restarts the singleton feedback pill."""
    r = rating if rating in _VALID_RATINGS else "good"
    t = theme if theme in _VALID_THEMES else "light"
    clean_label = sanitize_label(label) or _FALLBACK_LABELS[r]
    clean_interval = sanitize_label(interval)
    dur = max(40, int(duration_ms))
    svg = (
        '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
        'stroke-linejoin="round" aria-hidden="true">'
        + _ICON_PATHS[r]
        + "</svg>"
    )
    return (
        "(function(id,css,rating,theme,label,interval,svg,dur){"
        "var root=document.documentElement;"
        "if(!root)return;"
        "var host=document.getElementById(id);"
        "var shadow,pill,iconEl,labelEl,sepEl,metaEl;"
        "if(!host){"
        "host=document.createElement('div');"
        "host.id=id;"
        "host.setAttribute('role','status');"
        "host.setAttribute('aria-live','polite');"
        "host.setAttribute('aria-atomic','true');"
        "shadow=host.attachShadow?host.attachShadow({mode:'open'}):host;"
        "var st=document.createElement('style');"
        "st.textContent=css;"
        "shadow.appendChild(st);"
        "pill=document.createElement('div');"
        "pill.className='pill';"
        "iconEl=document.createElement('span');"
        "iconEl.className='icon';"
        "labelEl=document.createElement('span');"
        "labelEl.className='label';"
        "sepEl=document.createElement('span');"
        "sepEl.className='sep';"
        "sepEl.textContent='\\u00b7';"
        "metaEl=document.createElement('span');"
        "metaEl.className='meta';"
        "pill.appendChild(iconEl);"
        "pill.appendChild(labelEl);"
        "pill.appendChild(sepEl);"
        "pill.appendChild(metaEl);"
        "shadow.appendChild(pill);"
        "root.appendChild(host);"
        "}else{"
        "shadow=host.shadowRoot||host;"
        "pill=shadow.querySelector('.pill');"
        "iconEl=shadow.querySelector('.icon');"
        "labelEl=shadow.querySelector('.label');"
        "sepEl=shadow.querySelector('.sep');"
        "metaEl=shadow.querySelector('.meta');"
        "}"
        "if(!pill)return;"
        "if(host._kiokuTimer){clearTimeout(host._kiokuTimer);host._kiokuTimer=null;}"
        "var reduced=!!(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches);"
        "var effDur=reduced?Math.min(dur,480):dur;"
        "host.hidden=false;"
        "host.setAttribute('data-rating',rating);"
        "host.setAttribute('data-theme',theme);"
        "iconEl.innerHTML=svg;"
        "labelEl.textContent=label;"
        "if(interval){sepEl.hidden=false;metaEl.hidden=false;metaEl.textContent=interval;}"
        "else{sepEl.hidden=true;metaEl.hidden=true;metaEl.textContent='';}"
        "pill.style.setProperty('--pill-dur',effDur+'ms');"
        "pill.classList.remove('kioku-show');"
        "pill.classList.toggle('kioku-reduced',reduced);"
        "void pill.offsetWidth;"
        "pill.classList.add('kioku-show');"
        "host._kiokuTimer=setTimeout(function(){"
        "host._kiokuTimer=null;"
        "pill.classList.remove('kioku-show');"
        "host.hidden=true;"
        "},effDur);"
        "})("
        + ",".join(
            [
                json.dumps(FEEDBACK_HOST_ID),
                json.dumps(_PILL_SHADOW_CSS),
                json.dumps(r),
                json.dumps(t),
                json.dumps(clean_label),
                json.dumps(clean_interval),
                json.dumps(svg),
                str(dur),
            ]
        )
        + ");"
    )


def _remember_labels(buttons_tuple: Any, reviewer: Any, card: Any) -> Any:
    _button_labels.clear()
    try:
        for item in buttons_tuple:
            if not isinstance(item, (tuple, list)) or len(item) < 2:
                continue
            ease, raw_label = item[0], item[1]
            if isinstance(ease, int) and not isinstance(ease, bool):
                clean = sanitize_label(raw_label)
                if clean:
                    _button_labels[ease] = clean
    except Exception:
        logger.exception("caching answer button labels")
    return buttons_tuple


def _clear_labels(*_args: Any) -> None:
    _button_labels.clear()


def _button_count(mw: Any, card: Any) -> int:
    try:
        return int(mw.col.sched.answerButtons(card))
    except Exception:
        return 4


def _interval_text(mw: Any, reviewer: Any, ease: int) -> str:
    try:
        col = getattr(mw, "col", None)
        if col is None:
            return ""
        conf = getattr(col, "conf", None)
        if isinstance(conf, dict) and not conf.get("estTimes", True):
            return ""
        v3 = getattr(reviewer, "_v3", None)
        states = getattr(v3, "states", None)
        if states is None:
            return ""
        labels = col.sched.describe_next_states(states)
        if 1 <= ease <= len(labels):
            return sanitize_label(labels[ease - 1])
    except Exception:
        return ""
    return ""


def _inject_bottom_stage1(web_content: Any, context: Any) -> None:
    try:
        from aqt.reviewer import ReviewerBottomBar

        if not isinstance(context, ReviewerBottomBar):
            return
    except Exception:
        if type(context).__name__ != "ReviewerBottomBar":
            return
    if "kioku-answer-stage1" not in web_content.head:
        web_content.head += BOTTOM_FEEDBACK_JS


def _on_answer(reviewer: Any, card: Any, ease: Any) -> None:
    import aqt
    from aqt.qt import sip

    from . import screenedges

    mw = getattr(reviewer, "mw", None) or getattr(aqt, "mw", None)
    if mw is None or getattr(mw, "state", None) != "review":
        return
    web = getattr(reviewer, "web", None) or getattr(mw, "web", None)
    if web is None or sip.isdeleted(web):
        return
    rating = ease_to_rating(ease, _button_count(mw, card))
    if rating is None:
        return
    label = resolve_label(ease, rating)
    interval = _interval_text(mw, reviewer, ease)
    pm = getattr(mw, "pm", None)
    theme = screenedges.surface_mode(getattr(pm, "meta", None))
    try:
        web.eval(feedback_js(rating, label, theme=theme, interval=interval))
    except Exception:
        logger.exception("showing answer confirmation pill")


def apply() -> None:
    from aqt import gui_hooks

    gui_hooks.webview_will_set_content.append(_inject_bottom_stage1)
    gui_hooks.reviewer_will_init_answer_buttons.append(_remember_labels)
    gui_hooks.reviewer_did_answer_card.append(_on_answer)
    if hasattr(gui_hooks, "reviewer_did_show_question"):
        gui_hooks.reviewer_did_show_question.append(_clear_labels)
    if hasattr(gui_hooks, "reviewer_will_end"):
        gui_hooks.reviewer_will_end.append(_clear_labels)
