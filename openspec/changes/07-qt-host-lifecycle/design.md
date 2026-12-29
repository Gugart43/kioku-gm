# Encerramento dos testes Qt

Somente o ambiente de teste libera janelas. Evitar processEvents no encerramento para impedir a execução de timers de aplicação.
