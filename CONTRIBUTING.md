# Como contribuir

Se quiser ajudar, comece com uma mudança pequena e descreva o que ela resolve, como foi testada e o que ainda falha.

1. **Reconhecer uma tropa nova.** Separe quadros de calibração e de validação por partida. Compare acertos, trocas de identidade e espaços vazios preenchidos indevidamente. Nos testes públicos, prefira figuras sintéticas.
2. **Melhorar a leitura de elixir e custo.** Teste cifras normais, escurecidas e em transição. Em vez de adivinhar, preserve o valor desconhecido quando a leitura for insuficiente.
3. **Medir atraso de leitura.** Meça decodificação e reconhecimento em etapas distintas. Informe o número de quadros e a mediana e separe esses tempos do transporte da captura.
4. **Melhorar o histórico.** Adicione exemplos sintéticos que comprovem o agrupamento por sessão e a diferença entre oferta identificada, dica emitida e resultado informado.

Antes de enviar uma mudança, rode `python -m unittest -v`. Use uma pasta local para imagens, referências e registros. Não inclua credenciais, identificadores de conta, gravações pessoais ou arquivos cuja redistribuição você não possa autorizar.
