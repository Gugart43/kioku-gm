# Abertura da WebView Android

A chamada a QWindow.handle() interrompia a associação da WebView ao widget porque o binding PyQt6 6.11.0 não expõe o método. A janela MUST permanecer visível após a associação e cada referência global JNI MUST ser liberada uma vez, inclusive se a criação falhar.
