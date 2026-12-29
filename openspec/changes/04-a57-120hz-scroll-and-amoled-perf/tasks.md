# Tarefas: Fluidez 120Hz/240Hz, Zero Flash AMOLED e Desempenho WebView (Galaxy A57 5G)

- **Change ID**: `04-a57-120hz-scroll-and-amoled-perf`

## 1. Touch Scroll 120Hz e Amostragem 240Hz
- [ ] **1.1** Em `shared/python/kioku/touchscroll.py:41,109-122,163,250-251`, remover `FrameRates.Fps60` hardcoded e usar `FrameRates.Standard` / pacing ciente da taxa de atualização da tela (120Hz).
- [ ] **1.2** Substituir a verificação fixa `SLOP = 10` (Chebyshev) por slop euclidiano escalado por DPI (`~8 dp`) com transição zero-jump para drag.
- [ ] **1.3** Calibrar `DecelerationFactor` e `DragVelocitySmoothingFactor` para amostragem de toque de `240Hz` (`4.17 ms`).
- [ ] **1.4** Fazer latch do domínio de relógio de `_time()` por gesto.

## 2. Sincronismo e Limpeza de WebView no Android
- [ ] **2.1** Em `android/python/kioku_platform/webview.py:65-136` (`_FollowHost`), substituir o atraso hardcoded de `300/1000 ms` por posicionamento sincronizado a frame.
- [ ] **2.2** Em `android/python/kioku_platform/webview.py:307-313` (`WebView.close`), garantir limpeza de `_container` e `_host`.

## 3. Tema Escuro / Zero Flash Branco AMOLED
- [ ] **3.1** Em `shared/python/kioku/webengine.py:574,220,250-254`, inicializar `QWebEnginePage._background` e o fundo nativo do WebView a partir do tema escuro/AMOLED ativo antes do primeiro paint.
- [ ] **3.2** Em `shared/python/kioku/webscripts.py:321-336` (`NIGHT_PAGE`), definir `color-scheme: dark` e cor de fundo escura.

## 4. Desempenho DOM, Gráficos e Debug Flag
- [ ] **4.1** Em `shared/python/kioku/webscripts.py:289-313` (`CUSTOM_ELEMENTS`), escopar `adopt()` ao container de edição ativo e substituir `querySelectorAll("*")` por `WeakSet` + varredura de nós adicionados.
- [ ] **4.2** Em `shared/python/kioku/webscripts.py:533-610` (`fitShadowTables`, `fitCharts`), corrigir a checagem de unidades não-`px` em `fitCharts()`.
- [ ] **4.3** Em `KiokuBridge.java:998`, restringir `setWebContentsDebuggingEnabled` a flag de debug.

## 5. Redraws do Reviewer
- [ ] **5.1** Em `shared/python/kioku/reviewredraw.py:42-86`, filtrar `_Watcher.eventFilter` para janelas `OWN_MARGINS` com coalescing via `_pending`.
- [ ] **5.2** Ignorar `refresh_if_needed()` quando `_refresh_needed is None`.
- [ ] **5.3** Proteger `op_executed` com `ApplicationActive`.
- [ ] **5.4** Tornar `apply()` idempotente.

## 6. Testes e Perfilamento
- [ ] **6.1** Parametrizar `Finger` em `shared/tests/test_touchscroll.py` para passos de `4 ms` (`240Hz`) e `16 ms` (`60Hz`).
- [ ] **6.2** Atualizar `shared/tests/test_review_redraw.py` cobrindo filtro `OWN_MARGINS`, `_pending`, `_refresh_needed is None`, `ApplicationActive` e idempotência de `apply()`.
- [ ] **6.3** Executar testes unitários:
  ```bash
  pytest -q shared/tests/test_touchscroll.py shared/tests/test_review_redraw.py
  ```
- [ ] **6.4** Perfilar frames no Galaxy A57 5G visando `<= 8.33 ms/frame`:
  ```bash
  adb shell dumpsys gfxinfo io.ankidesk.kioku framestats
  ```
