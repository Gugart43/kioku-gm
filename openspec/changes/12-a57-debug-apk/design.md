# Build de validação

O mesmo workflow conserva os caminhos e as versões existentes. O filtro da matriz limita o push da branch ao Kioku regular. A etapa de assinatura é ignorada nesse caso, permitindo a chave de depuração. A instalação de teste deve ser feita em ambiente isolado para evitar conflitos de assinatura com uma instalação existente. O job de host continua informativo e seu resultado precisa ser inspecionado.
