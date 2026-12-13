# Laboratório local de estampas

Abra [public/lab/index.html](../public/lab/index.html) diretamente no navegador do PC. Se o Studio estiver em execução com a versão atualizada, também é possível abrir [o laboratório pelo servidor local](http://127.0.0.1:8765/lab/index.html).

## Experimente a troca e a restauração

Ao abrir a página, as camisetas branca e azul-marinho aparecem sem estampa.

1. Clique em **Aplicar estampa**. Confira se **M&M TEST 001** aparece somente na branca.
2. Clique em **Restaurar original**. As duas camisetas devem voltar ao estado inicial.
3. Aplique a estampa novamente e clique em **Simular falha**. O teste gera de propósito uma resposta inválida para a azul-marinho. O aplicativo recusa a resposta e restaura as duas camisetas imediatamente. A estampa deve desaparecer da branca e a azul-marinho deve continuar lisa.

![Teste local com as duas peças](screens/laboratorio.png)

## Compare a prévia com uma leitura guardada

Clique em **Aplicar estampa → Guardar leitura → Restaurar original**. Observe a diferença entre a prévia atual e a miniatura guardada, depois clique em **Liberar leitura**. O [estudo de memória em C++17](estudo-memoria.md) mostra a mesma questão com referências fortes e fracas, uma biblioteca compartilhada e testes de exceção.

## Como funciona

No [código do exemplo](../public/lab/lab.js), a função `escolher(provedor)` recebe uma função que determina o desenho de cada peça. A função `conferir` valida as duas escolhas antes de atualizar a prévia. O provedor original fornece as peças lisas. O de teste muda apenas a estampa da branca. Essa escolha por argumento é um exemplo de **injeção de dependência** dentro do próprio aplicativo.

Os desenhos são SVG sintéticos. A demonstração funciona offline, sem acessar outros processos, serviços externos, arquivos do jogo ou o PS5. Ela ilustra a seleção e a restauração no navegador. A [validação no jogo](ps5-validation-gate.md) continua pendente.
