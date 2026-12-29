# Proposal: Resiliência Nativa JNI/Qt e Conflitos de Gestos (Samsung Galaxy A57 5G)

- **Change ID**: `05-a57-native-resilience-and-gestures`
- **Sprint**: Sprint 3 (`Gugart43/kioku-gm`)
- **Alvo de Hardware/OS**: Samsung Galaxy A57 5G (6.7" Super AMOLED+, 1080×2340, 19.5:9, 120Hz, Exynos 1680 + Xclipse 550, Android 16/17, One UI 8.5/9.0)
- **Status**: Proposed

## Contexto e Motivação

Auditoria estática e revisão dos patches Android/Qt e módulos Python de entrada revelaram falhas de resiliência em camadas críticas (thread de UI do Qt/EGL, ponte JNI e captura de gestos touch/back) que afetam diretamente a estabilidade e a usabilidade no Galaxy A57 5G sob One UI 8.5/9.0:

1. **Abort fatal em contenção transitória de UI (`android/patches/qtforandroid-ui-thread-deadlock.patch:79-99`)**: `eglSurface()` executa `qFatal` quando a espera excede 1 s (`tries > 100`), derrubando o processo durante bloqueios transitórios de acessibilidade, teclado virtual (IME) ou overlay do One UI. Além disso, `answerUiThread()` carece de guarda de reentrância thread-local e não registra a duração da contenção quando `tries > 50`.
2. **Vazamentos e riscos de segurança JNI (`android/src/kioku_android.cpp:35-38,62-96,114-128,139-162`)**:
   - `native_answer_ui` armazena `nullptr` permanentemente em cache caso a resolução inicial falhe.
   - Ausência de `release_view_handle` (`DeleteGlobalRef`) gera vazamento contínuo de referências globais JNI ao recriar views.
   - `native_request` não propaga cancelamento (`std::atomic<bool> cancelled`) após timeout, permitindo execução tardia/estado inconsistente.
   - Uso de `NewStringUTF` (Modified UTF-8) em vez de `QJniObject::fromString` (UTF-16) corrompe emojis e caracteres non-BMP (suplementares).
   - `py_call` não verifica/limpa exceções JNI pendentes antes de retornar ao runtime nativo/Python.
3. **Conflito com gestos de borda do sistema e elementos interativos (`shared/python/kioku/fullscreen.py:36-68,96` e `hidebars.py:27-47`)**:
   - `SWIPE_RIGHT` intercepta toques dentro da zona de gesto Voltar do Android (`clientX < 32` ou `> innerWidth - 32`) e sobre controles arrastáveis (`input[type=range]`, `[draggable]`, `canvas`).
   - O seletor `ACTIVE` em `hidebars.py` omite elementos interativos relevantes (`[role=link]`, `details`, `canvas`, `[tabindex]:not([tabindex="-1"])`, `.cloze`) e não respeita `e.defaultPrevented`, ocultando barras indevidamente durante interações legítimas.
4. **Estado preso em gestos e alvos de toque abaixo do mínimo (`shared/python/kioku/touchscroll.py:44,128,138-139,194-210,268-272`)**:
   - `_hold` não é resetado em `UngrabMouse`, `FocusOut`, `WindowDeactivate`, `Close` ou `TouchCancel`, deixando seleções/arrastes travados.
   - `_hold.start()` é disparado indevidamente em `MouseButtonDblClick`.
   - `ROW_HEIGHT` em `34` dp fica abaixo da diretriz ergonômica mínima (44–48 dp) nas listas de Browser, Add-ons e barra lateral em telas de 6.7" / 1080×2340.
5. **Tooltips, menus, extensão de arquivo e ciclo de vida Android 16/17 (`shared/python/kioku/patches.py:147,157-174,538` e `AndroidManifest.xml:51`)**:
   - `_fit_tooltip` pode posicionar tooltips fora da área vertical útil de `availableGeometry()` e não protege contra widgets deletados (`sip.isdeleted`).
   - `menu.setToolTipsVisible(True)` gera ruído visual em dispositivos exclusivamente touch (Android).
   - `_get_save_file` realiza validação case-sensitive de extensão de arquivo.
   - `AndroidManifest.xml` precisa preparar a migração para `OnBackInvokedCallback` antes de `targetSdk 36` e declarar `android:resizeableActivity="true"` para suporte a tela dividida/One UI multi-window.

## Objetivos

- Eliminar crashes `qFatal` por contenção transitória na UI thread e adicionar observabilidade de latência em `qtforandroid-ui-thread-deadlock.patch`.
- Tornar a ponte JNI em `android/src/kioku_android.cpp` segura contra cache inválido de `nullptr`, vazamentos de `GlobalRef`, timeouts órfãos, emojis non-BMP e exceções JNI não tratadas.
- Respeitar as zonas de gesto Voltar do Android 16/17 e os elementos HTML interativos em `fullscreen.py` e `hidebars.py`.
- Garantir reset determinístico de `_hold` e alvos de toque >= 44–48 dp em `touchscroll.py`.
- Corrigir posicionamento de tooltips, menus touch-only, validação de extensão em `_get_save_file`, além de preparar `AndroidManifest.xml` para `targetSdk 36` e multi-window no One UI 8.5/9.0.

## Fora de Escopo

- Alterações de layout de preferências (`advanced.py`), controles AMOLED/thumb-zone e pipeline CI/CD (tratados em `06-a57-ergonomics-prefs-and-ci-gate`).
- Bump efetivo de `targetSdk` para 36 neste sprint (apenas preparação e migração planejada de `OnBackInvokedCallback` + `resizeableActivity`).
