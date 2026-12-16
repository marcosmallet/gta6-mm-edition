# Busca local do catálogo da variante 4215264C

A busca encontrou nomes verificáveis para a família `tshirtcrewneck_mr1_012`. O único hash de modelo dessa família que apareceu nos PSO em claro pertence a um registro com outras texturas. Continua faltando um catálogo de kits ou um GLB com vínculo demonstrado à entrada 1019.

## Onde foi procurado

| Cópia local | Resultado |
|---|---|
| Dump `D:/GTA6/PPSA38500` e restante do HD externo | Os cinco RPF soltos já catalogados. Nenhum `packs.rpf`, catálogo de kits ou GLB/glTF da variante entre os arquivos encontrados. |
| Pacotes do mesmo título e cópias em Downloads | O `tar.exe -tf` listou 31 caminhos de PKG, incluindo cópias duplicadas. O pacote-base de 222,28 GB mostrou 22 entradas visíveis, e os pacotes de atualização mostraram 15. As listagens expõem metadados de instalação. Nenhuma listagem apresentou RPF, catálogo de kits ou GLB/glTF. |
| Metadados visíveis dos pacotes | Os 13 manifestos XML de DLC de cada cópia e o JSON de distribuição do pacote-base foram lidos diretamente da saída do leitor. Sem referências aos arquivos ou hashes procurados. O XML do DLC Story tem nove elementos de tipo arquivo ou diretório. Não se inspecionou o interior das imagens de dados do jogo. |
| Downloads, OneDrive, checkout, perfil do Studio, pastas de projetos, temporários e diretórios acessíveis do Ubuntu | Nenhum modelo solto com vínculo ao item. Os GLB encontrados no projeto de exemplos do Blender eram de outro contexto e não foram usados. O pacote local Leonida listado tinha 17 entradas sem correspondência. |
| Índices locais do Studio, em SQLite somente leitura | `archives.sqlite` contém 38.988 entradas de nove TTPF. A 1019 e a 674 foram localizadas pelos hashes das texturas. As tabelas do Studio não forneceram um catálogo de kits nem um drawable para qualquer das duas variantes. |

Os 14 pacotes da pasta agrupada no HD e suas cópias em Downloads expuseram os mesmos pares de nomes e tamanhos. Isso compara os inventários visíveis, sem afirmar igualdade dos arquivos completos. Algumas pastas de sistema fora das cópias de trabalho estavam inacessíveis. A busca de arquivos soltos não prova ausência em contêineres protegidos ou em cópias não montadas.

## O que os nomes acrescentaram

Nas tabelas originais dos quatro `ttdb_peds_*.ttpf`, nove chaves coincidem com texturas de prefixo `tshirtcrewneck_mr1_012_regular_cc_`, distribuídas entre as formas de nome `un_short` e `tu_short`. A conferência usou os descritores ETPF e o hash de nomes de 64 bits do OpenRage. Isso identifica mapas candidatos para a família. O vínculo entre esses mapas e a máscara de estampa `9AD9A9CD2697B2E7` continua em aberto.

| Nome candidato no vocabulário | Hash calculado |
|---|---|
| `tshirtcrewneck_mr1_012_regular_cc_un_short_full+hi` | `4939AFC1B6F78051` |
| `tshirtcrewneck_mr1_012_regular_cc_un_short_full+lo` | `4CA633E7F3997165` |
| `tshirtcrewneck_mr1_012_regular_cc_tu_short_full+hi` | `0E130484AB465691` |
| `tshirtcrewneck_mr1_012_regular_cc_tu_short_full+lo` | `B43390B3829E3E2E` |

A busca dos 30 hashes de nomes terminados em `+hi` ou `+lo` nos 400 PSO claros catalogados encontrou uma correspondência. Também foram examinados 19 blocos de nomes catalogados, sem correspondência textual a `packs.rpf`, `character_kits` ou ao prefixo da família.

- O hash **`4939AFC1B6F78051`** consta do campo `hash_772977A7` de **`EA27F226`** em `data.rpf` no PSO `0x1900000`. O `DrawableName` desse registro é `226F8BD8EBC047FE`, sem nome encontrado no vocabulário local. As texturas desse registro são `3944CCAA8232A72C`, `4485432FE382205D` e `92E4FD253AB613BD`, de entradas de decorações distintas.
- Para a **1019**, o registro `780E8D12` cita `9AD9A9CD2697B2E7`. Para a **674**, `99DDD0B0` cita `670891C1CAFD29E3`. Os campos `DrawableName` e `hash_772977A7` são zero nos dois. A ocorrência em `EA27F226` é uma pista da família e não estabelece um vínculo com as duas variantes. [Registros de camada e controle 674](TRACE_1019.md)

## Estado da prévia

Nenhum GLB autorizado vinculado à variante foi localizado. A comparação 3D com a 674 segue pendente. A evidência necessária é um catálogo com a relação `4215264C` → kit/estado → drawable, ou um GLB com essa procedência e com o slot da estampa identificado. A 674 conserva o papel de controle de integridade já auditado.

Arquivos de origem e pacotes foram consultados em modo somente leitura. Nenhuma operação no PS5 foi executada. Os 11 testes Python de materiais e qualidade passaram.
