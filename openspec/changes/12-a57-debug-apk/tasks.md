# Verificação

- [x] Conferir a sintaxe com `python -c "import yaml; yaml.safe_load(open('.github/workflows/android.yml'))"`.
- [ ] Conferir logs dos testes e do build regular no GitHub Actions.
- [ ] Validar o arquivo extraído com `sha256sum -c SHA256SUMS-android.txt`.
- [ ] Validar rotação, teclado, modo noturno e t_bar_sizes no Galaxy A57 com dados de teste.
- [x] Validar o workflow com `actionlint -shellcheck='' .github/workflows/android.yml`.
- [x] Conferir a transformação do manifesto, applicationId e destinatário dos atalhos numa cópia temporária do pacote.
- [ ] Em um ambiente Android de desenvolvimento, executar `KIOKU_FLAVOR=a57 android/tools/run_device.sh` e depois `KIOKU_FLAVOR=a57 python3 -I shared/tools/apptest.py android --only bar-sizes --no-network --no-smoke`.
