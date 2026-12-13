# Evidências de compatibilidade em 12/12/2026

O perfil solicitado é PPSA38500 01.002.002 em PS5 com firmware informado 13.60, pacote instalado em SSD M.2 e ShadowMount+ 1.7beta12. A pergunta é se a estampa da entrada 1019 de `data/ttdb/peds/decorations_3_3.ttpf` pode aparecer no modo história offline, preservando a variante 674 e a instalação.

## O que o Studio pode afirmar

| Classificação | Escopo nesta revisão |
|---|---|
| VERIFIED | O [ensaio local](runtime-report.md) confirmou a leitura dos DDS, o pacote reproduzível, o ciclo do simulador e o SHA-256 do arquivo no HD. |
| EXPERIMENTAL | A arte sintética é candidata a validação visual futura. A aparência da estampa no material do jogo continua pendente. |
| UNSUPPORTED | LeonidaID, ShadowMount+ NSFS e ScriptHook VI PS5 permanecem bloqueados. As fontes consultadas não documentam uma interface de vestuário compatível com a versão alvo. |
| HYPOTHESIS | A generalização da troca de imagens da interface para roupas e a extensão de um resultado com RPF a um TTPF dependem de provas específicas. |

**A** exige demonstração da peça nessa revisão em PS5 físico. **B** indica outro recurso visual no PS5. **C** indica infraestrutura PS5 sem confirmação da peça. **D** cobre validação em outro ambiente. **E** marca hipótese e **F** indica informação sem verificação. O nível descreve a proximidade da evidência ao objetivo. A autorização técnica para executar depende separadamente da matriz de compatibilidade. Até uma evidência B pode aparecer com status Blocked.

## Como ler os critérios do painel

[Cada linha](../backend/capabilities.py) avalia uma condição específica. O suporte à estampa depende de todas as condições necessárias, incluindo o retorno ao original e a preservação da variante azul-marinho.

| Estado no diagnóstico | Interpretação |
|---|---|
| `verified` | A verificação local passou ou a documentação confirma o fato descrito naquela linha. |
| `missing` | Falta um pré-requisito local válido ou uma interface pública para a operação. |
| `incompatible` | Há divergência entre os perfis ou uma limitação expressa da interface avaliada. |
| `unknown` | A evidência disponível não permite concluir ou a medição depende de executar o ensaio. |

No simulador, o perfil configurado e a versão no registro local, se presente, devem ser compatíveis com o pacote. O painel distingue a validação do DDS, a presença do TTPF e do leitor OpenRage e a verificação da restauração. O SHA-256 da origem é comparado antes e depois do ensaio. O diagnóstico prévio deixa a restauração sem confirmação. O resultado da execução mostra a medição.

Para os adaptadores de PS5, arquivos locais válidos não estabelecem compatibilidade. A pergunta em aberto é se a API permite selecionar a entrada 1019, hash `9AD9A9CD2697B2E7`, em `data/ttdb/peds/decorations_3_3.ttpf` e ler BC7 UNORM sRGB de 1024 × 1024 com nove níveis.

## Registro consultado

Os links apontam para a publicação, relato ou revisão relevante. As versões, identificadores completos dos commits e licenças consultadas ficam em [backend/evidence.py](../backend/evidence.py). Uma revisão de código consultada junto a uma issue pode diferir do binário do relator. Um traço indica dado indisponível ou inaplicável.

