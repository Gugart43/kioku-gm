# OpenSpec Red-Team Audit & Mandatory Hardening Errata (Galaxy A57 5G)

- **Repository**: `Gugart43/kioku-gm`
- **Branch**: `feat/openspec-a57-ux-ui`
- **Audited Baseline**: `main` (`953943b6a88ebaf0a44a949cd9ffcdef55be68cc`) vs. OpenSpec bootstrap (`e9528465d191d285e54aa9f0deec6a284910ad47`)
- **Audit Scope**: 5 adversarial Red-Team Bug Finder fronts covering Android/JNI/Gradle (BF1), Qt Windows & IME (BF2), CSS/JS & Medical Cards (BF3), TouchScroll/Redraw/Gestures (BF4), and CI/Tests/Prefs (BF5).
- **Precedence Rule**: Whenever an item in this document conflicts with an earlier `proposal.md`, `design.md`, or `tasks.md` under `openspec/changes/01..06/`, **this Red-Team Hardening Errata MUST take precedence** during Sprint 1–3 implementation.

---

## Summary Matrix

| Severity | Count | Finding IDs |
|---|---:|---|
| **[BLOQUEADOR]** | 9 | `BF1-01`, `BF2-01`, `BF2-02`, `BF2-04`, `BF3-01`, `BF3-02`, `BF3-04`, `BF3-06`, `BF4-01`, `BF5-01`, `BF5-03` *(11 blockers total across 5 fronts)* |
| **[ALTO]** | 10 | `BF1-02`, `BF1-03`, `BF1-05`, `BF2-03`, `BF2-05`, `BF3-03`, `BF3-05`, `BF4-02`, `BF4-03`, `BF5-02` |
| **[MÉDIO]** | 9 | `BF1-04`, `BF1-06`, `BF1-07`, `BF1-08`, `BF3-07`, `BF4-04`, `BF4-05`, `BF4-06`, `BF5-04`, `BF5-05` *(10 medium)* |
| **[BAIXO]** | 1 | `BF1-09` |

---

## Errata by OpenSpec Change

### Change `01-a57-edge-to-edge-insets-and-bars`

1. **`BF1-01` [BLOQUEADOR] — `styles.xml` does not exist & `KiokuActivity` declares no `android:theme`**
   - **Evidence**: `android/package/res/values/` (only `ic_launcher_background.xml` and `strings.xml` exist), `android/package/AndroidManifest.xml:42-59`.
   - **Failure Mechanism**: Creating `values/styles.xml` without referencing it in `AndroidManifest.xml` is dead code; adding an incompatible theme breaks Qt 6.11's action-bar/title/splash handling and `QtWindowInsetsController.edgeToEdgeEnabled()`.
   - **Mandatory Fix**: MUST explicitly create `android/package/res/values/styles.xml` (`shortEdges`) and `values-v30/styles.xml` (`always`) inheriting from a Qt 6.11-compatible `NoActionBar` parent, wire `android:theme="@style/..."` on `KiokuActivity` in `AndroidManifest.xml`, and MUST NOT set `windowOptOutEdgeToEdgeEnforcement`.

2. **`BF1-02` [ALTO] — Avoid dual WindowInsets pipelines & `systemGestures` over-padding**
   - **Evidence**: `KiokuBridge.java:1020-1026`, Qt 6.11 `QtWindow.java:90-100,153-157,190-217`, `screenedges.py:159-182`.
   - **Failure Mechanism**: `KiokuBridge.java:1020-1026` is strictly a per-WebView IME-suppression listener, while Qt 6.11 `QtWindow.java` ALREADY feeds `displayCutout() | systemBars()` into `handle.safeAreaMargins()`. Adding a second pipeline or folding `systemGestures()` into `mw.setContentsMargins()` / CSS causes double-padding and breaks `webview.py:295-297`.
   - **Mandatory Fix**: Keep `KiokuBridge.java:1020-1026` scoped to per-WebView IME suppression; use `handle.safeAreaMargins()` as the single source of truth for `systemBars | displayCutout`; NEVER apply `systemGestures()` to `mw.setContentsMargins()` or `padding_css`.

3. **`BF1-03` [ALTO] — Unchecked `getInsetsController()` NPE in `KiokuActivity.java:258-269`**
   - **Evidence**: `android/package/src/io/ankidesk/kioku/KiokuActivity.java:258-269`.
   - **Failure Mechanism**: Calling `getWindow().getInsetsController().show(...)` without null-check throws `NullPointerException` on One UI / API 35–36 during pre-attach transitions or overlays.
   - **Mandatory Fix**: MUST guard `getWindow()`, `getDecorView()`, and `WindowCompat.getInsetsController(...)` against `null` before calling `.show(...)` or `.setAppearanceLight*`.

