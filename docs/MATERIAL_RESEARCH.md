# O que os arquivos dizem sobre a estampa

Em 15/12/2026, a auditoria local cruzou os metadados ETPF da cópia de referência com dois XML PSO já exportados de data.rpf. A peça prioritária continua sendo a branca. Há uma única chave para a quinta máscara na tabela examinada. As quatro máscaras anteriores são compartilhadas com outras peças e devem permanecer intactas.

## Resultado reproduzível no PC · nível D

Na raiz do projeto, execute `rtk proxy .venv\Scripts\python.exe -m backend.material_audit` com os XML em `D:\GTA6\MM-transfer\openrage-clear` e os três TTPF em `D:\GTA6\PPSA38500\data\ttdb\peds`. Os diretórios seguem as constantes de scripts/copy_assets.py. O comando lê tabelas por posição, valida os nomes candidatos por JOAAT e cruza as referências de máscara e de UV. Só imprime contagens e identificadores. Não altera os arquivos nem importa o XML no perfil. XML ausente ou divergente interrompe a conferência. Os testes públicos usam miniaturas de estruturas sintéticas.

| Peça candidata | Item | Textura | Arquivo e entrada | DXGI | ColorTint | MaskFlags | MaskTints[4] | Chaves distintas |
|---|---|---|---|---|---|---|---|---|
| Drip Drops branca | 4215264C | 9AD9A9CD2697B2E7 | decorations_3_3.ttpf · 1019 | 99 | FFDCE3E5 | F2 | 0 | 1 |
| Drip Drops azul-marinho | 34428AA7 | 670891C1CAFD29E3 | decorations_3_3.ttpf · 674 | 99 | FF41210E | C0 | 0 | 1 |
| Vice City contorno branco | E5EBEF7F | 8F380686FBCCDD56 | decorations_2_3.ttpf · 912 | 98 | FFDCE3E5 | 72 | FF212121 | 8 |

Todas as três entradas medem 1024 × 1024, têm nove mipmaps e usam BC7. Apenas as duas Drip Drops indicam sRGB. O contêiner 0x270 de 1019 e 674 tem 1.716 registros e 2.592.739.328 bytes. O de 912 tem 1.728 registros e 2.631.540.736 bytes. O índice OpenRage concorda com as leituras diretas. Esta conferência cobre os metadados. A validação do conteúdo DDS segue o fluxo de [auditoria da camiseta](COLOR.md).

Os nomes candidatos de prefixo `garment_s01_tshirtcrewneck_mr1_012_`, sufixos 060, 061 e 057, produzem respectivamente os três hashes de item acima. O cálculo comprova a correspondência matemática. Os XML consultados não trazem os nomes por extenso. Personagem, loja, preço, disponibilidade no guarda-roupa e rótulo comercial precisam de evidência adicional. A revisão 01.002.002 é a do perfil informado e não foi derivada do cabeçalho ETPF.

## Camadas e impacto

A tabela hash_76D87206 de 0x2040000 contém 11.171 pares Key e Value. A branca e a Vice City têm os mesmos quatro primeiros MaskTextures, os mesmos quatro primeiros MaskTints e MaskScale 1.0. A azul tem zero nas quatro posições de textura e sete tintas nulas. A tabela a seguir conta usuários distintos de cada textura em qualquer posição. Uma peça pode citar a mesma textura mais de uma vez.

| Posição | Hash | peds_loose.ttpf | Tinta na branca | Chaves distintas |
|---|---|---|---|---|
| 1 | F689DBDD85B0F79C | 5981 | 70D1D1D1 | 233 |
| 2 | 1F1E10FACFDD318B | 793 | 35CECECE | 86 |
| 3 | 981DADCFCDCBD873 | 3677 | 4EBBBBBB | 107 |
| 4 | 5E4C62E908A811CC | 2334 | 12AFAFB1 | 91 |

As quatro entradas são BC1, DXGI 71, 256 × 256 com sete mipmaps. A quinta textura é a que distingue a estampa. Nenhum resultado prova a ordem real das camadas ou a interpretação de cada canal. A diferença entre F2 e 72 coincide com uma mudança no bit 0x80, mas há outras variáveis diferentes. O zero de MaskTint tampouco comprova passagem direta de RGB. Manter os inteiros brutos evita assumir a ordem dos canais da paleta.

## Transformação de UV encontrada

