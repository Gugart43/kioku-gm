# Projeto: `Gugart43/kioku-gm`

## Visão Geral
O `Gugart43/kioku-gm` é um cliente móvel multiplataforma (foco em Android) construído sobre **Qt 6.11**, **PyQt6**, **Android WebView** e ponte **JNI/C++**, voltado à revisão de flashcards compatível com recursos Anki (incluindo `<anki-mathjax>`). Este documento define a linha de base de hardware/SO alvo, arquitetura, convenções OpenSpec e guardrails contra regressões de upstream.

## Baseline de Hardware e Sistema (Samsung Galaxy A57 5G)
- **Tela**: 6.7" Super AMOLED+, `1080x2340` (`19.5:9`), `~385 ppi`, largura lógica `384–411 dp` (DPR típico `2.625–3.0`).
- **Taxa de atualização e toque**: `60–120Hz` adaptativo, `240Hz` touch sampling.
- **Recortes e geometria**: punch-hole centralizado Infinity-O e cantos arredondados físicos (`displayCutout` + `systemGestures` nas bordas).
- **Sistema operacional**: Android 16 (One UI 8.5) e compatibilidade com Android 17 (One UI 9.0).
- **SoC / GPU**: Exynos 1680 + Xclipse 550.

## Stack Técnica
- **Runtime / UI Nativa**: Qt 6.11 + PyQt6 (`shared/python/kioku/`).
- **Camada Web**: Android WebView (incluindo WebView 157+) com scripts injetados (`android/python/kioku_platform/webview.py`).
- **Ponte Android / JNI / C++**:
  - `android/package/AndroidManifest.xml` e `android/package/res/values/styles.xml`
  - `KiokuActivity.java` e `KiokuBridge.java`
  - `android/src/kioku_android.cpp`
  - `android/python/kioku_platform/__init__.py`
- **Testes**: `pytest` (`shared/tests/`) e suíte de app (`shared/tests/app/suite.py`).

## Convenções OpenSpec
- Cada mudança reside em `openspec/changes/<NN>-<slug>/` com três arquivos obrigatórios:
  1. `proposal.md` — contexto, problema, escopo e critérios de aceitação.
  2. `design.md` — decisões de arquitetura, contratos de dados e riscos/mitigações.
  3. `tasks.md` — lista verificável (`- [ ]`) com comandos exatos de validação.
- Requisitos normativos MUST utilizar palavras-chave RFC-2119 (`MUST`, `MUST NOT`, `SHALL`, `SHOULD`, `MAY`).
- Identificadores técnicos, símbolos, nomes de arquivos e flags de build permanecem em inglês.

## Upstream Regression Guardrails (`docs/fixes.md`)
Qualquer proposta ou patch neste repositório MUST preservar os seguintes invariantes validados em `docs/fixes.md`:

1. **SDK Levels**: `minSdk 28` / `compileSdk 36` / `targetSdk 35` MUST NOT ser alterados sem validação explícita de edge-to-edge, IME e WebView.
2. **Cache de Shaders Qt**: `QT_DISABLE_SHADER_DISK_CACHE=1` MUST permanecer ativo para evitar falhas/artefatos gráficos em GPUs móveis (incluindo Xclipse 550).
3. **Custom Elements em WebView 157+**: `webscripts.CUSTOM_ELEMENTS` MUST continuar habilitado para garantir o registro e renderização de `<anki-mathjax>`.
4. **Build Rust/Python**: O pin `MATURIN_VERSION` MUST ser preservado para reprodutibilidade de empacotamento.
5. **Versionamento Android**: `versionCode` MUST continuar derivado de epoch-hours (monotônico entre builds).
6. **Zoom em WebView**: `ZOOM_JS` MUST continuar aplicando largura explícita em pixels (evitando colapso/overflow de layout).
7. **Medição de Barras**: `barsize.py` MUST manter `ResizeObserver` como mecanismo reativo de medição (apenas refinando limites/retry, sem removê-lo).
8. **Transições de Estado**: `resetZoom` MUST continuar sendo invocado nas transições de estado relevantes da interface.

## Requisitos Gerais de Verificação
- Alterações em código Python compartilhado SHALL ser cobertas por testes unitários em `shared/tests/` executados via `pytest`.
- Alterações de comportamento Android (insets, IME, barras) MUST incluir validação no Galaxy A57 5G (API 35/36) e atualização da suíte `shared/tests/app/suite.py`.
