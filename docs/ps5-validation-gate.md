# Critérios de homologação no PS5

**Decisão em 12/12/2026 — bloqueado.** O único provedor executável do Studio é o simulador local. O pacote M&M Pack v1 serve para o PC. Nenhuma ação no console faz parte desta entrega.

## O que o diagnóstico permite concluir

Em **Validação → Runtime Compatibility**, a opção **Baixar diagnóstico local (JSON)** consulta `GET /api/runtime/diagnostic.json`. O arquivo `mm-diagnostic.json` registra os pré-requisitos locais e as lacunas de cada provedor. Mesmo com `simulation_ready` verdadeiro, `console_validated` e `console_actions_available` permanecem falsos. A versão do registro local reflete uma observação anterior.

O [simulador](runtime-providers.md) usa o OpenRage 0.2.0 para ler as entradas 1019 e 674 no HD, verificar suas chaves e comparar os nove níveis BC7 de ambas. O [ensaio opcional em C++](native-check.md) compara os blocos que o seletor entrega antes, durante e depois da troca. Ambos funcionam offline no PC. O resultado local deixa em aberto a leitura pelo jogo, a aparência da estampa, a estabilidade e a restauração no PS5.

| Provedor no painel | Motivo para manter o bloqueio |
|---|---|
| [LeonidaID 0.3.0](https://github.com/heryandp/leonida-id-public/releases/tag/v0.3.0) | O autor descreve imagens de interface em 01.002.001. Falta uma API pública para a estampa em 01.002.002. |
| [ShadowMount+ NSFS 1.7beta12](https://github.com/drakmor/ShadowMountPlus/issues/239) | A issue #239 relata SIGBUS com RPF original em PKG no firmware 13.60. A versão do jogo e o comportamento de TTPF ficam sem confirmação. |
| [ScriptHook VI PS5 0.3.1](https://github.com/modpapi/scripthook-vi-ps5/blob/9699527d7ede9197cbe8476a9ead575f78cd57e7/README.md#L31) | A documentação indica 01.002.001. O [SDK 0.5.0](https://github.com/modpapi/scripthook-vi/blob/d19b57468378d7272b20da71fdc5cc53b72175fc/README.md#L527-L547) descreve imagens 2D de tela que os renderizadores PS5 ignoram. Falta uma interface para selecionar a textura da roupa. |

Consulte **Evidence Registry** para conferir as versões e os limites das fontes. A [matriz de evidências](evidence-matrix.md) distingue o componente PS5 (`shvi`) do SDK (`shvi-sdk`). Nenhum adaptador oferece envio ou ativação no aparelho.

## Evidência necessária para reabrir a avaliação

1. Exigir uma publicação versionada com API documentada, licença e procedência verificáveis. A documentação deve cobrir o PS5 nativo, PPSA38500 01.002.002 e a instalação PKG. Verificar a adequação ao firmware informado 13.60 e ao SSD M.2.
2. Confirmar que a API identifica `data/ttdb/peds/decorations_3_3.ttpf` e permite selecionar a entrada 1019, chave `9AD9A9CD2697B2E7`, preservando a entrada 674, chave `670891C1CAFD29E3`. Exigir compatibilidade com BC7 UNORM sRGB de 1024 × 1024 e nove níveis. Se houver formato próprio, exigir sua especificação e um validador.
3. Exigir prova de preservação da instalação, desativação reversível e diagnóstico que rejeite outra versão. A evidência precisa cobrir o arquivo de roupas e a versão alvo.
4. Revisar o adaptador em separado, com testes de recusa, limpeza e recuperação. Manter os controles de envio ausentes até concluir a revisão. Qualquer teste no aparelho depende de autorização explícita para esse novo escopo.

## Critérios de uma futura sessão autorizada

- Modo história offline, sem fotografias e sem gravações em saves. Registrar a versão observada e o SHA-256 original da instalação antes da sessão. O hash do arquivo do HD só comprova o estado do HD.
- Somente M&M TEST 001 na Drip Drops branca. Conferir frente e costas, distâncias, luz interna e externa, troca de peças e cenas. A azul-marinho 674 e as demais roupas devem manter o aspecto original.
- Interromper diante de travamento, SIGBUS, desligamento, atraso persistente de texturas, ausência de geometria, erro de armazenamento, alteração indevida de outras peças, do original ou de saves. Registrar a falha e manter a integração bloqueada.
- Exigir retorno visual ao original após desativação e reinício, sem reinstalação, com o mesmo SHA-256 da instalação e sem resíduos. Documentar o resultado em sessões independentes antes de marcar a peça como homologada.
- Fotografias permanecem fora do pacote v1. O uso futuro exige validação visual concluída, autorização própria e processamento local privado.

Os resultados de [simulação](runtime-report.md) não satisfazem os critérios de renderização nem de restauração no aparelho. Ver o [protocolo geral](PS5_VALIDATION.md).
