# Fluxo

O build de CI produz um arquivo intermediário sem assinatura. O passo de assinatura seleciona um único conjunto de Secrets por variante, usa arquivo temporário com acesso restrito e passa as senhas por variáveis ao apksigner. O script verifica o resultado antes de movê-lo para a etapa de empacotamento. O diretório temporário é removido na saída.

O modo descartável é permitido para testes sem configuração. A variável KIOKU_A57_REQUIRE_SIGNING=true exige chave persistente. O primeiro uso de outra chave pode impedir atualização sobre uma instalação existente. Ver docs/a57-signing.md.
