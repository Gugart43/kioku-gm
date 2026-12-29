# Design: IME Samsung e Diálogos no Galaxy A57 5G

## Fluxo de Cálculo e Coalescência de IME
```text
KiokuBridge.java:1020-1026 (ime insets)
  ├─ android/python/kioku_platform/webview.py:295-297 (coordena keyboardInsets / visualViewport)
  └─ shared/python/kioku/windows.py
       ├─ keyboardRectangleChanged (coalescido :779-781)
       ├─ _keyboard_rect() (:528-531, w.screen() DPR)
       ├─ _above_keyboard() (:542, largura ou bottom-docked >= avail.bottom() - 24)
       ├─ _keyboard_shrunk() / _confirm() (:470-479,771-774,994-1011, guard _keyboard_rect() is not None)
       └─ _keyboard_room() / _layout() (:573-585,931 -> QScrollArea + QDialogButtonBox fixo)
```

## Decisões de Design

### 1. Corpo Rolável e Rodapé Fixo em Diálogos
- **Arquivo**: `shared/python/kioku/windows.py:573-585,931` (`_keyboard_room`, `_layout`).
- **Decisão**: Quando a altura necessária exceder o espaço livre acima de `keyboard_overlap(w) + safe_area.bottom()`, envolver apenas o corpo do diálogo em `QScrollArea` (com redimensionamento fluido do widget interno) e manter `QDialogButtonBox` fora da área de rolagem, fixado imediatamente acima da área segura + teclado.

### 2. `_keyboard_rect()` com DPR Correto
- **Arquivo**: `shared/python/kioku/windows.py:528-531`.
- **Decisão**: Obter o DPR diretamente de `w.screen()` (fallback seguro apenas se `w.screen()` for `None`). Validar se o retângulo recebido está em coordenadas físicas ou lógicas antes de converter, evitando subdimensionamento (`2.625×`/`3.0×`) ou deslocamento fora da tela.

### 3. Detecção de Teclado Uma Mão Samsung
- **Arquivo**: `shared/python/kioku/windows.py:542` (`_above_keyboard`).
- **Decisão**: Expandir a heurística para aceitar o teclado como ancorado na base quando `kbd.bottom() >= avail.bottom() - 24`, além da condição existente `width >= 0.9 * avail`.
- **Racional**: No modo uma mão da One UI, o teclado ocupa ~70–80% da largura e é deslocado lateralmente, falhando no critério de largura mas mantendo a borda inferior encostada em `avail.bottom()`.

### 4. Prevenção de Congelamento em Split-Screen
- **Arquivo**: `shared/python/kioku/windows.py:470-479,771-774,994-1011` (`_keyboard_shrunk`, `_confirm`).
- **Decisão**: Em `_keyboard_shrunk` e `_confirm`, cruzar a redução de altura da janela com `_keyboard_rect() is not None`. Sem retângulo de IME ativo, a redução é tratada como redimensionamento de Split-Screen/multi-janela e MUST NOT acionar espera/congelamento de `1000ms`.

### 5. Ajuste de Filhos, Message Boxes, Scroll e Coalescência
- **Arquivo**: `shared/python/kioku/windows.py:252-291,388-412,637-645,779-781,970-986`.
- **Decisões**:
  - `_center` (`:637-645`): limitar centralização ao retângulo disponível acima do teclado e dentro das margens seguras.
  - `_fit_children` e `_fit_message_box` (`:252-291,970-986`): recalcular altura máxima respeitando o espaço reduzido pelo IME e evitar corte horizontal em larguras `384–411 dp`.
  - `_scroll_pages` (`:388-412`): chamar `ensureWidgetVisible` no controle focado após layout/abertura do IME.
  - `keyboardRectangleChanged` (`:779-781`): coalescer eventos consecutivos durante animações `120Hz` para evitar múltiplos passes de layout por quadro.

### 6. Coordenação `keyboardInsets` / `visualViewport` na API 35/36+
- **Arquivos**: `android/python/kioku_platform/webview.py:295-297`, `KiokuBridge.java:1020-1026`.
- **Decisão**: Em API 35/36+, usar os insets estruturados de `ime` vindos de `KiokuBridge.java` como fonte única ou reconciliada com `visualViewport` no WebView, impedindo tanto dupla compensação vertical quanto área oculta sob o teclado.

## Riscos e Mitigações
- **Inconsistência lógico/físico em multi-monitor ou DPR fracionário (`2.625`)**: Cobrir explicitamente ambos os DPRs (`2.625` e `3.0`) em `shared/tests/test_keyboard_resize.py`.
- **Foco perdido ao envolver conteúdo em `QScrollArea`**: Preservar cadeia de foco e chamar `ensureWidgetVisible` em `_scroll_pages`.
