# Validação

- [x] Executar `QT_QPA_PLATFORM=offscreen python -m pytest -q shared/tests/test_barsize.py shared/tests/test_termux_modules.py shared/tests/test_platform_layers.py`.
- [x] Executar `QT_QPA_PLATFORM=offscreen python -m pytest -q -rs -p no:cacheprovider shared/tests` com Python 3.13.18, Anki 26.11 e os fontes do orjson 3.13.0 com patches aplicados.
- [ ] Repetir com `shared/tests/run.sh -q` e a extensão rsbridge compilada a partir dos fontes do fork.
