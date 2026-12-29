# Design: Ergonomia AMOLED, Preferências Mobile e Gate de CI (Samsung Galaxy A57 5G)

- **Change ID**: `06-a57-ergonomics-prefs-and-ci-gate`
- **Requisitos (RFC-2119)**: `MUST`, `MUST NOT`, `SHALL`, `SHOULD`

## 1. Layout Responsivo em `shared/python/kioku/advanced.py`

Escopo: linhas `155-185,198,314,348-371,407-424,535-543,735-759`.

- **Empilhamento vertical em viewports estreitos (`<= 420dp`)**:
  - Os pares de botões de ação atualmente em `QHBoxLayout` **MUST** empilhar verticalmente (`QVBoxLayout` ou `QBoxLayout.Direction.TopToBottom`) quando a largura disponível for `<= 420` dp (ex.: Galaxy A57 em retrato ~384–411 dp). Em larguras maiores (paisagem/tablet/desktop), **MAY** manter disposição horizontal.
- **Quebra de linha em `QCheckBox` longos**:
  - Opções com texto longo **MUST** usar um `QCheckBox` sem texto extenso emparelhado a um `QLabel` irmão com `setWordWrap(True)` (clicável para alternar o checkbox), evitando corte lateral.
- **Cor de erro compatível com tema/AMOLED**:
  - Todas as ocorrências literais de `color: red;` **MUST** ser substituídas por cor semântica consciente do tema atual (ex.: token de tema claro/escuro ou helper compartilhado com contraste WCAG AA >= 4.5:1 sobre `#000000` no modo escuro/AMOLED e sobre fundo claro).
- **Clareza em `SyncServerGroup._on_copy`**:
  - Quando houver múltiplas URLs disponíveis, `_on_copy` **SHALL** deixar explícito no texto/feedback (label, tooltip ou mensagem de confirmação) quais/quantas URLs foram copiadas ou qual foi selecionada.

## 2. Novo `DisplayGroup` / `MobileLayoutGroup` (`advanced.py` -> `mw.pm.meta`)

As preferências móveis **MUST** ser persistidas em `mw.pm.meta` (namespace dedicado, com valores padrão seguros e validação de faixa) e expostas em um novo grupo (`DisplayGroup` / `MobileLayoutGroup`):

| Chave em `mw.pm.meta` | Tipo | Faixa / Opções | Padrão Sugerido | Finalidade |
| --- | --- | --- | --- | --- |
| `kioku_bottom_thumb_offset_dp` | `int` | `0..96` dp | `0` (ou `12`) | Offset inferior para aproximar ações da zona do polegar em 6.7" 19.5:9. |
| `kioku_edge_gesture_margin_dp` | `int` | `0..48` dp | `32` | Override da margem segura esquerda/direita contra o gesto Voltar do One UI. |
| `kioku_amoled_true_black` | `bool` | `true` / `false` | `false` | Força fundo `#000000` no tema escuro para economia e contraste no Super AMOLED+. |
| `kioku_answer_bar_preset` | `str` | `"compact"` / `"comfortable"` / `"tall"` | `"comfortable"` | Preset de altura/layout dos botões de resposta no reviewer. |

- Ao alterar qualquer controle, o grupo **SHALL** gravar imediatamente em `mw.pm.meta` (com clamp nos valores numéricos) e emitir aviso/aplicação ao runtime quando aplicável.
- **Integração**: o valor `kioku_edge_gesture_margin_dp` **SHOULD** alimentar o limiar de borda de `fullscreen.py` definido na mudança `05-a57-native-resilience-and-gestures` (fallback em `32`).

## 3. Gate de CI e Assinatura (`.github/workflows/android.yml`)

- **Job `host-tests`**:
  - **MUST** ser adicionado como job independente e rápido que executa `shared/tests/run.sh`.
  - O job de build ARM64 APK **MUST** declarar `needs: host-tests` para impedir builds caros quando testes de host falharem.
- **Verificação de segredos `KIOKU_KEYSTORE_*`**:
  - Antes de assinar o APK para release/atualização *in-place* no Galaxy A57, o workflow **MUST** validar a presença das variáveis/segredos `KIOKU_KEYSTORE_*` necessários, falhando de forma explícita e informativa quando ausentes (ou distinguindo claramente build debug sem keystore). **MUST NOT** imprimir valores de segredos em log.

## 4. Expansão de Testes (`shared/tests/`)

- **`shared/tests/test_addon_windows.py`**:
  - Parametrizar cenários simulando `sys.platform == "android"` com as resoluções 19.5:9 do A57:
    - Retrato: `384×842` dp e `411×892` dp.
    - Paisagem: `842×384` dp e `892×411` dp.
  - Incluir insets laterais de gesto não nulos (ex.: `left=32, right=32` dp) e verificar que janelas, diálogos e ações cabem sem overflow nem sobreposição às zonas de borda.
- **`test_hidebars.py` e `test_fullscreen.py`**:
  - Adicionar testes WebEngine JS cobrindo:
    - `SWIPE_RIGHT` ignorado em `clientX < 32`, `clientX > innerWidth - 32`, `input[type=range]`, `[draggable]` e `canvas`.
    - `hidebars.py` mantendo barras inalteradas ao clicar em `[role=link]`, `details`, `canvas`, `[tabindex]:not([tabindex="-1"])`, `.cloze` e eventos com `defaultPrevented === true`.
