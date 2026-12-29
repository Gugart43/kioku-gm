# Verificação

- [x] Executar `actionlint -shellcheck='' .github/workflows/android.yml`.
- [x] Executar `bash android/tools/test_sign_ci.sh` com ANDROID_SDK_ROOT, Build Tools 36.0.0, plataforma 36 e JDK 21. Verificar assinaturas repetidas, configuração ausente, parcial e inválida, tag indevida e remoção dos temporários.
- [ ] Confirmar ativação no fork e cadastro dos Secrets pelo responsável pela chave.
- [ ] Conferir o APK do Kioku A57 em dois builds e validar a atualização no aparelho de teste.
