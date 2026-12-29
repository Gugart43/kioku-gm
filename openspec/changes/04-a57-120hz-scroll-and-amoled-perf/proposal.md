# Proposta: Fluidez 120Hz/240Hz, Zero Flash AMOLED e Desempenho WebView (Galaxy A57 5G)

- **Change ID**: `04-a57-120hz-scroll-and-amoled-perf`
- **Sprint**: Sprint 2 (`Gugart43/kioku-gm`)
- **Dispositivo-alvo**: Samsung Galaxy A57 5G (6.7" Super AMOLED+ 1080x2340, 120Hz adaptativo / 8.33 ms/frame, amostragem de toque 240Hz / 4.17 ms, Android 16/17, One UI 8.5/9.0)
- **Status**: Proposed

## Contexto e Problema

A inspeção técnica identificou gargalos de fluidez, latência de toque, flashes brancos em tela Super AMOLED+ e trabalho redundante de DOM/redraw:

1. **Pacing travado em 60Hz e heurística de toque não calibrada**: `shared/python/kioku/touchscroll.py:41,109-122,163,250-251` fixa `FrameRates.Fps60`, usa `SLOP = 10` com checagem de Chebyshev sem escala de DPI, não calibra `DecelerationFactor` / `DragVelocitySmoothingFactor` para amostragem de 240Hz (4.17 ms) e não trava o domínio de relógio de `_time()` por gesto.
2. **Atraso artificial e leak potencial no overlay WebView**: `android/python/kioku_platform/webview.py:65-136,307-313` (`_FollowHost`, `WebView.close`) usa atraso fixo de `300/1000 ms` ao encolher o container e não limpa completamente `_container`/`_host` em `close()`.
3. **Flash branco pré-paint em tema escuro/AMOLED**: `shared/python/kioku/webengine.py:574,220,250-254` e `shared/python/kioku/webscripts.py:321-336` (`NIGHT_PAGE`) não garantem inicialização imediata de `QWebEnginePage._background` e do WebView nativo a partir do tema escuro/AMOLED ativo antes do primeiro frame, nem definem `color-scheme: dark` + fundo escuro em `NIGHT_PAGE`.
4. **Custo excessivo de DOM e exposição de debug**: `shared/python/kioku/webscripts.py:289-313` (`CUSTOM_ELEMENTS`) varre `querySelectorAll("*")` em toda mutação; `fitCharts()` (`webscripts.py:533-610`) possui checagem frágil para unidades não-`px`; e `KiokuBridge.java:998` precisa manter `setWebContentsDebuggingEnabled` protegido por flag de debug.
5. **Redraws redundantes no Reviewer**: `shared/python/kioku/reviewredraw.py:42-86` não filtra `_Watcher.eventFilter` apenas para janelas `OWN_MARGINS` com coalescing, chama `refresh_if_needed()` mesmo quando `_refresh_needed is None`, dispara `op_executed` fora de `ApplicationActive` e não garante idempotência de `apply()`.

## Requisitos (RFC-2119)

- **REQ-01 (Touch Scroll 120Hz/240Hz)**: `touchscroll.py` **MUST** remover `FrameRates.Fps60` em favor de `FrameRates.Standard` ou pacing ciente da taxa de atualização da tela (120Hz), **MUST** usar slop euclidiano escalado por DPI (`~8 dp`) com transição zero-jump para drag, **SHALL** calibrar `DecelerationFactor` e `DragVelocitySmoothingFactor` para amostragem de 240Hz (4.17 ms) e **MUST** fixar (latch) o domínio de relógio de `_time()` por gesto.
- **REQ-02 (Sincronismo de `_FollowHost` e Limpeza em `close()`)**: `_FollowHost` **MUST** substituir os atrasos fixos de `300/1000 ms` por posicionamento sincronizado a frame, e `WebView.close()` **MUST** limpar `_container` e `_host`.
- **REQ-03 (Zero Flash Branco AMOLED)**: `QWebEnginePage._background` e o fundo nativo do WebView **MUST** ser inicializados com a cor do tema escuro/AMOLED ativo antes do primeiro paint; `NIGHT_PAGE` **MUST** definir `color-scheme: dark` e fundo escuro.
- **REQ-04 (Eficiência de `CUSTOM_ELEMENTS`, `fitCharts` e Segurança)**: `adopt()` **MUST** ser restrito ao container de edição ativo, substituindo `querySelectorAll("*")` por `WeakSet`/varredura de nós adicionados. `fitCharts()` **MUST** corrigir a validação de unidades não-`px`. `setWebContentsDebuggingEnabled` em `KiokuBridge.java:998` **MUST** ser habilitado apenas atrás de flag de debug.
- **REQ-05 (Coalescing e Idempotência em `reviewredraw.py`)**: `_Watcher.eventFilter` **MUST** filtrar para janelas `OWN_MARGINS` com coalescing via `_pending`, **MUST** ignorar `refresh_if_needed()` quando `_refresh_needed is None`, **MUST** proteger `op_executed` com `ApplicationActive` e **MUST** tornar `apply()` idempotente.
- **REQ-06 (Orçamento de Frame)**: O perfilamento em dispositivo real via `adb shell dumpsys gfxinfo` **SHALL** atingir `<= 8.33 ms/frame` para sustentação de 120Hz.

## Fora de Escopo

- Regras responsivas de `PHONE_CSS`, alvos de toque `48px` e layout PT-BR de `[data-ease]` (cobertos em `03-a57-medical-cards-and-touch-targets`).
- Mudanças de protocolo na ponte Java além da flag de debug em `KiokuBridge.java:998`.

## Riscos e Mitigações

| Risco | Impacto | Mitigação |
| --- | --- | --- |
| Inércia excessiva ou curta em 240Hz vs 60Hz | Médio | Parametrizar `Finger` em `test_touchscroll.py` para passos de `4 ms` (240Hz) e `16 ms` (60Hz). |
| Perda de eventos de mutação ao escopar `adopt()` | Baixo | Escopar apenas ao container de edição ativo e rastrear nós já processados com `WeakSet`. |
| Mudanças de `QWebEnginePage._background` afetarem tema claro | Baixo | Derivar a cor diretamente do tema ativo em tempo de inicialização. |
