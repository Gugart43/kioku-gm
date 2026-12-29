# Proposal: Ergonomia AMOLED, Preferências Mobile e Gate de CI (Samsung Galaxy A57 5G)

- **Change ID**: `06-a57-ergonomics-prefs-and-ci-gate`
- **Sprint**: Sprint 3 (`Gugart43/kioku-gm`)
- **Alvo de Hardware/OS**: Samsung Galaxy A57 5G (6.7" Super AMOLED+, 1080×2340, 19.5:9, 120Hz, Exynos 1680 + Xclipse 550, Android 16/17, One UI 8.5/9.0)
- **Status**: Proposed

## Contexto e Motivação

Embora a lógica de revisão e sincronização do Kioku funcione em desktop e telas largas, a tela estreita e alongada do Galaxy A57 5G (19.5:9, ~384–411 dp de largura útil em retrato) e o painel Super AMOLED+ expõem gargalos ergonômicos nas telas de preferências e lacunas de validação contínua:

1. **Estreitamento horizontal e acessibilidade visual (`shared/python/kioku/advanced.py:155-185,198,314,348-371,407-424,535-543,735-759`)**:
   - Botões de ação pareados em `QHBoxLayout` disputam largura insuficiente em retrato (`<= 420dp`), truncando rótulos ou empurrando widgets para fora do viewport.
   - Rótulos longos em `QCheckBox` não quebram linha nativamente, gerando corte horizontal.
   - Uso de estilo literal `color: red;` ignora contraste e tema escuro/AMOLED.
   - `SyncServerGroup._on_copy` não deixa claro ao usuário qual URL está sendo copiada quando existem múltiplos endereços disponíveis.
2. **Ausência de preferências móveis dedicadas ao Galaxy A57 5G**:
   - Não há grupo persistido em `mw.pm.meta` para ajustar o offset da zona do polegar inferior (thumb-zone em dp), sobrescrever margens seguras dos gestos laterais do One UI (dp), alternar modo preto verdadeiro AMOLED (`#000000`) ou escolher preset de altura/layout dos botões de resposta.
3. **Lacunas no gate de CI e cobertura de testes (`.github/workflows/android.yml` & `shared/tests/test_addon_windows.py`)**:
   - O workflow Android dispara o build ARM64 completo sem um job rápido prévio (`host-tests`) rodando `shared/tests/run.sh`, desperdiçando tempo de CI em regressões detectáveis no host.
   - Falta verificação explícita dos segredos `KIOKU_KEYSTORE_*` para garantir assinatura estável e atualizações *in-place* no A57 sem perda de dados.
   - `shared/tests/test_addon_windows.py` não parametriza `sys.platform == "android"` com dimensões 19.5:9 (384×842 / 411×892 dp) nem insets laterais de gesto não nulos.
   - Faltam testes automatizados de JS no WebEngine cobrindo `test_hidebars.py` e `test_fullscreen.py`.

## Objetivos

- Refatorar `advanced.py` para manter legibilidade e alvos de toque confortáveis em viewports estreitos (`<= 420dp`), usando cores de erro conscientes do tema e clareza na cópia de múltiplas URLs.
- Introduzir `DisplayGroup` / `MobileLayoutGroup` persistido em `mw.pm.meta` com controles específicos para tela AMOLED 19.5:9 e ergonomia com uma mão.
- Adicionar job `host-tests` no workflow `.github/workflows/android.yml` antes do build ARM64 e validar presença dos segredos `KIOKU_KEYSTORE_*`.
- Expandir cobertura de testes em `test_addon_windows.py`, `test_hidebars.py` e `test_fullscreen.py`.

## Fora de Escopo

- Correções nativas JNI, patch de deadlock Qt/EGL, reset de `_hold` e `AndroidManifest.xml` (tratados em `05-a57-native-resilience-and-gestures`).
- Publicação automática em loja (Google Play) ou geração de novo keystore.