4. **`BF2-04` [BLOQUEADOR] — Removing `asked >= 10` in `barsize.py` removes infinite-oscillation guard**
   - **Evidence**: `shared/python/kioku/barsize.py:16-18,39-63,97-106`.
   - **Failure Mechanism**: Allowing `top` bar shrink without an iteration cap allows `ResizeObserver` ↔ `adjustHeightToFit()` infinite oscillation on `100vh` or scrollbar reflows.
   - **Mandatory Fix**: MUST retain `asked >= 10` cap, add `>= 2px` deadband + post-load debounce, restrict shrinking strictly to `bar === "top"`, and keep `bottomWeb` monotonic.

5. **`BF2-05` [ALTO] + `BF1-04` [MÉDIO] — `QMenuBar.layout()` is `None` (`AttributeError`)**
   - **Evidence**: `shared/python/kioku/screenedges.py:124-137,165-167,176,184-196`.
   - **Failure Mechanism**: `QMenuBar` has `bar.layout() is None` in Qt; replacing lines 195–196 with `bar.layout().invalidate()` crashes with `AttributeError`, and `bar.updateGeometry()` alone does not update corner `_Spacer` widgets.
   - **Mandatory Fix**: MUST keep the `±1px` resize trigger in `screenedges.py:195-196` (verified non-recursive because `ScreenEdges` does not filter `menuBar()`). Still apply the verified `screenedges.py` fixes: coalesce `safeAreaMarginsChanged` via `_schedule()`, clamp `max(keyboard, 0 if covered else safe.bottom())`, and scope `padding_css` to `self.sides`. Do NOT alter `windows._overhang(w)` or `windows._fill(w)`'s 1px workaround (`windows.py:595-608`).

6. **`BF2-02` [BLOQUEADOR] — Double IME compensation between `keyboardInsets` and `keyboard_overlap()`**
   - **Evidence**: `KiokuBridge.java:964,1015-1026`, `webview.py:295-297`, `windows.py:618-620,931-940`, `screenedges.py:172-176`.
   - **Mandatory Fix**: Strictly enforce a single IME owner per window: keep `webview.keyboardInsets = False` while Qt owns `keyboard_overlap()`, OR return `0` from `keyboard_overlap()` for any window where `keyboardInsets = True`.

---

### Change `02-a57-dialogs-and-samsung-ime`

1. **`BF2-01` [BLOQUEADOR] — Native Android WebView does NOT clip inside `QScrollArea`**
   - **Evidence**: `shared/python/kioku/windows.py:388-427,655-660,914-946`, `android/python/kioku_platform/webview.py:65-137,284-299`.
   - **Failure Mechanism**: `QWindow.fromWinId` + `_FollowHost` snapshots `self._chain` once in `attach()` and renders as a native Android overlay that ignores Qt `QScrollArea` clipping. Wrapping AddCards, EditCurrent, or Browser in `QScrollArea` causes native WebView overflow/detachment.
   - **Mandatory Fix**: MUST guard both `_layout()` and `_scroll_pages()` with `_is_web_view(c)` and `QAbstractScrollArea` exclusion (matching `_is_small_dialog()`).

2. **`BF2-02` [BLOQUEADOR] — Single IME owner invariant** *(see Change 01 item 6 above)*.

3. **`BF2-03` [ALTO] — Never infer px vs. dp from `keyboardRectangle()` size**
   - **Evidence**: `shared/python/kioku/windows.py:516-544`.
   - **Failure Mechanism**: Comparing `im.keyboardRectangle()` dimensions against `screen.size()` misclassifies small physical-px accessory or Samsung one-handed keyboards (e.g., `300×140` px on `360×780` dp) as logical dp, causing a 3× error.
   - **Mandatory Fix**: Read IME height directly from Java `WindowInsets.Type.ime()` divided once by display density, OR keep a fixed Qt-version contract; NEVER infer unit space from rectangle size.

---

### Change `03-a57-medical-cards-and-touch-targets`

