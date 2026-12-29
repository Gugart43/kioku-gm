# Validação

- [x] Executar `QT_QPA_PLATFORM=offscreen python -m pytest -q shared/tests/test_android_webview.py`.
- [ ] Em uma compilação de desenvolvimento, executar `KIOKU_FLAVOR=a57 python3 -I shared/tools/apptest.py android --only pinch-zoom,bar-sizes,review-focus --no-smoke --no-network`.
- [ ] Conferir rotação e reabertura das telas de revisão no Galaxy A57.
