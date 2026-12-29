# Build de validação

O mesmo workflow conserva os caminhos e as versões existentes. O filtro da matriz limita o push da branch ao perfil A57. A Change 14 separa os Secrets de assinatura desse perfil e permite exigir uma chave persistente. A instalação de teste deve ser feita em ambiente isolado para evitar conflitos de assinatura com uma instalação existente. O job de host continua informativo e seu resultado precisa ser inspecionado.

## Instalação separada

O perfil de compilação `a57` mantém o núcleo Anki regular, o namespace Java e os recursos gráficos. O identificador Android é `io.ankidesk.kioku.a57`, o rótulo é Kioku A57 e o esquema é `kioku-a57://`. Os atalhos e o executor de testes usam o pacote selecionado. O APK de validação MUST NOT ser anexado a uma release. O workflow verifica a assinatura, o identificador, a ABI arm64-v8a e o arquivo de somas antes do upload.

A chave de depuração é descartável. Testar com um perfil separado e dados de exemplo, pois a atualização de um APK A57 assinado por outro runner pode exigir outra instalação. Não remover o aplicativo principal. O artefato do Actions mantém o canal de comandos de desenvolvimento desabilitado. Para executar a suíte no aparelho, preparar uma compilação de desenvolvimento local pelo script run_device.sh.
