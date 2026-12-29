# Tasks: Ergonomia AMOLED, Preferências Mobile e Gate de CI (Samsung Galaxy A57 5G)

- **Change ID**: `06-a57-ergonomics-prefs-and-ci-gate`

## Checklist de Implementação

- [ ] **1. Ergonomia de `shared/python/kioku/advanced.py:155-185,198,314,348-371,407-424,535-543,735-759`**
  - [ ] Empilhar verticalmente botões de ação pareados em `QHBoxLayout` quando a largura do viewport for `<= 420dp`.
  - [ ] Substituir rótulos longos em `QCheckBox` por `QLabel` irmão com `wordWrap` e clique encaminhado.
  - [ ] Substituir ocorrências de `color: red;` por cor de erro consciente do tema (legível em fundo `#000000` e claro).
  - [ ] Esclarecer comportamento e feedback de cópia multi-URL em `SyncServerGroup._on_copy`.

- [ ] **2. Novo `DisplayGroup` / `MobileLayoutGroup` em `advanced.py`**
  - [ ] Adicionar controle de offset da zona do polegar inferior (`dp`), persistido em `mw.pm.meta`.
  - [ ] Adicionar controle de override da margem segura lateral de gestos One UI (`dp`), persistido em `mw.pm.meta`.
  - [ ] Adicionar toggle de preto verdadeiro AMOLED (`#000000`), persistido em `mw.pm.meta`.
  - [ ] Adicionar preset de altura/layout dos botões de resposta, persistido em `mw.pm.meta`.
  - [ ] Garantir validação/clamp de faixa e defaults seguros quando chaves ainda não existirem em `mw.pm.meta`.

- [ ] **3. Pipeline CI e Assinatura (`.github/workflows/android.yml`)**
  - [ ] Adicionar job `host-tests` executando `shared/tests/run.sh`.
  - [ ] Configurar `needs: host-tests` no job de build ARM64 APK.
  - [ ] Adicionar etapa de verificação dos segredos `KIOKU_KEYSTORE_*` (sem vazar valores nos logs) para garantir updates *in-place* no Galaxy A57.

- [ ] **4. Cobertura de Testes (`shared/tests/`)**
  - [ ] Parametrizar `shared/tests/test_addon_windows.py` para `sys.platform == "android"` em `384×842` / `411×892` dp (retrato e paisagem) com insets laterais de gesto não nulos.
  - [ ] Adicionar testes WebEngine JS em `shared/tests/test_hidebars.py` validando seletor `ACTIVE` expandido e `e.defaultPrevented`.
  - [ ] Adicionar testes WebEngine JS em `shared/tests/test_fullscreen.py` validando exclusão das zonas de borda (`< 32px` / `> innerWidth - 32px`) e controles `input[type=range]`, `[draggable]`, `canvas`.

## Comandos de Verificação

- [ ] Executar suíte completa de testes no host:
  ```bash
  bash shared/tests/run.sh
  ```
- [ ] Verificar ausência de `color: red;` residual em `advanced.py`:
  ```bash
  rg -n "color:\s*red" shared/python/kioku/advanced.py
  ```
- [ ] Executar testes direcionados (janelas, hidebars e fullscreen):
  ```bash
  pytest -q shared/tests/test_addon_windows.py shared/tests/test_hidebars.py shared/tests/test_fullscreen.py
  ```
