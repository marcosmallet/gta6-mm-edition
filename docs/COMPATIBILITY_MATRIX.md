# Compatibilidade da personalização em PS5

Revisão documental de 15/12/2026 (São Paulo) · PPSA38500 01.002.002 · firmware 13.60 e armazenamento M.2 informados pelo proprietário. Sem conexão ao console. A [matriz histórica](evidence-matrix.md) contém as evidências anteriores. Este complemento usa a escala A–F da missão de materiais.

A revisão incremental de 16/12 manteve o estado dos provedores, das ocorrências e do fluxo no console. O novo DDS e o Pack v2 atingem nível D no PC. [Revisão de fontes](GOAL_UPSTREAM.md) · [Auditoria da produção](DDS_ENCODER_BENCH.md)

**Decisão para a camiseta — bloqueada por falta de interface autorizada demonstrada.** Na amostra consultada nenhum projeto documentou os requisitos em conjunto. O diagnóstico não demonstra impossibilidade técnica. A compatibilidade de execução e restauração permanece não validada.

A = camiseta na versão alvo, no console físico e por interface autorizada. B = outro recurso visual com evidência de uso em PS5. C = documentação para PS5 sem confirmação da camiseta. D = validação fora do jogo em PS5, por exemplo em PC. E = hipótese fundamentada. F = informação não verificada. A classificação se refere ao **resultado descrito**, nunca ao projeto inteiro.

## Documentação externa

Cada link de projeto fixa o README no commit consultado. A versão de release é a que a API pública `releases/latest` indicou. A branch pode incluir trabalho posterior. Licenças de software não concedem autorização sobre conteúdos do jogo.

