# Encerramento dos testes Qt

A execução combinada podia terminar com código 139 após todas as asserções. O módulo WebEngine isolado dependia da ordem de importação.

## Critérios de aceitação

O ambiente pytest MUST carregar aqt.qt antes de criar a aplicação. O encerramento MUST processar DeferredDelete das janelas de teste sem pai e dos objetos liberados pelo coletor. O código de saída original SHALL ser preservado.
