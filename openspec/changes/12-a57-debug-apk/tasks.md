# Verificação

- [x] Conferir a sintaxe com `python -c "import yaml; yaml.safe_load(open('.github/workflows/android.yml'))"`.
- [ ] Conferir logs dos testes e do build regular no GitHub Actions.
- [ ] Validar o arquivo extraído com `sha256sum -c SHA256SUMS-android.txt`.
- [ ] Validar rotação, teclado, modo noturno e t_bar_sizes no Galaxy A57 com dados de teste.
