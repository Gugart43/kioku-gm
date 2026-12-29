# Tarefas: Adaptação de Cartões Médicos e Alvos de Toque (Galaxy A57 5G)

- **Change ID**: `03-a57-medical-cards-and-touch-targets`

## 1. CSS Responsivo e Alvos de Toque (`PHONE_CSS`)
- [ ] **1.1** Em `shared/python/kioku/webscripts.py:437-478`, estender `PHONE_CSS` (`<= 600px`) além de `.decktd`/`.tippy-popper` para cobrir Reviewer, Overview, Stats e Editor.
- [ ] **1.2** Adicionar contenção de imagens (`img { max-width: 100%; height: auto; }`) e `overflow-x: auto` para tabelas largas e `<anki-mathjax>` / `mjx-container`.
- [ ] **1.3** Configurar wrapping ou rolagem horizontal na barra de ferramentas do Editor em `<= 600px`.
- [ ] **1.4** Sob `@media (pointer: coarse)`, impor `min-height: 48px` em `.hitem`, `#outer > #header button`, `#ansbut` e `[data-ease]` (`webscripts.py:459-478`).
- [ ] **1.5** Refatorar `[data-ease]` em `<= 420px` para `display: flex; flex: 1 1 0; min-width: 0; gap: 4px;` validando rótulos PT-BR (`Novamente`, `Difícil`, `Bom`, `Fácil`) em `384–411 dp` e zoom de `130%`.

## 2. Viewport e Largura Lógica (`ZOOM_JS` + Android WebView)
- [ ] **2.1** Em `android/python/kioku_platform/webview.py:183-194,259-268`, injetar o viewport escalado em `AT_DOCUMENT_START` (ou dentro de `with_viewport()`).
- [ ] **2.2** Em `shared/python/kioku/webscripts.py:637-679` (`ZOOM_JS`) e `webview.py`, passar a largura lógica do widget host em vez de confiar apenas em `window.outerWidth`, mantendo fallback seguro quando `outerWidth <= 0`.
- [ ] **2.3** Avaliar e documentar a normalização `setTextZoom(100)` no WebView Android em conjunto com o zoom interno de `130%`.

## 3. Docks e Splitters
- [ ] **3.1** Em `shared/python/kioku/maindocks.py:34,161-168`, aumentar a altura do alvo de toque de expandir/recolher de `28 dp` para `>= 36–44 dp`.
- [ ] **3.2** Em `shared/python/kioku/mainsplit.py:20,96-102`, indexar `MainSplit.min_widths` por widget, registrar limpeza no sinal `destroyed` e adicionar coalescing para eventos de redimensionamento.

## 4. Testes e Verificação
- [ ] **4.1** Expandir `shared/tests/test_phone_css.py` para cobrir Reviewer, Overview, Stats, Editor, MathJax, imagens, `pointer: coarse` (`48px`) e `[data-ease]` em `<= 420px`.
- [ ] **4.2** Expandir `shared/tests/test_barsize.py` com larguras `295`, `310`, `384`, `411` e rótulos PT-BR (`Novamente`, `Difícil`, `Bom`, `Fácil`).
- [ ] **4.3** Expandir `shared/tests/test_page_zoom.py` com cenários `384`, `411`, `880` e `outerWidth=0`.
- [ ] **4.4** Executar `shared/tests/test_type_answer.py` para validar ausência de regressões no modo de resposta digitada.
- [ ] **4.5** Executar suíte de verificação:
  ```bash
  pytest -q shared/tests/test_phone_css.py shared/tests/test_barsize.py shared/tests/test_page_zoom.py shared/tests/test_type_answer.py
  ```
