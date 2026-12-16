# M&M Texture Studio · GTA VI — M&M Edition

Ferramenta local para investigar a Camiseta Vice City Contorno Branco e preparar uma homenagem à família no modo história offline. O [ensaio local](docs/LOCAL_PROBE.md) reabriu uma cópia de teste em formato TTPF. A identificação da Vice City continua pendente. A [Drip Drops branca](docs/COLOR.md) foi escolhida para o teste de cor isolado. O carregamento no PS5 ainda não foi demonstrado.

[M&M FM e M&M Phone](docs/MM_FM_PHONE.md) oferecem rádio e fundos de celular sintéticos para testar offline no PC.

**Material Studio** reúne o guarda-roupa local, o grafo de referências, o inspetor UV, a prévia 3D e as métricas dos nove níveis BC7. O guia inclui o percurso com a camiseta sintética e o formato de importação local. [Guia do Material Studio](docs/MATERIAL_STUDIO.md)

Com o codificador opcional, a composição gera um DDS BC7 sRGB com nove mipmaps, um relatório por nível e um ZIP v2 validável no PC. [DDS e M&M Pack v2](docs/MM_PACK_V2.md)

Abra **Iniciar.cmd** e entre em [localhost](http://127.0.0.1:8765). O [guia inicial](docs/QUICK_START.md) mostra como testar sem o jogo. Veja também [instalação](docs/INSTALLATION.md), [pesquisa](docs/RESEARCH.md), [compatibilidade](docs/COMPATIBILITY.md), [testes](docs/TEST_REPORT.md) e [próximos passos](docs/NEXT_STEPS.md).

Para conferir **M&M TEST 001** com o HD conectado, abra **Validação → Runtime Compatibility → Run Simulator**. O teste verifica o arquivo local antes e depois do ciclo. **Evidence Registry** mostra por que os três provedores de PS5 estão bloqueados. O [ensaio opcional em C++17](docs/native-check.md) também compara os bytes das duas peças nas três fases no PC. Consulte o [relatório de validação](docs/runtime-report.md), o [simulador](docs/runtime-providers.md), o [M&M Pack v1](docs/mm-pack-v1.md), a [matriz de evidências](docs/evidence-matrix.md) e os [critérios de homologação](docs/ps5-validation-gate.md).

Abra o [laboratório de estampas](http://127.0.0.1:8765/lab/index.html) para experimentar a injeção de dependência com duas camisetas sintéticas. Também funciona [diretamente no navegador](public/lab/index.html), com o Studio fechado. Consulte o [guia do exercício](docs/laboratorio-local.md) e o [estudo de memória e callbacks em C++17](docs/estudo-memoria.md).

![Painel em ambiente sintético](docs/screens/painel.png)

A instalação usa internet para obter dependências. A edição ocorre no computador. Não publique o workspace, os projetos nem as exportações. A ferramenta não instala mods, não executa o jogo e não altera o PS5. Consulte [segurança](docs/SECURITY.md) e [licenças de terceiros](docs/THIRD_PARTY_LICENSES.md).
