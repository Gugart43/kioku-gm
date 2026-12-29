# Design: Edge-to-Edge Insets e Barras no Galaxy A57 5G

## Arquitetura de Propagação de Insets
```text
WindowInsetsCompat (Android)
  └─ KiokuBridge.java:1020-1026 (systemBars | displayCutout | ime | systemGestures)
       └─ android/src/kioku_android.cpp:184-205 (JNI -> struct/payload unificado)
            └─ android/python/kioku_platform/__init__.py:14-39 (Python API)
                 └─ shared/python/kioku/screenedges.py (coalesced _schedule() -> layout/CSS)
```

## Decisões de Design por Componente

### 1. Cutout e Estilo de Janela
- **Arquivos**: `android/package/AndroidManifest.xml:52-59`, `android/package/res/values/styles.xml`.
- **Decisão**: Manter `windowLayoutInDisplayCutoutMode` em `shortEdges` para API 28–29 (`values/styles.xml`) e definir `always` para API 30+ (qualifier `values-v30/styles.xml` consistente com o manifesto), atendendo ao recorte Infinity-O e aos cantos arredondados do A57 em modo retrato e paisagem.

### 2. Janela Edge-to-Edge e Contraste de Ícones
- **Arquivo**: `KiokuActivity.java:47-83,258-269`.
- **Decisão**: Invocar explicitamente `WindowCompat.setDecorFitsSystemWindows(getWindow(), false)` durante inicialização da janela. Ao criar/atualizar tema (dark/light AMOLED), obter `WindowInsetsControllerCompat` via `WindowCompat.getInsetsController(getWindow(), getWindow().getDecorView())`, executar **null-check** obrigatório e atualizar `setAppearanceLightStatusBars(...)` e `setAppearanceLightNavigationBars(...)`.
- **Racional**: Em API 35/36 e One UI 8.5/9.0, janelas decoradas fora de ordem ou sem null-check podem gerar `NullPointerException` ou ícones escuros sobre fundo OLED preto.

### 3. Contrato Estruturado `WindowInsetsCompat`
- **Arquivos**: `KiokuBridge.java:1020-1026`, `android/src/kioku_android.cpp:184-205`, `android/python/kioku_platform/__init__.py:14-39`.
- **Decisão**: Consolidar a leitura de `WindowInsetsCompat` usando as máscaras:
  - `WindowInsetsCompat.Type.systemBars()`
  - `WindowInsetsCompat.Type.displayCutout()`
  - `WindowInsetsCompat.Type.ime()`
  - `WindowInsetsCompat.Type.systemGestures()`
- O payload JNI MUST expor cada categoria separadamente (em pixels físicos e/ou com metadado de densidade), mantendo compatibilidade com consumidores existentes que leem `safeArea` agregado.
- `kioku_platform/__init__.py` SHALL normalizar e expor o dicionário/tupla estruturada para `screenedges.py` e para o módulo de IME (`02-a57-samsung-ime-and-dialogs`).

### 4. `ScreenEdges`: Clamping, Coalescência e Invalidação
- **Arquivo**: `shared/python/kioku/screenedges.py:33,41-48,165-196`.
- **Decisões**:
  - **Bottom clamp**: Calcular margem inferior como `max(keyboard, safe.bottom())` para impedir tanto dupla soma quanto colapso sob barra de gestos quando o teclado fecha.
  - **Coalescência**: Direcionar `safeAreaMarginsChanged` para `_schedule()` em vez de recalcular imediatamente em rajadas de eventos (animação 120Hz de IME/gestos).
  - **Escopo CSS**: Aplicar `padding_css` apenas aos lados declarados em `self.sides`, evitando vazamento de padding em WebViews secundários.
  - **Invalidação de layout**: Remover o hack `menuBar` `±1px` e substituí-lo por invalidação explícita de layout (`invalidate()` / `activate()`), eliminando flicker de 1px em 120Hz.
  - **Ajuste encadeado**: Chamar `bottomWeb.adjustHeightToFit()` encadeado após a conclusão da avaliação de JS para garantir que o height reflita o `padding_css` já aplicado.

### 5. `barsize.py` e `hidebars.py`: Medição Confiável
- **Arquivos**: `shared/python/kioku/barsize.py:39,52-70,103-105`, `shared/python/kioku/hidebars.py:77-93`.
- **Decisões**:
  - **Manter `ResizeObserver`** (guardrail de `docs/fixes.md`).
  - **Encolhimento da barra `top`**: Permitir redução de altura da barra `top` após a estabilização inicial do carregamento (`load settle`), evitando travamento na altura inicial superdimensionada.
  - **Remoção de cutoff permanente**: Remover a trava definitiva `asked >= 10` e substituí-la por retry orientado a eventos (`load`, `fonts.ready`) quando `!window.pycmd`.
  - **Guard de visibilidade**: Executar operações de medição/ajuste somente quando `not web.isHidden()`.
  - **Sincronização com `ScreenEdges`**: Invocar `ScreenEdges.update()` em toda transição de exibir/ocultar barras em `hidebars.py`.

## Riscos e Mitigações
- **Loop de resize na barra `top`**: Mitigar permitindo shrink somente após `load settle` e comparando contra tolerância mínima antes de aplicar nova altura.
- **Overhead de callbacks em 120Hz**: Mitigar via `_schedule()` coalescido em `screenedges.py`.
- **Regressão em WebView 157+**: Não modificar `webscripts.CUSTOM_ELEMENTS`, `ZOOM_JS` ou `resetZoom`.
