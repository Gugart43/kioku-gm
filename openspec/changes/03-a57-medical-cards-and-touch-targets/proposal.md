# Proposta: Adaptação de Cartões Médicos e Alvos de Toque (Galaxy A57 5G)

- **Change ID**: `03-a57-medical-cards-and-touch-targets`
- **Sprint**: Sprint 2 (`Gugart43/kioku-gm`)
- **Dispositivo-alvo**: Samsung Galaxy A57 5G (6.7" Super AMOLED+ 1080x2340, 19.5:9, ~384–411 dp de largura lógica, Android 16/17, One UI 8.5/9.0)
- **Status**: Proposed

## Contexto e Problema

No uso real de flashcards médicos (Cloze, MathJax e tabelas clínicas extensas) em telas estreitas de ~384–411 dp com interface localizada em PT-BR, o Kioku apresenta quatro limitações verificadas:

1. **`PHONE_CSS` restrito ao Deck Browser/Tooltip**: em `shared/python/kioku/webscripts.py:437-478`, as regras responsivas cobrem apenas `.decktd` e `.tippy-popper`, deixando Reviewer, Overview, Stats e Editor sujeitos a overflow horizontal e corte de imagens clínicas, tabelas largas e expressões `<anki-mathjax>`/`mjx-container`.
2. **Alvos de toque e rótulos PT-BR subdimensionados**: em `shared/python/kioku/webscripts.py:459-478`, controles críticos de navegação e avaliação não impõem `min-height: 48px` (Material 3) sob `@media (pointer: coarse)`, e os botões `[data-ease]` em `<= 420px` podem truncar ou quebrar linha nos rótulos PT-BR (`Novamente`, `Difícil`, `Bom`, `Fácil`) em 384–411 dp ou zoom de 130%.
3. **Race condition de viewport e `outerWidth` não confiável no WebView Android**: em `shared/python/kioku/webscripts.py:637-679` (`ZOOM_JS`) e `android/python/kioku_platform/webview.py:183-194,259-268`, o cálculo de escala depende de `window.outerWidth` (que pode ser `<= 0` no carregamento inicial no Android WebView) e o viewport escalado não é injetado no estágio inicial (`AT_DOCUMENT_START` / `with_viewport()`).
4. **Docks e splitters com ergonomia/ciclo de vida frágeis**: em `shared/python/kioku/maindocks.py:34,161-168`, o alvo de toque de expandir/recolher tem apenas `28 dp`, e em `shared/python/kioku/mainsplit.py:20,96-102`, `MainSplit.min_widths` carece de chaveamento seguro por widget com limpeza em `destroyed` e coalescing de eventos de redimensionamento.

## Requisitos (RFC-2119)

- **REQ-01 (Responsividade de Conteúdo Médico)**: `PHONE_CSS` **MUST** estender regras responsivas (`<= 600px`) para Reviewer, Overview, Stats e Editor, incluindo contenção de imagens e rolagem horizontal controlada para tabelas largas, MathJax e barra de ferramentas do Editor.
- **REQ-02 (Alvos de Toque Material 3)**: Sob `@media (pointer: coarse)`, os controles `.hitem`, `#outer > #header button`, `#ansbut` e `[data-ease]` **MUST** respeitar `min-height: 48px`.
- **REQ-03 (Layout PT-BR da Barra de Avaliação)**: Em `<= 420px`, os botões `[data-ease]` **MUST** usar layout flexível (`display: flex; flex: 1 1 0; min-width: 0; gap: 4px;`) sem truncamento ou quebra indevida para rótulos PT-BR em 384–411 dp e até 130% de zoom.
- **REQ-04 (Viewport e Escala no Android WebView)**: O aplicativo **MUST** injetar o viewport escalado em `AT_DOCUMENT_START` (ou dentro de `with_viewport()`), **MUST** fornecer a largura lógica do widget host como fonte primária (com fallback seguro quando `window.outerWidth <= 0`), e **SHALL** avaliar/normalizar `setTextZoom(100)`.
- **REQ-05 (Ergonomia de Docks e Limpeza de `MainSplit`)**: Os botões de expandir/recolher em `maindocks.py` **MUST** possuir altura de alvo de toque entre `>= 36 dp` e `44 dp`. `MainSplit.min_widths` **MUST** ser indexado por widget, **MUST** limpar entradas no sinal `destroyed` e **SHALL** aplicar coalescing em redimensionamentos consecutivos.

## Fora de Escopo

- Otimizações de cadência 120Hz, amostragem de toque 240Hz, anti-flash AMOLED e observadores DOM (cobertos em `04-a57-120hz-scroll-and-amoled-perf`).
- Alterações no modelo de dados de cartões ou agendamento FSRS/SM-2.

## Riscos e Mitigações

| Risco | Impacto | Mitigação |
| --- | --- | --- |
| Quebra de layout em tablets/landscape (`> 600px`) | Médio | Isolar regras em `@media (max-width: 600px)` e `(max-width: 420px)` e validar largura `880` em `test_page_zoom.py`. |
| `setTextZoom(100)` reduzir acessibilidade para usuários com fonte grande do sistema | Médio | Avaliar interação com `ZOOM_JS` e documentar comportamento com escala explícita do app em vez de forçar remoção sem teste de zoom 130%. |
| Retenção de referências em `MainSplit.min_widths` | Baixo | Conectar limpeza determinística ao sinal `destroyed` do widget. |
