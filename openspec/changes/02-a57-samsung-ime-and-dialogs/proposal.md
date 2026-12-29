# Proposal: IME Samsung e Diálogos no Galaxy A57 5G

## Contexto e Motivação
No Samsung Galaxy A57 5G (Android 16 One UI 8.5 / Android 17 One UI 9.0, `targetSdk 35` / `compileSdk 36`), o teclado Samsung apresenta comportamentos específicos: modo uma mão (one-handed, mais estreito que `0.9 * avail`), DPR variável (`2.625–3.0`), uso em Split-Screen (painel superior) e animações de `keyboardInsets` / `visualViewport`. O código atual em `shared/python/kioku/windows.py` e `android/python/kioku_platform/webview.py` pode cortar botões de diálogo, ignorar o teclado uma mão ou congelar o painel superior em Split-Screen por 1000ms.

## Escopo
1. Layout rolável para diálogos com rodapé `QDialogButtonBox` fixado acima de `keyboard_overlap(w) + safe_area.bottom()`.
2. Cálculo DPR-correto de `_keyboard_rect`, detecção de teclado uma mão e proteção contra falso positivo em Split-Screen.
3. Coalescência de `keyboardRectangleChanged`, centralização e ajuste seguro de diálogos/message boxes/scroll pages.
4. Coordenação entre `keyboardInsets` e `visualViewport` na camada WebView API 35/36+.
5. Ampliação dos testes em `shared/tests/test_keyboard_resize.py` e `shared/tests/app/suite.py`.

## Requisitos Normativos (RFC-2119)
- `shared/python/kioku/windows.py:573-585,931` (`_keyboard_room`, `_layout`) MUST envolver corpos de diálogo que transbordem em `QScrollArea`, mantendo `QDialogButtonBox` fixado acima de `keyboard_overlap(w) + safe_area.bottom()`.
- `windows.py:528-531` (`_keyboard_rect`) MUST usar o DPR de `w.screen()` e validar consistência entre coordenadas lógicas e físicas.
- `windows.py:542` (`_above_keyboard`) MUST reconhecer teclado Samsung uma mão ancorado na base (`kbd.bottom() >= avail.bottom() - 24`), e não apenas teclados com `width >= 0.9 * avail`.
- `windows.py:470-479,771-774,994-1011` (`_keyboard_shrunk`, `_confirm`) MUST cruzar com `_keyboard_rect() is not None` para que o painel superior em Split-Screen nunca congele por `1000ms`.
- `windows.py:637-645` (`_center`), `windows.py:252-291,970-986` (`_fit_children`, `_fit_message_box`), `windows.py:388-412` (`_scroll_pages` + `ensureWidgetVisible`) e `windows.py:779-781` MUST respeitar a área visível acima do teclado e coalescer rajadas de `keyboardRectangleChanged`.
- `android/python/kioku_platform/webview.py:295-297` e `KiokuBridge.java:1020-1026` SHALL coordenar `keyboardInsets` e `visualViewport` em API 35/36+ para evitar deslocamento duplicado ou omissão de rolagem em campos editáveis.

## Não-Objetivos
- Não modifica políticas de cutout ou contraste da barra de status (cobertas por `01-a57-edge-to-edge-insets-and-bars`).
- Não altera guardrails de `docs/fixes.md` (`QT_DISABLE_SHADER_DISK_CACHE=1`, `webscripts.CUSTOM_ELEMENTS`, `ZOOM_JS`, `resetZoom`, SDK levels).

## Critérios de Aceitação
- `QDialogButtonBox` sempre visível e clicável acima do teclado + área segura inferior.
- Teclado Samsung uma mão detectado corretamente tanto à esquerda quanto à direita.
- Zero congelamento de `1000ms` ao confirmar/redimensionar no painel superior em Split-Screen.
- Testes unitários passando com DPR `2.625` e `3.0`, modo uma mão e Split-Screen.
