# Duração dos objetos e callbacks em C++17

**Pergunta do experimento.** Quando o programa restaura o original, uma leitura que alguém guardou ainda é válida?

Sim. Neste exemplo, quem guarda um `std::shared_ptr<const Pair>` compartilha a propriedade de uma dupla imutável. Restaurar a prévia altera qual dupla o Studio apresenta. O leitor conserva a antiga até descartar a última referência forte. O experimento usa dois valores de enumeração por dupla e não precisa de arquivos do jogo.

## Observar no navegador

Abra o [laboratório local](../public/lab/index.html). Clique em **Aplicar estampa**, **Guardar leitura** e **Restaurar original**. A camiseta branca da prévia volta a ficar lisa. A miniatura guardada ainda tem a estampa. Use **Liberar leitura** para retirar as miniaturas. **Simular falha** também restaura a prévia sem descartar uma leitura guardada.

![A prévia mudou, a cópia guardada continua com a estampa](screens/leitura.png)

A página faz uma cópia imutável de dois textos com `Object.freeze`. Liberar a leitura descarta a referência da página e as miniaturas. O navegador decide quando recuperar a memória. A demonstração em C++ abaixo testa o tempo de vida do objeto compartilhado diretamente. As duas implementações são independentes.

## Repetir o estudo nativo

No PowerShell, a partir da raiz de `gta6-mm-edition`, use o Ubuntu do WSL com Bash, g++ 13, readelf e os verificadores de memória já disponíveis no PC.

~~~powershell
rtk proxy wsl.exe -d Ubuntu --exec bash native/lab/run.sh
~~~

O [script](../native/lab/run.sh) cria um diretório temporário privado dentro do Ubuntu. Compila a biblioteca `libmmstudy.so` e seus consumidores com o mesmo compilador. Confere com `readelf` que o programa de demonstração declara a biblioteca como dependência. O vinculador dinâmico do sistema carrega essa biblioteca ao iniciar o programa. O exemplo não aceita caminhos de módulos, código ou arquivos de entrada. A rotina de saída remove o diretório temporário. O comando não instala ferramentas nem consulta serviços externos.

A biblioteca expõe tipos da biblioteca padrão de C++. Ela e seus consumidores precisam usar uma interface binária compatível. O exemplo mantém a biblioteca carregada até o fim do processo. Descarregamento durante a execução fica fora do escopo.

## Entender o código

1. O [contrato](../native/lab/studio.hpp) define uma função provedora e uma função observadora. O chamador injeta as duas como argumentos normais de `preview`. A biblioteca não guarda esses callbacks para uso futuro.
2. A [implementação](../native/lab/studio.cpp) valida as duas escolhas antes de apresentar qualquer uma. A branca aceita as opções lisa e de teste. A azul só aceita a opção lisa. Um callback ausente ou uma dupla inválida resulta em `rejected`. O observador não recebe uma dupla parcial.
3. Durante a chamada, a guarda `Scope` preserva o ponteiro original e sinaliza que a sessão está ocupada. Uma segunda prévia na mesma sessão retorna `busy`. O destrutor da guarda restaura o ponteiro e libera a sessão em saídas normais e por exceção. Esse uso do tempo de vida de um objeto é o padrão RAII.
4. O [programa de demonstração](../native/lab/main.cpp) retém a dupla recebida pelo observador. Um `std::weak_ptr` permite verificar se ainda existe um proprietário forte sem estender a vida da dupla. Uma referência fraca expirada indica que o objeto terminou sua vida. O bloco de controle pode continuar existindo enquanto houver referências fracas.
5. Os [testes](../native/lab/tests.cpp) verificam identidade e propriedade do original, callbacks vazios, valores inválidos, exceções, reentrada, 100 ciclos alternados e uma leitura que permanece válida após a destruição da sessão.

## Resultado observado

No Ubuntu via WSL com g++ 13.3, a biblioteca apareceu nas dependências do executável. Os 15 testes passaram com otimização e os mesmos 15 passaram novamente com AddressSanitizer, UndefinedBehaviorSanitizer e detecção de vazamentos. Os verificadores não relataram problemas nesses caminhos.

~~~text
Antes | branca lisa | azul lisa
Durante | branca M&M TEST 001 | azul lisa
Depois | branca lisa | azul lisa
Leitura guardada | branca M&M TEST 001 | azul lisa
Última referência forte liberada. O objeto temporário expirou.
Alteração da peça azul recusada antes da publicação.
Falha simulada no observador.
Após a exceção | branca lisa | azul lisa
~~~

## Limites

A sessão trabalha em uma única thread. A recusa de reentrada trata chamadas aninhadas e não oferece sincronização entre threads. Os callbacks são código de confiança do próprio programa. A restauração cobre apenas o estado da prévia. Um callback pode ter outros efeitos que a guarda não desfaz. O teste não acessa outros processos ou o PS5, não lê texturas do jogo e não prova compatibilidade com a instalação física. A [validação do jogo](ps5-validation-gate.md) continua separada.
