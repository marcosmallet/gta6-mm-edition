# OpenRage e o drawable de 4215264C

Em 16/12/2026, a release publicada mais recente continuava sendo a v0.2.0. A branch `main` apontava para `5f5c0d5dd4e38c6938434a289377b9694ededafc`, posterior à release. A revisão fornece `gta6 character list` e `gta6 character assemble`. Ela ainda reporta a versão `0.2.0` no terminal, por isso o SHA do código distingue os binários. O executável Windows da release retornou `Unknown command 'gta6'` nessa consulta. O fluxo de montagem espera catálogos de kits e nomes de recursos sob os caminhos que reconhece. Aceita um nome de kit ou hash e pode gerar GLB se resolver a geometria. [Releases do OpenRage](https://github.com/ragetools/openrage/releases) · [Código fixado da montagem](https://github.com/ragetools/openrage/blob/5f5c0d5dd4e38c6938434a289377b9694ededafc/crates/tools/or-cli/src/gta6/character.rs#L26-L53)

## Ensaio local

A CLI dessa revisão foi compilada em pasta isolada no WSL Ubuntu, com o lockfile do projeto e Rust nightly de 08/10/2026. Para evitar as dependências gráficas do aplicativo, um executável de teste chamou a biblioteca `or-cli` pela mesma função do binário upstream, com o alocador padrão. O Linux x86-64 gerado tem SHA-256 `2cbf4dd72622075b480aa659dd9ba783b448f1b94191a8eda617bb00b153561f`. A CLI Windows já autenticada pelo Studio foi preservada.

O comando `gta6 character assemble` foi executado separadamente com `0x4215264c` e `0x34428aa7`, em modo JSON, sobre uma cópia de `data.rpf` conferida por SHA-256. Nos dois casos retornou código 1 e `No GTA VI keys` antes de abrir a tabela do arquivo. Isso confirma o requisito desse caminho, sem testar se o próprio catálogo admite algum dos dois hashes como kit. Nenhum material de acesso a arquivos protegidos foi obtido ou usado. [Condição de entrada na implementação](https://github.com/ragetools/openrage/blob/5f5c0d5dd4e38c6938434a289377b9694ededafc/crates/tools/or-cli/src/gta6/character.rs#L121-L159)

## Alternativa com dados em claro

| Verificação | Resultado observado |
|---|---|
| Arquivos soltos no dump disponível | Cinco RPF, nove TTPF e um BIN. Sem `packs.rpf` na raiz e sem GLB/glTF em `D:/GTA6`. |
| `rpf scan-install` da revisão nova na cópia de `data.rpf` | 376 PSO, cinco RBF e um bloco de aparência de recurso. Nenhum drawable reconhecido. |
| `rpf scan-open` no bloco `0x6380010` | Recusado porque o recurso armazenado diretamente não declara onde termina. A identificação desse bloco permanece em aberto. |
| Critério `is_pso_catalogue` nos 400 PSO em claro catalogados em `data.rpf` e `story000.rpf` | A busca por `8DCB4CF5`, `05269A03` e `9BCF5F90` em ambas as ordens de bytes retornou zero para cada identificador em 76.570.988 bytes. O levantamento abrange os segmentos conhecidos, sem inferir ausência no conteúdo protegido. |
| `meta to-xml` nos segmentos `0x1900000` e `0x2040000` | Os XML foram idênticos por SHA-256 às exportações anteriores. Ambos os itens mantêm `Uv=1` e `DrawableName=0` no registro de camada e no item interno. |

[Predicado do leitor PSO](https://github.com/ragetools/openrage/blob/5f5c0d5dd4e38c6938434a289377b9694ededafc/crates/io/or-io/src/gta6/ped_catalogue/mod.rs#L336-L346) · [Rastreio anterior, hashes XML e controle 674](TRACE_1019.md)

## Resultado da prévia

A versão de desenvolvimento acrescenta a montagem de kits, mas a consulta e a leitura em claro disponíveis neste dump não resolveram o drawable de `4215264C`. O nome candidato da camiseta e o seletor UV da camada continuam identificáveis. A malha, o slot de material e o conjunto de coordenadas de vértice continuam em aberto. Sem um GLB autorizado e identificado para a variante, não houve validação em 3D com a 674. A 674 permanece disponível como controle binário já auditado. A próxima evidência necessária é o catálogo autorizado que liga o item a kit e drawable, ou um GLB de procedência registrada que já traga esse vínculo.

O disco externo foi usado somente para leitura. Os ensaios usaram uma cópia local e arquivos temporários. Nenhuma operação no PS5 foi realizada. Os 11 testes Python de materiais e qualidade passaram.