| Fonte e revisão | Escopo publicado e licença | Resultado aplicável |
|---|---|---|
| [heryandp/leonida-id-public](https://github.com/heryandp/leonida-id-public/blob/5bc46fbf8b70fb551a7066603ced2f28cff619c2/README.md)<br>`5bc46fbf8b` · [v0.3.0](https://github.com/heryandp/leonida-id-public/releases/tag/v0.3.0) | MIT. PPSA38500 01.002.001. O autor apresenta imagens de carregamento, marcas e fundos do telefone. | B externo para imagens de interface ilustradas pelo autor. A [descrição dos fundos](https://github.com/heryandp/leonida-id-public/blob/5bc46fbf8b70fb551a7066603ced2f28cff619c2/README.md#L51) indica 21 imagens de 512 × 1024 e 42 ícones. Importação livre de fotos, roupa e 01.002.002 seguem F. |
| [a0yark/LeonidaX](https://github.com/a0yark/LeonidaX/blob/38edc12c5ec020cab52e5e5ad68740b849c35814/README.md)<br>`38edc12c5e` · [v2.1.0](https://github.com/a0yark/LeonidaX/releases/tag/v2.1.0) | MIT. O menu é explicitamente limitado a 01.002.001, mesmo com referência ao FW 13.60. | C para a versão citada. A versão alvo fica fora do suporte declarado. |
| [modpapi/scripthook-vi-ps5](https://github.com/modpapi/scripthook-vi-ps5) | Sem commit nem licença verificáveis. API do GitHub e conector retornaram 404 e Git não resolveu HEAD. | F. A referência em [outro projeto](https://github.com/modpapi/scripthook-vi) não prova disponibilidade nem compatibilidade atual. |
| [ClumsyPandal1/ML6](https://github.com/ClumsyPandal1/ML6/blob/e876ce5db3c155c5765275a57a80899ee5e85cd9/README.md)<br>`e876ce5db3` · tag v0.1-alpha | MIT para SDK e exemplos, GPL-3.0 para partes e binários indicados na [licença](https://github.com/ClumsyPandal1/ML6/blob/e876ce5db3c155c5765275a57a80899ee5e85cd9/LICENSE). README menciona FW 11.60 e 01.002.001. A API de release estável retornou 404. | C. O framework experimental não documenta importação autorizada de vestuário para o alvo. |
| [ZiZc3/VI-Patch](https://github.com/ZiZc3/VI-Patch/blob/64766a734ec364fa145f398bd0591a240f75b9a4/README.md)<br>`64766a734e` · [v1.9.5](https://github.com/ZiZc3/VI-Patch/releases/tag/v1.9.5) | PPSA38500 01.002.001 e 01.002.002. Licença geral não identificada no README ou em LICENSE na raiz. | C para [rádio e capas](https://github.com/ZiZc3/VI-Patch/blob/64766a734ec364fa145f398bd0591a240f75b9a4/README.md#L51-L55). A função de rádio depende de componente específico e a exibição de capas requer configuração adicional. Não habilita a camiseta. |
| [drakmor/ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus/blob/9655b9d8c757c2b937ccc36a89f0e391d299dcde/README.md)<br>`9655b9d8c7` · [1.7beta12](https://github.com/drakmor/ShadowMountPlus/releases/tag/1.7beta12) | GPL-3.0. Montagem de arquivos e gerenciamento de pacotes. Há avisos de estabilidade, inclusive para jogos com streaming intenso. | C. A disponibilidade local do gerenciador não valida a substituição da estampa. Ver ocorrências abaixo. |
| [quer3q/kraken-mount](https://github.com/quer3q/kraken-mount/blob/b24681edac090139cdd9cdea691d2f29e0776dd4/README.md)<br>`b24681edac` · [v0.5.1](https://github.com/quer3q/kraken-mount/releases/tag/v0.5.1) | GPL-3.0-or-later. Montagem em armazenamento interno, M.2 e USB. | C. A [release v0.5.1](https://github.com/quer3q/kraken-mount/releases/tag/v0.5.1) menciona correção de inicialização em M.2. Não comprova correção do streaming de texturas de PPSA38500. |
| [quer3q/ampr-emu-ng](https://github.com/quer3q/ampr-emu-ng/blob/97ccaf538ad44de5f70abe993f66d802aa90134d/README.md)<br>`97ccaf538a` · [v0.5.3](https://github.com/quer3q/ampr-emu-ng/releases/tag/v0.5.3) | GPL-3.0-or-later. Suporte descrito a PKG, zstd, LZ4 e arquivos avulsos. | C. O projeto trata do acesso a dados. Não localizei contrato de edição/restauração de um modelo de camiseta. |

### Ocorrências de estabilidade

Estado da API em 15/12/2026, datas abaixo em UTC. Foram consultados o relato e os comentários públicos disponíveis, sem baixar anexos. A confirmação independente requer outra execução comparável.

| Issue · estado · última atualização | Versões e sintomas | Confirmação e impacto |
|---|---|---|
| [ShadowMountPlus #239](https://github.com/drakmor/ShadowMountPlus/issues/239) · aberta · 28/11/2026 18:16 | 1.7beta12, FW 13.60, PPSA38500 instalado, patch não especificado. SIGBUS na inicialização, inclusive com RPF original. | Um comentário de análise, sem segunda reprodução. Relevante pelo firmware e título, insuficiente para concluir sobre TTPF ou o patch alvo. |
| [ShadowMountPlus #237](https://github.com/drakmor/ShadowMountPlus/issues/237) · aberta · 01/12/2026 20:58 | FW 10.20, 01.002.001. Versão da ferramenta sem tag precisa. Erro 28 ao alocar metadados antes do início do jogo. | Sem comentários. Há sintoma correlato na #245 em outro firmware. Sem evidência de causa ligada à estampa. |
| [ShadowMountPlus #245](https://github.com/drakmor/ShadowMountPlus/issues/245) · aberta · 12/12/2026 09:12 | 1.7beta12, FW 10.60, 01.002.001. Desligamento relatado. Repetição posterior com outra configuração chega a erro 28. | Seis comentários. Outra pessoa analisou os registros e comparou com #237. Não demonstrou a mesma causa para desligamento e erro 28. Instalação no M.2 por si só não explica todos os sintomas. |
| [Kraken Mount #130](https://github.com/quer3q/kraken-mount/issues/130) · fechada · 29/11/2026 11:43 | v0.4.0, FW 11.40, atualização descrita como 01.002, USB. Falhas de streaming após alguns minutos. | Quatro comentários. A matriz foi apresentada pelo próprio autor. O mantenedor remeteu o tema ao ampr-emu-ng. O encerramento não contém comprovação de correção na configuração alvo. |

## Critérios para mudar o estado

| Critério | Estado medido | Evidência ainda necessária |
|---|---|---|
| PS5 nativo, título e patch | Referência documental parcial C | Contrato autorizado no mesmo título e patch para a classe da peça. |
| Formato, mipmaps e controle | Nível D no PC. [Ensaio histórico](COLOR.md) e [produção independente](MM_PACK_V2.md). | Leitura no alvo com arte sintética e comparação visual frontal, lateral, a distância e sob luzes distintas. |
| Material, máscara e UV | Experimental E e desconhecido F | Proveniência do modelo, camada, UV efetiva e função dos canais na variante. |
| Instalação, demais peças e restauração | Bloqueado F | Procedimento oficial e reversível, teste de integridade e retorno ao estado anterior, com controle marinho e demais referências. |
| Origem e licença | Fontes e revisões acima | Autorização para o fluxo de personalização e versão compatível. |

A incompatibilidade demonstrada se restringe a leitores ou contratos específicos, como o [leitor RDS5 de SixNG](SIXNG_ANALYSIS.md) diante de ETPF direto. Não generalizar para o jogo. O Studio deve preservar a indisponibilidade de integração real até preencher todos os critérios do [roteiro de validação](ps5-validation-gate.md).

## Outras homenagens

- **FM** · D no [protótipo local](MM_FM_PHONE.md), C na documentação externa. A vinheta WAV e a capa PNG atuais coincidem com extensões aceitas pelo VI-Patch, que cita MP3, FLAC, OGG, WAV e capas PNG/JPG por pasta. Compatibilidade de tamanho, exibição e restauração não verificadas.
- **Phone** · D na prévia local. A opção de 1080 × 2160 tem a proporção 1:2 publicada para os fundos do LeonidaID. Pode ser comparada em 512 × 1024, sem supor que um PNG seja um recurso TT62. Complexidade baixa para prévia e alta para associação à interface real.
- **Outdoors e cartazes** · E, complexidade média para simulação plana e alta para mapear variantes e LODs. A [discussão de posições de outdoors](https://github.com/cyberpulse2077/OpenSix/issues/1) não estabelece o recurso PS5.
- **Grafites, quadros, fotos e decoração** · E quanto à reutilização do editor local, F quanto à identidade do recurso. Complexidade alta para associar materiais por ambiente, máscaras, UV e referências compartilhadas. Começar apenas com molduras sintéticas e um modelo autorizado.
