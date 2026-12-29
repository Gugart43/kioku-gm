# Tasks: Resiliência Nativa JNI/Qt e Conflitos de Gestos (Samsung Galaxy A57 5G)

- **Change ID**: `05-a57-native-resilience-and-gestures`

## Checklist de Implementação

- [ ] **1. Contenção de UI Thread (`android/patches/qtforandroid-ui-thread-deadlock.patch:79-99`)**
  - [ ] Substituir `qFatal` em `eglSurface()` por log `qWarning` + retorno seguro quando a espera ultrapassar 1 s.
  - [ ] Adicionar guarda RAII `thread_local bool` em `answerUiThread()` para evitar reentrância.
  - [ ] Registrar duração de contenção (`elapsed_ms`) quando `tries > 50`.
  - [ ] Verificar que o patch aplica de forma limpa na árvore Qt alvo (`git apply --check`).

- [ ] **2. Resiliência JNI (`android/src/kioku_android.cpp:35-38,62-96,114-128,139-162`)**
  - [ ] Corrigir cache de `native_answer_ui` para nunca armazenar `nullptr` permanentemente.
  - [ ] Implementar e exportar `release_view_handle` executando `DeleteGlobalRef` com checagem de nulidade.
  - [ ] Adicionar `std::atomic<bool> cancelled{false}` em `native_request` e sinalizar/checar em timeout.
  - [ ] Substituir `NewStringUTF` por `QJniObject::fromString` (UTF-16) para suportar emojis e caracteres non-BMP.
  - [ ] Adicionar checagem `ExceptionCheck()` + log + `ExceptionClear()` em `py_call`.

- [ ] **3. Gestos Fullscreen e Hidebars (`shared/python/kioku/fullscreen.py:36-68,96` & `hidebars.py:27-47`)**
  - [ ] Excluir `clientX < 32` e `clientX > innerWidth - 32` do reconhecimento de `SWIPE_RIGHT` em `fullscreen.py`.
  - [ ] Ignorar `SWIPE_RIGHT` em `input[type=range]`, `[draggable]` e `canvas`, além de `e.defaultPrevented`.
  - [ ] Expandir seletor `ACTIVE` em `hidebars.py` com `[role=link]`, `details`, `canvas`, `[tabindex]:not([tabindex="-1"])` e `.cloze`.
  - [ ] Honrar `e.defaultPrevented` em `hidebars.py`.

- [ ] **4. Touch Scroll e Ergonomia de Lista (`shared/python/kioku/touchscroll.py:44,128,138-139,194-210,268-272`)**
  - [ ] Resetar `_hold` em `UngrabMouse`, `FocusOut`, `WindowDeactivate`, `Close` e `TouchCancel`.
  - [ ] Ignorar `_hold.start()` em `MouseButtonDblClick`.
  - [ ] Elevar `ROW_HEIGHT` de `34` para `>= 44–48` dp nas listas de Browser, Add-ons e barra lateral.

- [ ] **5. Patches Qt e Manifesto (`shared/python/kioku/patches.py:147,157-174,538` & `AndroidManifest.xml:51`)**
  - [ ] Fazer clamp vertical de `_fit_tooltip` em `availableGeometry()` e adicionar guarda `sip.isdeleted`.
  - [ ] Desabilitar `menu.setToolTipsVisible(True)` em Android (touch-only).
  - [ ] Corrigir `_get_save_file` para verificação de extensão case-insensitive.
  - [ ] Declarar `android:resizeableActivity="true"` em `AndroidManifest.xml:51`.
  - [ ] Registrar plano de migração `OnBackInvokedCallback` pré-`targetSdk 36`.

## Comandos de Verificação

- [ ] Validar aplicação do patch Qt:
  ```bash
  git apply --check android/patches/qtforandroid-ui-thread-deadlock.patch
  ```
- [ ] Executar suíte de testes host/Python (incluindo regressões de `touchscroll`, `patches`, `fullscreen` e `hidebars`):
  ```bash
  bash shared/tests/run.sh
  ```
- [ ] Inspecionar referências residuais a `NewStringUTF` e `qFatal` nos arquivos alterados:
  ```bash
  rg -n "NewStringUTF" android/src/kioku_android.cpp
  rg -n "qFatal" android/patches/qtforandroid-ui-thread-deadlock.patch
  ```
- [ ] Confirmar atributos no manifesto:
  ```bash
  rg -n "resizeableActivity|enableOnBackInvokedCallback" android/ -g "AndroidManifest.xml"
  ```
- [ ] Validar em dispositivo real (Galaxy A57 5G / One UI 8.5+) após build ARM64:
  - Testar gesto Voltar nas bordas esquerda/direita (`< 32px` e `> innerWidth - 32px`) sem disparar `SWIPE_RIGHT`.
  - Testar abertura/fechamento de IME e TalkBack/acessibilidade sem abort `qFatal`.
  - Testar colagem/exibição de emojis non-BMP via ponte JNI.
  - Testar abertura/fechamento repetido de views e monitorar ausência de crescimento de global refs no `logcat`.
