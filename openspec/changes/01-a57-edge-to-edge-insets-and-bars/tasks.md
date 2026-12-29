# Tasks: Edge-to-Edge Insets e Barras no Galaxy A57 5G

## 1. Configuração Android e Contraste Edge-to-Edge
- [ ] Atualizar `android/package/AndroidManifest.xml:52-59` e `android/package/res/values/styles.xml` (com qualifier API 30+ se necessário) para usar `windowLayoutInDisplayCutoutMode=shortEdges` em API 28–29 e `always` em API 30+.
- [ ] Em `KiokuActivity.java:47-83,258-269`, adicionar `WindowCompat.setDecorFitsSystemWindows(getWindow(), false)` explícito.
- [ ] Em `KiokuActivity.java`, sincronizar contraste de status/navigation bar via `WindowInsetsControllerCompat` com o tema AMOLED escuro/claro, incluindo null-check em `getInsetsController()`.

## 2. Ponte Estruturada `WindowInsetsCompat`
- [ ] Atualizar `KiokuBridge.java:1020-1026` para capturar `WindowInsetsCompat` com `systemBars | displayCutout | ime | systemGestures` e emitir payload estruturado.
- [ ] Atualizar `android/src/kioku_android.cpp:184-205` para encaminhar os campos estruturados de insets via JNI para Python preservando compatibilidade retroativa.
- [ ] Atualizar `android/python/kioku_platform/__init__.py:14-39` para parsear e expor o contrato estruturado de insets.

## 3. `ScreenEdges`, `barsize.py` e `hidebars.py`
- [ ] Em `shared/python/kioku/screenedges.py:33,41-48,165-196`, implementar clamp `max(keyboard, safe.bottom())`.
- [ ] Coalescer `safeAreaMarginsChanged` através de `_schedule()` em `screenedges.py`.
- [ ] Escopar `padding_css` exclusivamente a `self.sides` em `screenedges.py`.
- [ ] Substituir o hack de resize `±1px` em `menuBar` por invalidação de layout em `screenedges.py`.
- [ ] Encadear `bottomWeb.adjustHeightToFit()` após a avaliação JS em `screenedges.py`.
- [ ] Em `shared/python/kioku/barsize.py:39,52-70,103-105`, manter `ResizeObserver`, permitir encolhimento da barra `top` após `load settle`, remover cutoff permanente `asked >= 10`, adicionar retry de `check()` em `load`/`fonts.ready` quando `!window.pycmd` e adicionar guard `not web.isHidden()`.
- [ ] Em `shared/python/kioku/hidebars.py:77-93`, garantir `ScreenEdges.update()` ao mostrar ou ocultar barras.

## 4. Guardrails e Verificação
- [ ] Confirmar que `docs/fixes.md` permanece respeitado (`minSdk 28`, `compileSdk 36`, `targetSdk 35`, `QT_DISABLE_SHADER_DISK_CACHE=1`, `webscripts.CUSTOM_ELEMENTS`, `MATURIN_VERSION`, `versionCode` epoch-hours, `ZOOM_JS` pixel width, `ResizeObserver`, `resetZoom`).
- [ ] Executar testes unitários relevantes:
  ```bash
  pytest shared/tests/test_screenedges.py shared/tests/test_barsize.py shared/tests/test_hidebars.py
  ```
- [ ] Validar em build Android (`compileSdk 36`, `targetSdk 35`) no Galaxy A57 5G:
  - Retrato e paisagem (Infinity-O centralizado e cantos arredondados sem recorte).
  - Alternância de tema escuro/claro AMOLED (ícones legíveis em status/nav bar).
  - Gestos de navegação e barra `top`/`bottom` após recarga de fontes e alternância de visibilidade.