1. **`BF3-01` [BLOQUEADOR] — Anki bottom bar is a nested `<table>`, and `#ansbut` must match `[data-ease]` height**
   - **Evidence**: `shared/tests/test_barsize.py:81-90,159-160,168-174`, `shared/python/kioku/webscripts.py:459-466`.
   - **Failure Mechanism**: Applying `display: flex; flex: 1 1 0;` directly on `[data-ease]` does nothing across `<td>` cells and puts the interval `<span class="nobold">` side-by-side with the label; raising `[data-ease]` to `min-height: 48px` without matching `#ansbut` breaks `test_barsize.py:160` (`answer["height"] <= question["height"]`).
   - **Mandatory Fix**: Scope flex layout to `#middle table { width: 100%; }`, `#middle table tr { display: flex; gap: 4px; }`, `#middle table td { flex: 1 1 0; min-width: 0; display: flex; }`, `#middle table td > button[data-ease] { width: 100%; min-width: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 48px; }`, and set matching `min-height: 48px` on `#ansbut`.

2. **`BF3-02` [BLOQUEADOR] — Unscoped `table` / `img` CSS breaks nested tables & AnkiMBR v4 `<dialog>` lightboxes**
   - **Evidence**: `shared/python/kioku/webscripts.py:392,433,441,457`.
   - **Failure Mechanism**: `overflow-x: auto` is a no-op on `display: table`; unscoped `display: block` breaks `#innertable`/`#middle table`/AnkiMBR nested tables; unscoped `img { max-width: 100%; height: auto; }` breaks `<dialog>` lightboxes (`ambr-zoom` v2).
   - **Mandatory Fix**: Scope table scroll strictly to `#qa table:not(table table)` / `body.card table:not(table table)` and responsive image clamping strictly to `#qa img:not(dialog img):not([data-ambr-zoom] img)`.

3. **`BF3-03` [ALTO] — Inline MathJax Cloze breakage**
   - **Failure Mechanism**: `<anki-mathjax>` and `mjx-container` default to `display: inline`; forcing `display: block` breaks inline Cloze equations.
   - **Mandatory Fix**: Apply `display: block; max-width: 100%; overflow-x: auto;` ONLY to `mjx-container[display="true"]`.

4. **`BF3-04` [BLOQUEADOR] — `document.head` is `null` at `AT_DOCUMENT_START`**
   - **Evidence**: `shared/python/kioku/webscripts.py:491-528,637-679`, `webview.py:183-194`, `test_page_zoom.py:20`.
   - **Failure Mechanism**: Running viewport/zoom injection at `AT_DOCUMENT_START` sees `document.head === null` (silent abort or `TypeError`), or inserts a synthetic `<meta>` before the HTML parser reads the page's `<meta>`, creating duplicate viewport tags that break `resetZoom`.
   - **Mandatory Fix**: Use a `MutationObserver` waiting for `document.head` (as in `NIGHT_PAGE:331-334`) or `DOMContentLoaded`; inject in `with_viewport()` only for `setHtml()`; guard `outerWidth <= 0`; add unit test with `document.head = null`.

---

### Change `04-a57-120hz-scroll-and-amoled-perf`

1. **`BF3-05` [ALTO] — Never force `color-scheme: dark` + `#000000` onto non-dark-mode cards**
   - **Evidence**: `shared/python/kioku/webscripts.py:321-336`, `shared/python/kioku/webengine.py:574,616-620`.
   - **Failure Mechanism**: Forcing black backgrounds on cards without dark-mode opt-in makes black-line transparent PNG/SVG clinical diagrams invisible.
   - **Mandatory Fix**: Keep `NIGHT_PAGE` scoped to `#night` / `.night-mode` / `[data-bs-theme="dark"]`; eliminate white flash by initializing `QWebEnginePage._background` (`webengine.py:574,616-620`) from the active theme before first paint.

2. **`BF3-06` [BLOQUEADOR] — Do NOT scope `CUSTOM_ELEMENTS` `adopt()` to `document.activeElement`**
   - **Evidence**: `shared/python/kioku/webscripts.py:148-150,281-313`.
   - **Failure Mechanism**: `adopt()` only runs on `execCommand("insert*")` (user-initiated, not every DOM mutation). Scoping it to `document.activeElement` misses `<anki-mathjax>` in sibling Svelte shadow roots and reintroduces `"t.undecorate is not a function"`.
   - **Mandatory Fix**: Keep full `adopt(this)` scan in `CUSTOM_ELEMENTS` untouched; focus DOM-traversal optimization on `fitShadowTables()` in `VIEWPORT` instead.

3. **`BF3-07` [MÉDIO] — Corrected `webengine.py` line references**
   - Use `webengine.py:574,616-620` (`_background` / `setBackgroundColor()`), not `220,250-254` (`ForceDarkMode` enum).