| Projeto | Versão ou revisão | Jogo · firmware | Nível | Resultado e limite |
|---|---|---|---|---|
| [LeonidaID](https://github.com/heryandp/leonida-id-public/releases/tag/v0.3.0) | 0.3.0 · 4cc2929 | 01.002.001 · — | B | O [autor](https://github.com/heryandp/leonida-id-public) descreve recursos da interface. Falta suporte documentado a TTPF de roupas em 01.002.002. |
| [ShadowMount+ #239](https://github.com/drakmor/ShadowMountPlus/issues/239) | [1.7beta12](https://github.com/drakmor/ShadowMountPlus/releases/tag/1.7beta12) · cef1579 | PPSA38500, revisão omitida · 13.60 | E | Há relato de SIGBUS com RPF original redirecionado em instalação PKG. A classificação E se refere à extrapolação para TTPF, ainda sem teste. |
| [AMPR Emulator NG](https://github.com/quer3q/ampr-emu-ng/tree/97ccaf538ad44de5f70abe993f66d802aa90134d) | 97ccaf5 | — · — | C | Infraestrutura de leitura e streaming. Falta uma interface documentada para substituir a estampa. |
| [Kraken Mount #130](https://github.com/quer3q/kraken-mount/issues/130) | 0.4.0 no relato · acad8c6 | 01.002 · 11.40 | C | Discussão de falha de streaming em outro ambiente. |
| [OpenRage](https://github.com/ragetools/openrage/tree/v0.2.0) | 0.2.0 · f7a4f55 | arquivos PS5 · — | D | Edição em cópia e exportação no Windows. |
| [TTPF Viewer](https://github.com/paryzius/ttpf-viewer/releases/tag/v0.6.0) | 0.6.0 · 1da9dd8 | arquivos PS5 · — | D | Segunda leitura independente no PC. |
| [ScriptHook VI PS5](https://github.com/modpapi/scripthook-vi-ps5/blob/9699527d7ede9197cbe8476a9ead575f78cd57e7/README.md#L31) | 0.3.1 · 9699527 | 01.002.001 · — | C | A documentação identifica outra revisão do jogo. A [consulta anterior](https://github.com/modpapi/scripthook-vi-ps5/tree/10015a8883132946c875dbce2eb8d79dbd38964f) também não confirmou a estampa. |
| [ScriptHook VI SDK](https://github.com/modpapi/scripthook-vi/blob/d19b57468378d7272b20da71fdc5cc53b72175fc/README.md#L527-L547) | 0.5.0 · d19b574 | — · — | C | A ABI 1.11 documenta desenho de imagens na tela. Segundo o projeto, os renderizadores PS5 ignoram essas imagens. |

### Limites das interfaces

O [README do LeonidaID](https://github.com/heryandp/leonida-id-public/blob/5bc46fbf8b70fb551a7066603ced2f28cff619c2/README.md#L34-L52) cita `platform.ttpf` e `ttdb_ui.ttpf`. O [hotfix-v1](https://github.com/heryandp/leonida-id-public/releases/tag/hotfix-v1) atualiza traduções. As publicações consultadas não descrevem um esquema genérico de `.tt62` para escolher uma estampa por índice ou hash. O Studio gera somente o M&M Pack v1 local.

No ScriptHook VI, a [interface de imagens](https://github.com/modpapi/scripthook-vi/blob/d19b57468378d7272b20da71fdc5cc53b72175fc/sdk/include/shvi/shvi.h#L292-L301) recebe coordenadas de tela. Ela não identifica uma textura de roupa no TTPF. A versão do SDK e a versão do componente PS5 são independentes.

No ShadowMount+, o redirecionamento discutido em #239 opera sobre o arquivo inteiro. A coincidência do título, firmware, tipo de instalação e gerenciador justifica cautela. A revisão do jogo não consta no relato. Os relatos [#237](https://github.com/drakmor/ShadowMountPlus/issues/237) e [#245](https://github.com/drakmor/ShadowMountPlus/issues/245) envolvem outras configurações. Nenhum deles autoriza concluir que a leitura do TTPF desta camiseta terá sucesso ou falhará.

O registro é local e datado. A abertura do painel não consulta a internet. Mudanças nas publicações exigem reavaliação, atualização das referências e testes antes de alterar o [bloqueio do PS5](ps5-validation-gate.md).

![Registro no Studio](screens/evidence.png)
