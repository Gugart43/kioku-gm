# Ciclo de vida

QWindow.fromWinId() do Qt 6.11.2 guarda o WId original para recriar a janela nativa. A referência JNI acompanha o QObject por meio de destroyed. Se a criação falhar antes de existir uma janela, a ponte libera a referência diretamente. Um novo contêiner substitui o anterior somente depois da inicialização. O descarte usa deleteLater e verifica se o widget já foi destruído.

Os testes de host usam contêineres Qt reais e substituem a fronteira JNI e a criação da janela estrangeira. O teste pinch-zoom no aparelho verifica que a janela principal ficou visível.