4. **`BF4-01` [BLOQUEADOR] — `reviewredraw.py` stale-card bug when gated on `ApplicationActive`**
   - **Evidence**: `shared/python/kioku/reviewredraw.py:42-86`, `shared/tests/test_review_redraw.py:86-97`.
   - **Failure Mechanism**: Gating `Reviewer.op_executed()` on `ApplicationActive` without subscribing to `QApplication.applicationStateChanged` leaves the reviewer permanently stale after background sync/notification shade/split-screen, and risks breaking `test_a_save_after_the_window_closed_redraws_without_the_focus` under `offscreen`.
   - **Mandatory Fix**: Keep `covering_window(self.mw) is None` as the `focused` predicate, OR set `_pending = True` when inactive AND connect `QApplication.instance().applicationStateChanged` to flush `refresh()` upon returning to `ApplicationActive`. Also guard `if not obj.isWindow()` in `_Watcher.eventFilter`.

5. **`BF4-02` [ALTO] — `FrameRates.Standard` is still 60 fps & zero-jump handoff vs. displacement tests**
   - **Evidence**: `shared/python/kioku/touchscroll.py:41,115-121,161-172`, `test_touchscroll.py:89-97`, `suite.py:2578-2586`.
   - **Failure Mechanism**: In Qt 6, `QScrollerProperties.FrameRates.Standard` defaults to 60 fps (same as `Fps60`); re-emitting `InputPress` at slop crossing resets `QScroller` velocity; subtracting `SLOP > 30px` fails `test_touchscroll.py:94` (`170 <= value <= 200`).
   - **Mandatory Fix**: Verify actual frame pacing on A57 via `dumpsys gfxinfo` before claiming 120 Hz unlock. For zero-jump handoff, NEVER re-emit `InputPress`; subtract `slop_offset` only from `InputMove`/`InputRelease`, and cap DPI-scaled `SLOP` so displacement stays inside `[170, 200]` / `[150, 210]` (or update test bounds explicitly if `SLOP > 10px`).

---

### Change `05-a57-native-resilience-and-gestures`

1. **`BF1-05` [ALTO] — `release_view_handle` Use-After-Free timing & unstored handle**
   - **Evidence**: `android/src/kioku_android.cpp:149-162`, `android/python/kioku_platform/webview.py:284-314`, Qt 6.11 `qandroidplatformforeignwindow.cpp:14-18`.
   - **Mandatory Fix**: Store `self._view_handle` in `webview.py:attach()`, call `release_view_handle(handle)` strictly AFTER `QWindow.fromWinId(handle)` AND verifying `window.handle() is not None` (or `createWindowContainer` has created the native window), clear `self._view_handle = None`, and add a double-release guard.

2. **`BF1-06` [MÉDIO] — `qtforandroid-ui-thread-deadlock.patch` explicit `EGL_NO_SURFACE` + unpatched `qFatal` note**
   - **Evidence**: `android/patches/qtforandroid-ui-thread-deadlock.patch:89-97`, Qt 6.11 `qandroidplatformopenglwindow.cpp:64-80,96-115`.
   - **Mandatory Fix**: Emit `qWarning` with `tries` + `elapsed_ms` and return explicit `EGL_NO_SURFACE` in `tries > 1000` (safe with `QAndroidPlatformOpenGLContext::makeCurrent()`); document that `qFatal` at `qandroidplatformopenglwindow.cpp:114` is a separate failure path.

3. **`BF1-07` / `BF1-08` / `BF1-09` [MÉDIO/BAIXO] — `kioku_android.cpp` JNI hardening details**
   - `kioku_android.cpp:114-128`: Use `std::atomic<void(*)()>` and cache `answer()` only when non-null.
   - `kioku_android.cpp:95`: Return `static_cast<jstring>(env->NewLocalRef(jstr.object()))` from `QJniObject::fromString(QString::fromUtf8(...))` so the returned `jstring` survives `QJniObject` destruction.
   - `kioku_android.cpp:139-143`: Call `QJniEnvironment::checkAndClearExceptions()` in `py_call`.

4. **`BF4-03` [ALTO] — `hidebars.py` blanket `.cloze` exclusion & capture-phase `defaultPrevented` trap**
   - **Evidence**: `shared/python/kioku/hidebars.py:27-47`.
   - **Mandatory Fix**: Exclude only interactive/clickable cloze toggles (NOT blanket `.cloze` spans on medical cards). Move the `touchend` `e.defaultPrevented` check to bubble phase (`capture: false`), keeping `capture: true` only for `scroll`.

