"""PHONE_CSS picks the deck list and the top bar with :has(), which
WebViews before Chrome 105 don't know (Android 11's built-in WebView 87):
each such rule comes again with classes that VIEWPORT sets there
(kioku.webscripts)."""

from __future__ import annotations

import re

from kioku import webscripts


def test_every_has_rule_has_a_class_twin() -> None:
    css = webscripts.PHONE_CSS
    assert "$" not in css
    has_rules = re.findall(r"[^{}]*:has\([^{}]*\{[^}]*\}", css)
    assert has_rules
    for rule in has_rules:
        body = rule[rule.index("{"):]
        twins = [r for r in re.findall(r"[^{}]*\{[^}]*\}", css)
                 if r[r.index("{"):] == body and ":has(" not in r]
        assert twins, rule


def test_viewport_sets_the_classes() -> None:
    for selector in webscripts._MARKED.values():
        for name in re.findall(r"\.(kioku-[\w-]+)", selector):
            assert f'"{name}"' in webscripts.VIEWPORT, name


def test_medical_cards_and_touch_targets_are_scoped() -> None:
    css = webscripts.PHONE_CSS
    assert "#qa img:not(dialog img):not([data-ambr-zoom]):not([data-ambr-zoom] img)" in css
    assert "body.card .cloze" in css
    assert "#qa table:not(table table)" in css
    assert 'mjx-container[display="true"]' in css
    assert "@media (max-width: 583px)" in css
    assert "#middle table, #middle table tbody { display: block; width: 100%; }" in css
    assert "#middle table td > button[data-ease]" in css
    assert "#middle table td > #ansbut" in css
    assert "justify-content: center;" in css
    assert ".header > .toolbar .hitem { padding-left: 6px; padding-right: 6px; gap: 4px; border-radius: 8px; }" in css
    assert ".header .hitem:hover, .header .hitem:focus { border-color: transparent; }" in css
    assert "html body.fancy .header > .toolbar .hitem:hover" in css
    assert "#outer > #header { display: block;" in css
    assert "#outer > #header td { display: flex;" in css
    assert "#ansbut, [data-ease] { min-height: 48px;" in css
    assert "#middle #ansbut { min-width: 240px; }" in css
    assert '#middle button[data-ease="1"]' in css
    assert 'html.night-mode #middle button[data-ease="3"]' in css
    assert "font-variant-numeric: tabular-nums;" in css


def test_answer_feedback_button_css_preserves_geometry() -> None:
    css = webscripts.PHONE_CSS
    assert "#middle button[data-ease].kioku-ease-dim { opacity: 0.45;" in css
    assert "#middle button[data-ease].kioku-ease-chosen {" in css
    assert "transform: scale(0.96);" in css
    assert "prefers-reduced-motion: reduce" in css
    assert "scale(1." not in css


def test_modern_translucent_scrollbars_with_contrast_and_fallback() -> None:
    css = webscripts.PHONE_CSS
    assert "scrollbar-width: thin;" in css
    assert "scrollbar-color: var(--kioku-sb-thumb) transparent;" in css
    assert "@media (prefers-contrast: more)" in css
    assert "@supports not (scrollbar-color: auto)" in css
    assert "body:not(.isMac)::-webkit-scrollbar" in css
    assert "width: 3px; height: 3px; background: transparent;" in css
    assert "dialog::backdrop { background: rgba(28, 25, 23, 0.30); backdrop-filter: blur(10px);" in css
    assert "backdrop-filter: blur(12px) saturate(1.06);" in css
    assert "font-size: 12.5px; font-weight: 600; font-variant-numeric: tabular-nums;" in css
