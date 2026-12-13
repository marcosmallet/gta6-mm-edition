# Investigação de texturas no PS5 em 12/12/2026

**Decisão** · Preservar o pacote instalado. O melhor indício de troca de textura TTPF no hardware é o LeonidaID. Falta evidência para uma estampa em peça 3D e para a revisão 01.002.002. Não há recomendação de instalação, atualização ou mudança de gerenciador.

## Evidência por projeto

| Projeto e revisão | Licença | O que foi possível conferir |
|---|---|---|
| [ShadowMountPlus 1.7beta12](https://github.com/drakmor/ShadowMountPlus/blob/cef1579a496240f14d0aad28397b02f283a25b7a/src/sm_pkg_backport.c) e [ramo principal](https://github.com/drakmor/ShadowMountPlus/blob/9655b9d8c757c2b937ccc36a89f0e391d299dcde/src/sm_pkg_backport.c) | GPL v3 | O GitHub retornou o mesmo identificador de conteúdo 38d7898f4ad7754ff6c43850fec016607047bcbb para o arquivo sm_pkg_backport.c nas duas revisões. A [última release consultada](https://github.com/drakmor/ShadowMountPlus/releases/tag/1.7beta12) coincide com a instalada. A comparação de um arquivo não exclui mudanças em outros componentes. |
| [LeonidaID](https://github.com/heryandp/leonida-id-public/blob/5bc46fbf8b70fb551a7066603ced2f28cff619c2/README.md#L34-L52) | MIT | Autor declara 01.002.001 e troca de gráficos de interface em ttdb_ui.ttpf e platform.ttpf. As marcas de veículos mencionadas são ícones de interface. Na [árvore pública](https://github.com/heryandp/leonida-id-public/tree/5bc46fbf8b70fb551a7066603ced2f28cff619c2) não encontrei a implementação da troca. A [v0.3.0](https://github.com/heryandp/leonida-id-public/releases/tag/v0.3.0) fornece binários e somas de verificação. |
| [ScriptHook VI PS5](https://github.com/modpapi/scripthook-vi-ps5/blob/10015a8883132946c875dbce2eb8d79dbd38964f/README.md#L6-L17) | GPL v3 | Carregamento de mods do modo história. Não encontrei exemplo comprovado de troca da textura de uma peça no PS5. |
| [Vice Custom](https://github.com/NexusRisen/Vice-Custom/blob/62bbe4fa30a456c1eac3e0881cdb4491f0d1d2f2/README.md#L152-L162) | GPL v3 | Demonstra combinações de roupas salvas. Isso não comprova uma nova estampa RGB. Alterações de saves estão fora do escopo. |
| [ViceRPF](https://github.com/0x000NULL/vicerpf/blob/3a2f2c462729d9b269bd7abbdb9e3b3419a382ea/README.md#L73-L76) | MIT | O suporte testado declarado se restringe ao Xbox Series 1.0.2.1. |

## Relatos e limites

A [issue 239](https://github.com/drakmor/ShadowMountPlus/issues/239) segue aberta. Coincidem título, firmware informado, versão do gerenciador e tipo de instalação. O relato trata de RPF original e não especifica a revisão do jogo. Há hipóteses no [comentário](https://github.com/drakmor/ShadowMountPlus/issues/239#issuecomment-7243671114) sem conclusão do mantenedor. Não extrapolar uma falha certa para TTPF.

A [issue 245](https://github.com/drakmor/ShadowMountPlus/issues/245#issuecomment-7648934538) discute falha de montagem no firmware 10.60. A [issue 130 do Kraken Mount](https://github.com/quer3q/kraken-mount/issues/130#issuecomment-7255302447) relata problemas de carregamento de texturas no firmware 11.40. Nenhuma comprova que trocar de gerenciador resolva o problema da estampa.

Buscas públicas por PPSA38500, 01.002.002, TTPF, decorations_3_3.ttpf e 9AD9A9CD2697B2E7 não localizaram uma demonstração reproduzível desse uso no PS5. A indexação do GitHub é parcial. Nenhum binário foi baixado ou executado e nenhum acesso ao console ocorreu nesta investigação.

## Próximo critério

Pedir evidência ao autor do LeonidaID de teste no PS5 nativo com texturas de vestuário em 01.002.002, compatibilidade com o formato e restauração verificada. O [rascunho em inglês](LEONIDAID_QUESTION.md) ficou local. Não publicar arquivos do jogo, fotos, endereços ou configurações privadas. Manter a arte sintética até o [protocolo de homologação](PS5_VALIDATION.md) ser concluído.