5. **`BF4-04` [MÉDIO] — `fullscreen.py` `clientX < 32` distorted by `__kiokuZoom`**
   - **Evidence**: `shared/python/kioku/fullscreen.py:45-55`, `shared/tests/test_page_zoom.py:41-50`.
   - **Mandatory Fix**: Normalize edge dead-zone to dp via `const edge = 32 / (window.__kiokuZoom || 1);`.

6. **`BF4-05` [MÉDIO] — `ROW_HEIGHT = 48` shrinks Split-Screen visible rows**
   - **Evidence**: `shared/python/kioku/touchscroll.py:44,268-272`.
   - **Mandatory Fix**: Use `44` dp (or make `ROW_HEIGHT` responsive to compact Split-Screen height) instead of hardcoded `48`.

7. **`BF4-06` [MÉDIO] — `patches.py:_fit_tooltip` missing `sip` import (`NameError`)**
   - **Evidence**: `shared/python/kioku/patches.py:163-173,387,532`.
   - **Mandatory Fix**: Import `from aqt.qt import sip` inside `_fit_tooltip` (or module top level) and guard `if label is None or sip.isdeleted(label) or label.screen() is None: return`.

---

### Change `06-a57-prefs-tests-and-ci`

1. **`BF5-01` [BLOQUEADOR] — `shared/tests/run.sh` fails on bare `ubuntu-latest`**
   - **Evidence**: `shared/tests/run.sh:11-56`, `.github/workflows/android.yml:61,90-95`.
   - **Mandatory Fix**: Provision `protobuf-compiler`, headless Qt libs (`libegl1`, `libxkbcommon0`, `libdbus-1-3`, `libgl1`), exact `PYTHON_VERSION` from `shared/versions.env`, Rust/cargo cache, and `QT_QPA_PLATFORM=offscreen`. Validate via non-blocking smoke run before enabling `needs: host-tests`.

2. **`BF5-02` [ALTO] — Signing secret hard-fail breaks non-release pushes & fork PRs**
   - **Evidence**: `.github/workflows/android.yml:25,38,152-162`.
   - **Mandatory Fix**: Gate hard failure strictly on release builds (`[ -n "$TAG" ]`), preserving debug-key warning fallback on non-release runs.

3. **`BF5-03` [BLOQUEADOR] — `mw.pm.save()` does not exist (`AttributeError`)**
   - **Evidence**: `shared/python/kioku/advanced.py:275-279`, `gamepad.py:306-310`, `test_advanced.py:38-66`.
   - **Mandatory Fix**: Persist `_global` profile metadata using the verified `gamepad.save_settings` pattern (`if pm.meta is None: pm.meta = {}`; `pm.db.execute("update profiles set data = ? where name = ?", pm._pickle(pm.meta), "_global")`; `pm.db.commit()`).

4. **`BF5-04` [MÉDIO] — Synchronous layout swap in `resizeEvent` oscillates**
   - **Evidence**: `shared/python/kioku/advanced.py:161-166`.
   - **Mandatory Fix**: Use `QBoxLayout.setDirection(...)` in-place with ±20 px hysteresis deferred via `QTimer.singleShot(0, ...)`.

5. **`BF5-05` [MÉDIO] — Existing unit-test contracts to preserve**
   - Keep optional platform groups `None` when unsupported (`test_advanced.py:409-420`).
   - Preserve `'_global'` persistence contract and deferred `safeAreaMarginsChanged` (`test_addon_windows.py:330-341`).

---

## Verified Safe Assumptions

- `android/package/build.gradle:25` already includes `androidx.core:core:1.17.0` and `androidx.webkit:webkit:1.14.0` (`WindowCompat` / `WindowInsetsCompat` / `WindowInsetsControllerCompat` compile without new Gradle deps).
- Qt 6.11 `QAndroidPlatformOpenGLContext::makeCurrent()` guards `== EGL_NO_SURFACE` safely.
- Qt 6.11 `QtActivityBase.m_retainNonConfigurationInstance` reflection field still exists.
- `patches.py:147` (case-insensitive extension), `patches.py:538` (Android tooltip menu guard), `test_tooltip.py:25-44`, `test_fullscreen.py:29-105`, `test_hidebars.py:72-77`, and `touchscroll.py` `_hold` reset on focus/cancel events are all verified safe.