A busca estrutural em 0x1900000, no caminho `hash_EF888D7E/Item/hash_5ADAFF50/Item`, encontrou um registro para cada Drip Drops. Os identificadores Name são 780E8D12 e 99DDD0B0. Ambos exibem Uv 1, DrawableName 0, LayerItems/Item/Name A2A1EB20 e os mesmos doze valores em UvTransform.

```text
 20.089448928833008   0                   0   0
  0                  20.089448928833008   0   0
 -9.277679443359375 -10.997527122497559   1   0
```

A divisão em linhas é apenas para leitura. A Vice City aparece em oito registros, com oito transformações distintas. Os oito IDs não foram associados individualmente às oito chaves da primeira tabela. Para evitar ambiguidade, o catálogo deixa RecordName e UvTransform daquela peça em branco.

**Hipótese E.** As duas Drip Drops podem compartilhar posicionamento da estampa. Não há evidência suficiente para converter Uv 1 em TEXCOORD_1, supor convenção de matriz, aplicar a transformação automaticamente ou atribuir Name ao modelo. Para testar essa hipótese é preciso um modelo autorizado com os UVs preservados, identificação da peça e correspondências de pontos observáveis. Comparar marcadores assimétricos nos dois conjuntos UV e registrar o resultado. Faltam o vínculo drawable → material, shader, GarmentPreset, mapas de superfície, semântica dos canais e uma referência visual da composição real. O visor convencional continua sendo uma aproximação.

O [rastreio adicional da 1019](TRACE_1019.md) encontrou a categoria `TShirts` em outra tabela local, confirmou `Uv=1` nos dois níveis do registro e repetiu a exportação da 674 como controle de integridade. O drawable e a UV da malha continuam em aberto.

## Cobertura da coleta

O índice local de nove TTPF contém 38.988 entradas e 38.987 hashes distintos. Os nove arquivos somam 22.094.929.920 bytes. Das 6.929 entradas dos quatro contêineres de decorações, 5.994 foram selecionadas para análise, com 5.498 recortes de nomes numéricos e 120 pranchas. O inventário de imagens soltas no dump não inclui esse cache externo.

Os SHA-256 dos XML privados usados como referência permitem conferir a procedência de uma nova execução.

| Exportação | SHA-256 |
|---|---|
| 0x2040000.pso.xml | `b7a5656b24cc9f802fbd50dc2a41b2f68ea7901a0c378b29969373a1eb74a4ad` |
| 0x1900000.pso.xml | `e6ededad1949d249e9ff5d3abb83ef179fe58c7219c6f3a76bfddc786069e6f4` |
| 0xFC0000.pso.xml | `e4ca464aded39f910ef31e8a14993f79549d24d97a6ced737ecaef52f5cfffd4` |

A ferramenta verifica campos e relações. A comparação dos hashes dos XML completos é independente. Nenhum binário ou XML do jogo foi incluído no repositório.

O terceiro XML, quando presente, também é conferido. O índice hash_D7010B19, versão 10622, contém 28.028 chaves distintas. Cada uma das três chaves de peça aparece uma vez. A lista não contém um vínculo explícito de geometria. O nome de camada A2A1EB20 aparece 2.426 vezes no texto de 0x1900000. Por isso, isoladamente, ele não identifica a camiseta.

## Canais medidos no DDS original

Com a origem local configurada, execute `rtk proxy .venv\Scripts\python.exe -m scripts.material_channels`. O leitor confere a chave e as dimensões no ETPF, exporta sete DDS selecionados pelo OpenRage autenticado para um diretório temporário no workspace e compara os SHA-256 de 1019 e 674 com a referência. A saída contém métricas numéricas. Medição com Pillow em valores codificados de 8 bits, peso uniforme por pixel com alfa maior que zero, inclusive bordas.

| Entrada | Pixels visíveis | Média R / G / B / A | Limites de alfa não nulo |
|---|---:|---|---|
| 1019 | 247.941 | 74,702 / 53,196 / 101,882 / 249,939 | [168,856) × [16,1008) |
| 674 | 249.883 | 86,211 / 69,167 / 103,259 / 249,486 | [168,856) × [16,1008) |
| 912 | 130.033 | 0,458 / 122,741 / 0,458 / 231,683 | [44,980) × [168,856) |

As quatro auxiliares BC1 são totalmente opacas no decodificador. Em 5981, 793 e 2334, verde e azul são sempre zero. Em 3677, as médias são 7,356 / 7,425 / 7,356. Isso sustenta experimentos monocromáticos por camada. A amplitude de 0 a 255 em cada canal RGB das Drip Drops justifica testar arte colorida. A medição não define se o shader usa os canais como cores, seletores ou máscaras.
