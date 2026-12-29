# Assinatura persistente de validação

O APK de um novo runner podia ter uma assinatura diferente da instalação anterior. A variante A57 MUST aceitar uma chave exclusiva de validação. Uma configuração parcial MUST falhar e o perfil MUST NOT usar os Secrets de produção nem publicar uma release.
