# Validação

- [ ] Executar `QT_QPA_PLATFORM=offscreen python -m pytest -q shared/tests/test_android_webview.py`.
- [ ] Em uma compilação de desenvolvimento, executar `KIOKU_FLAVOR=a57 python3 -I shared/tools/apptest.py android --only tap-feedback,review --no-smoke --no-network`.
- [ ] Conferir no Galaxy A57 o toque nos baralhos, na barra superior e nas respostas, com e sem movimento reduzido.
