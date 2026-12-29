# Design Técnico: Fluidez 120Hz/240Hz, Zero Flash AMOLED e Desempenho WebView (Galaxy A57 5G)

- **Change ID**: `04-a57-120hz-scroll-and-amoled-perf`

## Arquitetura e Mudanças por Arquivo

### 1. Motor de Touch Scroll 120Hz/240Hz — `shared/python/kioku/touchscroll.py:41,109-122,163,250-251`

- **Pacing de animação**: remover o `FrameRates.Fps60` hardcoded e usar `FrameRates.Standard` / pacing guiado pela taxa de atualização da tela, evitando engasgos de cadência (jank) em `120Hz` (`8.33 ms/frame`).
- **Threshold de drag (slop)**: substituir a verificação fixa `SLOP = 10` em distância de Chebyshev por distância euclidiana escalada por DPI (`~8 dp`), aplicando handoff zero-jump no instante em que o limiar é cruzado.
- **Calibração para 240Hz (`4.17 ms`)**: ajustar `DecelerationFactor` e `DragVelocitySmoothingFactor` para amostragem de toque a cada ~`4.17 ms` sem degradar a resposta em dispositivos de `60Hz` (`16 ms`).
- **Consistência temporal**: fixar (latch) o domínio de relógio de `_time()` no início de cada gesto para evitar saltos de velocidade/delta quando há alternância de clock.

### 2. Overlay Nativo `_FollowHost` e Ciclo de Vida — `android/python/kioku_platform/webview.py:65-136,307-313`

- **Posicionamento sincronizado a frame**: remover os atrasos fixos de `300 ms` / `1000 ms` usados ao encolher o container em `_FollowHost`, substituindo-os por atualização sincronizada ao frame.
- **Encerramento limpo**: em `WebView.close()`, garantir limpeza explícita das referências `_container` e `_host` para evitar vazamento de widgets/views nativas durante trocas frequentes de tela.

### 3. Eliminação de Flash Branco AMOLED — `shared/python/kioku/webengine.py:574,220,250-254` e `shared/python/kioku/webscripts.py:321-336` (`NIGHT_PAGE`)

- **Pré-paint nativo/Qt**: inicializar `QWebEnginePage._background` e o fundo nativo do Android WebView com a cor correspondente ao tema escuro/AMOLED ativo *antes* do primeiro paint.
- **`NIGHT_PAGE`**: adicionar `color-scheme: dark` e fundo escuro explícito para alinhar scrollbars, canvas inicial e elementos padrão do motor Blink em modo noturno/AMOLED.

### 4. Otimização de Observadores DOM, Gráficos e Flag de Debug — `shared/python/kioku/webscripts.py:289-313,533-610` e `KiokuBridge.java:998`

- **`CUSTOM_ELEMENTS` (`webscripts.py:289-313`)**:
  - Escopar `adopt()` ao container de edição ativo.
  - Substituir a varredura global `querySelectorAll("*")` por `WeakSet` + inspeção incremental apenas dos nós adicionados na mutação.
- **`fitShadowTables` / `fitCharts` (`webscripts.py:533-610`)**:
  - Corrigir a verificação de unidades não-`px` em `fitCharts()` para evitar cálculos incorretos de dimensão ou layout thrashing.
- **Segurança (`KiokuBridge.java:998`)**:
  - Condicionar `setWebContentsDebuggingEnabled` a flag explícita de debug.

### 5. Redraws do Reviewer — `shared/python/kioku/reviewredraw.py:42-86`

- Filtrar `_Watcher.eventFilter` apenas para janelas contidas em `OWN_MARGINS`.
- Aplicar coalescing de redesenhos usando a flag `_pending`.
- Ignorar `refresh_if_needed()` quando `_refresh_needed is None`.
- Proteger o tratamento de `op_executed` verificando estado `ApplicationActive`.
- Tornar `apply()` idempotente (chamadas repetidas não duplicam filtros de evento nem estado).

## Estratégia de Testes e Perfilamento

- **`test_touchscroll.py`**: parametrizar `Finger` para passos de `4 ms` (`240Hz`) e `16 ms` (`60Hz`), verificando slop euclidiano DPI-scaled, zero-jump handoff, desaceleração e latching de `_time()`.
- **`test_review_redraw.py`**: cobrir filtro `OWN_MARGINS`, coalescing via `_pending`, no-op quando `_refresh_needed is None`, guarda `ApplicationActive` e idempotência de `apply()`.
- **Perfilamento no Galaxy A57 5G**: coletar frame times via `adb shell dumpsys gfxinfo` durante rolagem contínua e transição de cartões médicos com meta de `<= 8.33 ms/frame`.
