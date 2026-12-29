# Design Técnico: Adaptação de Cartões Médicos e Alvos de Toque (Galaxy A57 5G)

- **Change ID**: `03-a57-medical-cards-and-touch-targets`

## Arquitetura e Mudanças por Arquivo

### 1. CSS Responsivo e Alvos de Toque — `shared/python/kioku/webscripts.py:437-478` (`PHONE_CSS`)

- **Escopo estendido (`@media (max-width: 600px)`)**:
  - **MUST** adicionar regras para Reviewer, Overview, Stats e Editor além de `.decktd` e `.tippy-popper`.
  - Imagens clínicas/anatômicas: `img { max-width: 100%; height: auto; }` para impedir overflow horizontal em capturas de alta resolução.
  - Tabelas clínicas extensas: envoltório/elemento com `overflow-x: auto;` e comportamento de rolagem lateral sem empurrar o viewport global.
  - Fórmulas MathJax: `<anki-mathjax>` e `mjx-container` **MUST** receber `overflow-x: auto; max-width: 100%;` para equações longas de farmacologia/fisiologia.
  - Editor: barra de ferramentas **MUST** suportar wrapping ou rolagem horizontal (`overflow-x: auto`) evitando botões inacessíveis em 384–411 dp.
- **Alvos de toque Material 3 (`@media (pointer: coarse)`)**:
  - `.hitem`, `#outer > #header button`, `#ansbut` e `[data-ease]` **MUST** definir `min-height: 48px;`.
- **Refatoração de `[data-ease]` (`@media (max-width: 420px)`)**:
  - Container e itens de avaliação **MUST** aplicar:
    ```css
    display: flex;
    flex: 1 1 0;
    min-width: 0;
    gap: 4px;
    ```
  - Os rótulos localizados em PT-BR (`Novamente`, `Difícil`, `Bom`, `Fácil`) **MUST** permanecer legíveis sem corte horizontal nem quebra indesejada em larguras lógicas de `384 dp` e `411 dp`, inclusive sob zoom de `130%`.

### 2. Viewport Inicial e Largura Lógica — `shared/python/kioku/webscripts.py:637-679` (`ZOOM_JS`) e `android/python/kioku_platform/webview.py:183-194,259-268`

- **Injeção precoce de viewport**:
  - O viewport escalado **MUST** ser injetado em `AT_DOCUMENT_START` (ou dentro de `with_viewport()` em `webview.py`) antes do primeiro layout de conteúdo médico.
- **Largura lógica autoritativa do host**:
  - Em vez de confiar cegamente em `window.outerWidth`, o host Python/Android **MUST** passar explicitamente a largura lógica do widget WebView ao script `ZOOM_JS`.
  - Caso `window.outerWidth <= 0` ocorra em algum caminho de inicialização ou teste headless, `ZOOM_JS` **MUST** recair para o fallback da largura lógica fornecida pelo host.
- **Normalização `setTextZoom(100)`**:
  - O time **SHALL** avaliar a chamada `setTextZoom(100)` no `WebSettings` nativo para evitar dupla ampliação (font-scale do Android + zoom interno do app), validando compatibilidade com zoom explícito de 130% dentro de `ZOOM_JS`.

### 3. Docks e Splitters — `shared/python/kioku/maindocks.py:34,161-168` e `shared/python/kioku/mainsplit.py:20,96-102`

- **`maindocks.py`**:
  - A altura do alvo de toque de expandir/recolher **MUST** ser elevada de `28 dp` para `>= 36–44 dp`, preservando alinhamento visual e área clicável confortável no uso com uma mão na tela de 6.7".
- **`mainsplit.py`**:
  - `MainSplit.min_widths` **MUST** usar o widget como chave (evitando colisões e estados órfãos após recriação de abas/painéis).
  - Ao registrar um widget em `MainSplit.min_widths`, o código **MUST** conectar o sinal `destroyed` para remover a entrada automaticamente.
  - Eventos de redimensionamento em rajada **SHALL** passar por coalescing antes de recalcular larguras mínimas e redistribuir o splitter.

## Estratégia de Testes e Verificação

- `test_phone_css.py`: verificar presença e escopo das regras de `<= 600px`, `<= 420px`, `@media (pointer: coarse)` (`min-height: 48px`), `img`, `overflow-x: auto` em tabelas/`<anki-mathjax>`/`mjx-container`, Editor toolbar e flex layout de `[data-ease]`.
- `test_barsize.py`: cobrir larguras `295`, `310`, `384` e `411` com rótulos PT-BR (`Novamente`, `Difícil`, `Bom`, `Fácil`), garantindo ausência de clipping e quebra de linha sob 100% e 130% de zoom.
- `test_page_zoom.py`: validar cálculo de escala para larguras `384`, `411` e `880`, incluindo cenário explícito com `outerWidth=0` acionando fallback do host.
- `test_type_answer.py`: garantir que as mudanças de `PHONE_CSS` e viewport não regridem o campo de resposta digitada no Reviewer.
