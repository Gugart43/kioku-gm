# Tasks: IME Samsung e Diálogos no Galaxy A57 5G

## 1. Layout e Geometria de Diálogos em `shared/python/kioku/windows.py`
- [ ] Em `windows.py:573-585,931` (`_keyboard_room`, `_layout`), envolver corpos de diálogo que transbordem em `QScrollArea`, mantendo `QDialogButtonBox` fixado acima de `keyboard_overlap(w) + safe_area.bottom()`.
- [ ] Em `windows.py:528-531` (`_keyboard_rect`), usar o DPR de `w.screen()` e validar coordenadas lógicas vs físicas.
- [ ] Em `windows.py:542` (`_above_keyboard`), reconhecer teclado Samsung uma mão (`kbd.bottom() >= avail.bottom() - 24`) além de `width >= 0.9 * avail`.
- [ ] Em `windows.py:470-479,771-774,994-1011` (`_keyboard_shrunk`, `_confirm`), cruzar com `_keyboard_rect() is not None` para eliminar o congelamento de `1000ms` no painel superior de Split-Screen.
- [ ] Revisar `windows.py:637-645` (`_center`), `windows.py:252-291,970-986` (`_fit_children`, `_fit_message_box`) e `windows.py:388-412` (`_scroll_pages` + `ensureWidgetVisible`).
- [ ] Coalescer rajadas de `keyboardRectangleChanged` em `windows.py:779-781`.

## 2. Coordenação WebView / Ponte Android API 35/36+
- [ ] Atualizar `android/python/kioku_platform/webview.py:295-297` em conjunto com `KiokuBridge.java:1020-1026` para coordenar `keyboardInsets` e `visualViewport` na API 35/36+.

## 3. Testes e Verificação
- [ ] Estender `shared/tests/test_keyboard_resize.py` cobrindo:
  - DPR Android `2.625` e `3.0`.
  - Teclado Samsung uma mão (`kbd.bottom() >= avail.bottom() - 24`, largura `< 0.9 * avail`).
  - Split-Screen painel superior (`_keyboard_rect() is None`, sem espera de `1000ms`).
- [ ] Atualizar `shared/tests/app/suite.py:2187-2230` (`t_keyboard_window_size`) com branch específico para API 35/36+.
- [ ] Executar testes unitários:
  ```bash
  pytest shared/tests/test_keyboard_resize.py
  ```
- [ ] Executar suíte de app (alvo Android API 35/36+ / Galaxy A57 5G) validando `t_keyboard_window_size`:
  ```bash
  python3 -I shared/tools/apptest.py android --only main-window-keyboard,main-keyboard-bar,keyboard-window-size
  ```
