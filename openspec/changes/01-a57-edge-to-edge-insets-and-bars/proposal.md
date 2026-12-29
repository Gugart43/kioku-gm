# Proposal: Edge-to-Edge Insets e Barras no Galaxy A57 5G

## Contexto e Motivação
Com `targetSdk 35` / `compileSdk 36` no Android 16 (One UI 8.5) e Android 17 (One UI 9.0), o modo edge-to-edge é imposto pelo sistema. No Samsung Galaxy A57 5G (punch-hole centralizado Infinity-O, cantos arredondados `19.5:9`, gestos laterais e painel Super AMOLED+), o tratamento atual de cutouts, insets e redimensionamento de barras apresenta lacunas que causam sobreposição de conteúdo, contraste inadequado nos ícones do sistema, barras desalinhadas e travamento na medição de altura.

## Escopo
Esta mudança cobre:
1. Configuração explícita de cutout (`shortEdges` na API 28–29 e `always` na API 30+).
2. Controle edge-to-edge e contraste de ícones em `KiokuActivity.java` sincronizado ao tema AMOLED claro/escuro.
3. Propagação estruturada de `WindowInsetsCompat` (`systemBars | displayCutout | ime | systemGestures`) de Java para C++/JNI e Python.
4. Correções de clamping, coalescência e invalidação de layout em `shared/python/kioku/screenedges.py`.
5. Estabilização da medição e ocultação/exibição de barras em `shared/python/kioku/barsize.py` e `shared/python/kioku/hidebars.py`.

## Requisitos Normativos (RFC-2119)
- O app MUST declarar `windowLayoutInDisplayCutoutMode` como `shortEdges` (API 28–29) e `always` (API 30+) em `android/package/AndroidManifest.xml:52-59` e `android/package/res/values/styles.xml`.
- `KiokuActivity.java:47-83,258-269` MUST chamar explicitamente `WindowCompat.setDecorFitsSystemWindows(getWindow(), false)`, sincronizar contraste de ícones da status bar e navigation bar via `WindowInsetsControllerCompat` conforme o tema AMOLED claro/escuro e validar `getInsetsController() != null` antes do uso.
- `KiokuBridge.java:1020-1026`, `android/src/kioku_android.cpp:184-205` e `android/python/kioku_platform/__init__.py:14-39` SHALL reportar um payload estruturado de `WindowInsetsCompat` contendo `systemBars`, `displayCutout`, `ime` e `systemGestures`.
- `shared/python/kioku/screenedges.py:33,41-48,165-196` MUST:
  - Aplicar clamp `max(keyboard, safe.bottom())` na margem inferior.
  - Coalescer eventos `safeAreaMarginsChanged` via `_schedule()`.
  - Escopar `padding_css` exclusivamente a `self.sides`.
  - Substituir o hack de resize `±1px` em `menuBar` por invalidação de layout.
  - Encadear `bottomWeb.adjustHeightToFit()` após avaliação de JS.
- `shared/python/kioku/barsize.py:39,52-70,103-105` e `shared/python/kioku/hidebars.py:77-93` MUST:
  - Permitir que a barra `top` encolha após estabilização do carregamento (`load settle`).
  - Remover o corte permanente `asked >= 10`.
  - Retentar `check()` nos eventos `load` e `fonts.ready` quando `!window.pycmd`.
  - Proteger chamadas com `not web.isHidden()`.
  - Sincronizar `ScreenEdges.update()` ao exibir ou ocultar barras.

## Não-Objetivos
- Não altera diálogos nem redimensionamento do teclado Samsung (coberto pela mudança `02-a57-samsung-ime-and-dialogs`).
- Não altera `minSdk 28`, `compileSdk 36`, `targetSdk 35`, `QT_DISABLE_SHADER_DISK_CACHE=1`, `webscripts.CUSTOM_ELEMENTS`, `MATURIN_VERSION`, `versionCode`, `ZOOM_JS` ou `resetZoom`.

## Critérios de Aceitação
- Conteúdo renderizado abaixo do Infinity-O e nos cantos arredondados sem recorte de texto ou botões.
- Ícones de status/navigation bar legíveis tanto no tema escuro AMOLED quanto no tema claro.
- Barra superior capaz de reduzir altura após troca de fontes/conteúdo sem ficar presa por `asked >= 10`.
- Zero regressões nos guardrails de `docs/fixes.md`.
