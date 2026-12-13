# Pesquisa técnica em 12 de dezembro de 2026

Foram consultados código, documentação, releases e discussões públicas. Os testes citados aqui são dos respectivos projetos. Nenhum payload de console foi executado. Os links de revisão fixam o código consultado. As versões são as releases mais recentes encontradas nessa consulta e podem divergir do HEAD.

| Projeto e commit | Release | Licença | Evidência |
|---|---|---|---|
| [OpenRage](https://github.com/ragetools/openrage/tree/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c) | [v0.2.0](https://github.com/ragetools/openrage/releases/tag/v0.2.0) | MIT | CLI Rust, desktop, RPF9, dicionários e TTPF. [Detalhes](OPENRAGE.md) |
| [LeonidaX](https://github.com/a0yark/LeonidaX/tree/38edc12c5ec020cab52e5e5ad68740b849c35814) | v2.1.0 | MIT | Peça, categoria e variante em PPSA38500 01.002.001 |
| [OpenLeonidaLoader](https://github.com/bizkut/OpenLeonidaLoader/tree/b546503a7e4e0354bcf2e8ef01a396cc14e036a3) | Nenhuma encontrada | Não identificada | Reconstrução do menu e da seleção de modelo na mesma versão |
| [VI-Patch](https://github.com/ZiZc3/VI-Patch/tree/64766a734ec364fa145f398bd0591a240f75b9a4) | v1.9.5 | Não identificada no projeto principal | Conversão de capas para a interface do rádio |
| [Vice Mod Menu](https://github.com/Kuroosh/vice-mod-menu-ps5/tree/ae6d9e137706d5aa7bd7c3c4d93fca7df317d08d) | 1.0.0.1 | Não identificada | Sobreposição de interface em PS5, autor relata FW 12.20 e 13.60 |

## Como restringir a busca

No [código do LeonidaX](https://github.com/a0yark/LeonidaX/tree/38edc12c5ec020cab52e5e5ad68740b849c35814/LeonidaMenu/src), `teleport.c` integra as rotinas. `teleport_wv.inc` lê pares de identificadores de peça e variante e consulta definições. `teleport_wd.inc` consome a seleção por categoria e altera a aparência. Essa última rotina é de escrita e ficou fora do Studio. O [SDK](https://github.com/a0yark/LeonidaX/blob/38edc12c5ec020cab52e5e5ad68740b849c35814/sdk_dump/rage9_sdk.h) documenta estruturas inferidas. O teste de host `tests/test_merged_menu.c` não vincula uma textura à loja.

A [análise das variantes](https://github.com/bizkut/OpenLeonidaLoader/blob/b546503a7e4e0354bcf2e8ef01a396cc14e036a3/LeonidaMenu/notes/teleport_wv.md) relata até oito hashes distintos por peça no menu reconstruído. A posição 9/12 da loja não permite deduzir um hash. O autor relata ensaios no console para algumas funções, sem confirmação desta camiseta. A busca textual por Vice City Outline e combinações de White e Tee nos fontes consultados não forneceu correspondência comprovada.

Comparar primeiro as referências das variantes branca e azul. Registrar separadamente peça, variante, modelo, material, slot de cor, dicionário e chave da textura. Uma chave de estampa comum com parâmetros de cor diferentes sugere compartilhamento. Nesse caso, alterar a textura pode atingir as duas peças. Manter a hipótese em aberto até comparar com os recursos individuais da cópia autorizada.

## Gráficos e evidência independente

O [player do VI-Patch](https://github.com/ZiZc3/VI-Patch/blob/64766a734ec364fa145f398bd0591a240f75b9a4/src/radio/player/vi_radio.c#L171-L244) lê PNG/JPEG, redimensiona e prepara RGBA para a roda de rádio. A [discussão 131](https://github.com/ZiZc3/VI-Patch/issues/131) trata de estações. O [renderizador do Vice](https://github.com/Kuroosh/vice-mod-menu-ps5/blob/ae6d9e137706d5aa7bd7c3c4d93fca7df317d08d/src/cave_stub.cpp#L246) desenha uma camada sobre a tela com fonte bitmap. Nenhuma dessas referências demonstra a aplicação em um material UV de roupa. Nenhum componente foi incorporado.

Pesquisa complementar no GitHub sobre RAGE 9, extração, decals, guarda-roupa e carregamento offline, com triagem dos READMEs e licenças.

- [SixNG](https://github.com/holdmysocks/SixNG/tree/ec47169a0d38d965a54b5bd75f4b6c1cb56ee551), GPL-3.0, documenta extração RPF9 e texturas de modelos Xbox Series.
- [gta6-explorer](https://github.com/HolyRoses/gta6-explorer/tree/a2b368246f4ae32a4ced5b634c87356a5d89ce2b), MIT, oferece exploração e extração somente para leitura.
- [scripthook-vi](https://github.com/modpapi/scripthook-vi/tree/d19b57468378d7272b20da71fdc5cc53b72175fc), GPL-3.0, documenta o executável Xbox em Windows via camada baseada no VIctory.

Não foi encontrada evidência independente reproduzível de substituição da camiseta no PS5 nativo nas fontes consultadas. O resultado limita a conclusão desta pesquisa, sem excluir avanços futuros.
