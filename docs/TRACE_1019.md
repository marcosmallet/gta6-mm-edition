# Rastreio local da camiseta branca · entrada 1019

A cópia local vincula a entrada 1019 à chave `4215264C`, à configuração de material do item e a um registro da categoria `TShirts` com seletor `Uv=1`. O vínculo com um drawable, o shader final e o conjunto de coordenadas da malha continua em aberto. A busca por um GLB/glTF autorizado ficou sem resultado, e a comparação 3D da peça real permanece pendente.

O [ensaio com a versão de desenvolvimento do OpenRage](OPENRAGE_CHARACTER_CHECK.md) confirmou a disponibilidade de `gta6 character assemble`. A consulta no arquivo de dados parou antes de ler o catálogo, e o formato de catálogo esperado não apareceu nos metadados em claro examinados.

A [busca nas cópias locais](LOCAL_KIT_SEARCH.md) estendeu a inspeção aos índices de pacotes e ao vocabulário de modelos. O nome candidato `tshirtcrewneck_mr1_012_regular_cc_un_short_full+hi` aparece por hash em outro registro de camada do mesmo PSO. O catálogo que o vincularia especificamente à 1019 continua ausente das fontes consultadas.

## Cadeia verificada

| Campo | Branca | Controle azul-marinho |
|---|---|---|
| Entrada de `decorations_3_3.ttpf` | 1019 | 674 |
| Chave de item em `0x2040000.pso` | `4215264C` | `34428AA7` |
| Hash ETPF e quinta posição de `MaskTextures` | `9AD9A9CD2697B2E7` | `670891C1CAFD29E3` |
| Tinta base `ColorTint` | `FFDCE3E5` | `FF41210E` |
| `MaskFlags` | `F2` | `C0` |
| Primeiras quatro máscaras | Quatro referências compartilhadas | Quatro zeros |
| `OverlayPreset` | Vazio | Vazio |
| Registro de camada em `0x1900000.pso` | `780E8D12` | `99DDD0B0` |
| Slot, categoria e camada | `Slot_Default`, `B7174333`, `A2A1EB20` no índice 0 | Os mesmos |
| `Uv` externo e no item cujo hash corresponde à textura | `1` nos dois níveis | `1` nos dois níveis |
| `DrawableName` externo e interno, `FragmentName` externo | `0` nos três campos | `0` nos três campos |

Os dois registros de camada têm 88 elementos XML cada. A comparação de tags, texto e atributos encontrou duas diferenças, o identificador do registro e o hash da textura. Ambos registram a mesma `UvTransform` de 12 valores, `UvOffset=(0, 0)` e `Shear=(0, 0)`. O registro interno também contém a mesma segunda matriz em `hash_8B424621`, com valores de deslocamento `0.0037380000576376915` e `-0.0003549999964889139`. A ordem de aplicação e o significado desse campo continuam por verificar. O seletor `1` documenta a escolha nos metadados da camada. Vinculá-lo a `TEXCOORD_1` exige os atributos de vértice ou a declaração do material exportado.

## Categoria e tabelas adicionais

- `JOAAT("TShirts")` resulta em `B7174333`, valor de `hash_B53667BE` em ambos os registros. O mesmo valor aparece como item de `hash_39601A02/hash_DB144109/Middle` em `data.rpf` no PSO de offset `0x14C0000`. A categoria é compartilhada por 1.294 registros no XML de camadas. Isso reduz a busca à categoria de camisetas intermediárias com alcance de categoria, sem identificar a geometria de uma peça.
- No PSO de offset `0x17C0000`, a tabela `hash_955AA0FB/Value/hash_8F2DD187` mapeia essa categoria para dois valores sob chaves externas diferentes. A chave `05317B40` aponta para `74D6FEC5`, que coincide com `JOAAT("Shirt")`, e `BA4373BD` aponta para `C5703B23`. Os dois ramos mostram que o valor depende de contexto. A busca não encontrou um campo que conecte qualquer ramo diretamente a `4215264C`, `34428AA7` ou a um drawable dessas variantes.
- A resolução de `GarmentPreset` por herança continua pendente. O `OverlayPreset` vazio no registro de cor é um campo distinto. As relações auxiliares em `0x14C0000` e `0x17C0000` vieram de exportações para inspeção com `meta to-xml --anyway`, pois a CLI recusou o round-trip. Os hashes reportados também foram observados nos bytes de origem. Os XML auxiliares servem como evidência parcial.

## Cobertura e procedência

- `rtk proxy .venv\Scripts\python.exe -m backend.material_audit` conferiu a tabela ETPF original, 11.171 pares peça–textura e 28.028 chaves no índice. Para rastrear os seis identificadores de item, registro e textura, foram examinados os 400 segmentos PSO `PSIN` em claro com tamanho anotado nos índices locais, 376 de `data.rpf` e 24 de `story000.rpf`. A leitura de 76.570.988 bytes usou os limites de cada segmento e pesquisou os valores em ambas as ordens de bytes. Os seis identificadores só apareceram em `0x1900000`, `0x2040000` e `0xFC0000`. As exportações XML desses três segmentos, refeitas em diretório temporário pelo OpenRage autenticado, coincidiram em SHA-256 com as cópias anteriores. [Hashes dos XML](MATERIAL_RESEARCH.md)
- Esse levantamento cobre os PSO claros catalogados com tamanho conhecido. Seis entradas RBF sem tamanho catalogado, recursos sem identificação e corpos que o leitor não abriu ficam fora da contagem. A consulta padrão `rpf9 list … --json` recusou `data.rpf`, `common.rpf` e `story000.rpf` por falta de credenciais para ler a tabela. A coleta usou os segmentos já em claro e manteve o dump em modo somente leitura.
- A raiz do dump disponível contém nove TTPF, cinco RPF e um BIN. A busca por modelos soltos em `D:/GTA6`, no checkout e no perfil local do Studio não encontrou GLB, glTF, FBX, YDR, YFT, PDR, PFT ou PDD. Essa busca cobre arquivos soltos. A residência da malha em um contêiner continua indeterminada.

## Controle 674 e condição para a prévia

A entrada 674 foi reexportada separadamente do original e de `textura_mod.ttpf` com a CLI autenticada, usando `ttpf export`, `--format dds` e `--index 674`, em pastas temporárias no PC. Os dois DDS/DX10 são BC7 sRGB, DXGI 99, 1024 × 1024, nove mips e 1.398.244 bytes. A igualdade byte a byte foi conferida novamente. SHA-256 `e809a15cebfb0a4ade48ca789710e2a792ac5ff0054f1d39f7e470c9ae85c8b1`.

Se houver um GLB autorizado identificado por variante, drawable, LOD e slot, mantenha câmera, luz e escala fixas e confira os marcadores da estampa sintética no conjunto UV declarado. Compare a 674 com a própria configuração de material ou, se a geometria compartilhada estiver demonstrada, use a mesma malha e altere somente a textura no primeiro ensaio. As primeiras quatro máscaras e a tinta de base diferem, portanto o controle da textura e o controle do material devem ser registrados separadamente. Nesta sessão a validação ficou nos metadados e no DDS. Nenhuma operação no console foi realizada. [Limites da prévia estática](3D_PREVIEW.md)
