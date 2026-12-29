# Design: Resiliência Nativa JNI/Qt e Conflitos de Gestos (Samsung Galaxy A57 5G)

- **Change ID**: `05-a57-native-resilience-and-gestures`
- **Requisitos (RFC-2119)**: `MUST`, `MUST NOT`, `SHALL`, `SHOULD`

## 1. Patch de Contenção na UI Thread (`android/patches/qtforandroid-ui-thread-deadlock.patch:79-99`)

- `eglSurface()` **MUST NOT** invocar `qFatal` em contenção transitória (>1 s) causada por acessibilidade, IME ou overlay do One UI. Ao atingir o limite de espera, **SHALL** registrar aviso (`qWarning`) com contagem de tentativas e duração em ms e retornar `nullptr` de forma segura (ou degradar o frame sem abortar o processo).
- `answerUiThread()` **SHALL** usar guarda de reentrância `thread_local bool inAnswerUiThread` (com RAII guard para reset em qualquer saída) para impedir deadlock/recursão acidental.
- Quando `tries > 50`, o patch **SHALL** emitir log diagnóstico contendo `tries` e a duração acumulada da contenção em milissegundos (ex.: `elapsed_ms`), preservando rastreabilidade em `logcat`.

## 2. Ponte JNI Segura (`android/src/kioku_android.cpp:35-38,62-96,114-128,139-162`)

- **Cache de `native_answer_ui`**:
  - O lookup do método/símbolo `native_answer_ui` **MUST NOT** fazer cache permanente de `nullptr`. Apenas ponteiros válidos **SHALL** ser armazenados; em caso de falha transitória, tentativas subsequentes **MUST** reexecutar a resolução.
- **Liberação de referências globais (`release_view_handle`)**:
  - O módulo **SHALL** exportar `release_view_handle(jobject view)` (ou assinatura compatível com o chamador Python/Java) invocando `env->DeleteGlobalRef(...)` quando o handle não for nulo.
  - O ciclo de vida de destruição da view **MUST** chamar `release_view_handle` para evitar exaustão da tabela de JNI global refs no Android.
- **Cancelamento em timeout (`native_request`)**:
  - Cada estrutura/contexto de `native_request` **SHALL** conter `std::atomic<bool> cancelled{false}`.
  - Ao expirar o timeout, o chamador **MUST** executar `cancelled.store(true, std::memory_order_release)`.
  - O worker/callback na thread alvo **MUST** verificar `cancelled.load(std::memory_order_acquire)` antes de aplicar efeitos colaterais ou sinalizar resultado.
- **Codificação Unicode non-BMP**:
  - Substituir `NewStringUTF` por `QJniObject::fromString(QString::fromUtf8(...))` (UTF-16), garantindo fidelidade para emojis, símbolos médicos/matemáticos e caracteres fora do BMP.
- **Verificação de exceções JNI em `py_call`**:
  - Após invocações JNI críticas em `py_call`, o código **MUST** checar `env->ExceptionCheck()`. Caso verdadeiro, **SHALL** registrar a exceção e limpar com `env->ExceptionClear()` antes de retornar.

## 3. Gestos Fullscreen e Ocultação de Barras (`shared/python/kioku/fullscreen.py:36-68,96` & `hidebars.py:27-47`)

- **`fullscreen.py`**:
  - O detector de `SWIPE_RIGHT` **MUST** ignorar eventos iniciados na zona reservada de gesto Voltar do Android: `clientX < 32` ou `clientX > window.innerWidth - 32` (em px CSS). O limiar **SHOULD** aceitar override dinâmico caso a preferência de margem segura de borda seja fornecida pelo módulo `06-a57-ergonomics-prefs-and-ci-gate`.
  - O handler de swipe **MUST** abortar quando `e.target.closest('input[type="range"], [draggable="true"], [draggable=""], canvas')` for verdadeiro ou quando `e.defaultPrevented` estiver ativo.
- **`hidebars.py`**:
  - O seletor `ACTIVE` **MUST** ser expandido para incluir `[role=link]`, `details`, `canvas`, `[tabindex]:not([tabindex="-1"])` e `.cloze`, evitando que toques nesses elementos ocultem ou exibam as barras de navegação.
  - O listener de clique/toque **MUST** respeitar `if (e.defaultPrevented) return;` antes de alternar a visibilidade das barras.

## 4. Touch Scroll e Alvos de Toque (`shared/python/kioku/touchscroll.py:44,128,138-139,194-210,268-272`)

- **Reset determinístico de `_hold`**:
  - O event filter **MUST** cancelar/resetar `_hold` nos eventos `QEvent::UngrabMouse`, `QEvent::FocusOut`, `QEvent::WindowDeactivate`, `QEvent::Close` e `QEvent::TouchCancel`.
- **Bloqueio em duplo clique**:
  - Em `QEvent::MouseButtonDblClick`, o filtro **MUST NOT** chamar `_hold.start()`, evitando disparo fantasma de long-press após duplo toque.
- **Altura mínima de linha (`ROW_HEIGHT`)**:
  - `ROW_HEIGHT` **SHALL** ser elevado de `34` para um valor entre `44` e `48` dp (padrão recomendado: `46` ou `48` dp), garantindo ergonomia em listas de Browser, Add-ons e barra lateral na tela de 6.7" do Galaxy A57 5G.

## 5. Patches Qt e Manifesto Android (`shared/python/kioku/patches.py:147,157-174,538` & `AndroidManifest.xml:51`)

- **`_fit_tooltip`**:
  - Antes de acessar propriedades do widget/tooltip, **MUST** validar `not sip.isdeleted(widget)`.
  - O posicionamento vertical (`y`) **MUST** ser limitado (clamped) dentro de `screen.availableGeometry()` considerando `height()` do tooltip, evitando corte atrás da status bar, gesture pill ou teclado IME.
- **`menu.setToolTipsVisible` em Android**:
  - Em dispositivos exclusivamente touch (`sys.platform == "android"`), **MUST NOT** habilitar `menu.setToolTipsVisible(True)`.
- **`_get_save_file`**:
  - A comparação de extensão **MUST** ser case-insensitive (`path.lower().endswith(ext.lower())`), impedindo duplicação como `.APKG.apkg`.
- **`AndroidManifest.xml:51`**:
  - Declarar `android:resizeableActivity="true"` na activity principal para compatibilidade com split-screen e janelas flexíveis do One UI 8.5/9.0.
  - Documentar e estruturar a migração para `OnBackInvokedCallback` (predictive back do Android 16/17) antes da elevação para `targetSdk 36`.
