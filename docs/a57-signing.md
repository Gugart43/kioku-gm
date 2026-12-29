# Assinatura do Kioku A57

O pacote de validação `io.ankidesk.kioku.a57` usa o núcleo regular do Anki e um conjunto exclusivo de credenciais. O perfil A57 não acessa os quatro Secrets de produção no passo de assinatura e não publica releases. O instalador de linha de comando local continua usando a configuração local de build.

## Ativação no fork

Na aba [Actions](https://github.com/Gugart43/kioku-gm/actions), confira se o fork exibe os workflows. Se a página pedir habilitação, revise os workflows antes de ativá-los. A [política geral do repositório](https://github.com/Gugart43/kioku-gm/settings/actions) também precisa permitir as ações referenciadas. Criar Secrets por si só não dispara o build.

## Chave de validação

Se você já instalou um A57 assinado com uma chave persistente, reutilize o keystore correspondente. Guarde um backup privado do arquivo e das senhas. Uma chave temporária de um runner anterior pode impedir uma atualização no mesmo pacote. Preserve os dados antes de qualquer reinstalação.

Para a primeira chave persistente, execute em uma máquina de confiança com JDK, fora do checkout. O keytool solicita a senha no terminal. Guarde-a no gerenciador de senhas. O exemplo usa uma única senha para o arquivo e a chave.

```bash
umask 077
mkdir -p "$HOME/.kioku"
keytool -genkeypair -storetype PKCS12 -keystore "$HOME/.kioku/a57.p12" \
  -alias kioku-a57 -keyalg RSA -keysize 3072 -validity 10000 \
  -dname "CN=Kioku A57"
```

## GitHub Secrets

Use [Secrets do Actions](https://github.com/Gugart43/kioku-gm/settings/secrets/actions) com acesso restrito a colaboradores confiáveis. Revise as alterações do workflow e dos scripts antes de rodar com uma chave persistente. O isolamento por nomes protege contra a seleção acidental da chave errada. Pessoas com permissão de modificar workflows podem mudar quais Secrets são lidos.

| Nome | Valor |
|---|---|
| KIOKU_A57_KEYSTORE_BASE64 | Arquivo da chave em Base64, sem quebras de linha |
| KIOKU_A57_KEYSTORE_PASSWORD | Senha do keystore |
| KIOKU_A57_KEY_ALIAS | Alias, por exemplo kioku-a57 |
| KIOKU_A57_KEY_PASSWORD | Somente se a chave usar outra senha |

O bloco abaixo usa GitHub CLI já autenticado e o arquivo do exemplo. Define a variável de obrigatoriedade primeiro. Execute somente no cadastro inicial após conferir que as entradas ainda não existem. O comando de senha abre o prompt protegido do GitHub CLI.

```bash
set -eo pipefail
repo=Gugart43/kioku-gm
gh secret list --repo "$repo"
gh variable set KIOKU_A57_REQUIRE_SIGNING --body true --repo "$repo"
base64 < "$HOME/.kioku/a57.p12" | tr -d '\r\n' | gh secret set KIOKU_A57_KEYSTORE_BASE64 --repo "$repo"
gh secret set KIOKU_A57_KEY_ALIAS --body kioku-a57 --repo "$repo"
gh secret set KIOKU_A57_KEYSTORE_PASSWORD --repo "$repo"
```

Com a [variável do Actions](https://github.com/Gugart43/kioku-gm/settings/variables/actions) `KIOKU_A57_REQUIRE_SIGNING=true`, a falta de chave interrompe a assinatura. Sem essa exigência e com todos os Secrets A57 ausentes, o build usa uma chave descartável. Uma configuração parcial ou inválida falha. Não cole senhas ou o arquivo Base64 em chats, commits ou logs.

## Execução e conferência

Em Android APK, selecione Run workflow, branch `feat/openspec-a57-ux-ui`, variante `a57` e tag vazia. Se o formulário ainda mostrar apenas opções da main, use o gatilho da branch com `[a57-apk]` na mensagem de um commit que altere android/, shared/ ou o workflow Android.

Confira o resultado do job de testes separadamente. No job Kioku A57, compare a impressão digital SHA-256 do certificado com a da chave local mostrada por `keytool -list -v -keystore "$HOME/.kioku/a57.p12" -alias kioku-a57`. A assinatura persistente deve manter o mesmo certificado a cada atualização. Após extrair o artefato, execute `sha256sum -c SHA256SUMS-android.txt` no diretório extraído. A soma do APK varia entre builds.
