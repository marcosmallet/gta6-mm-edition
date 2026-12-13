# Camiseta branca · diagnóstico e proposta de isolamento

**Resultado de 12/12/2026.** A entrada 912 é uma máscara compartilhada. Manter test.ttpf apenas como ensaio de codificação no HD. Não o instalar. Alterar a máscara no lugar pode afetar pelo menos oito itens. Nenhum teste foi realizado em jogo.

## Como foi verificado

A recusa de rpf9 catalogue peds e do executável continua válida. O [OpenRage documenta outra leitura para conteúdo em claro](https://github.com/ragetools/openrage/blob/5f5c0d5dd4e38c6938434a289377b9694ededafc/docs/features/GTA_VI_Builds.md#L36-L40). A CLI 0.2.0 verificada reconheceu os cinco RPF locais com rpf list --json. Foram listados 406 corpos de metadados e 289 trechos XML. Não é uma árvore completa de arquivos. Os resultados ficam na pasta privada D:\GTA6\MM-transfer\openrage-clear.

Consulta reproduzível na pasta do projeto com a CLI verificada e a cópia local. Para repetir a exportação escolha uma saída nova.

~~~powershell
$cli = rtk proxy .venv\Scripts\python.exe -c "from backend.rage import cli; print(cli())"
rtk proxy $cli rpf list D:\GTA6\PPSA38500\data.rpf --kind metadata --json
rtk proxy $cli rpf scan-body D:\GTA6\PPSA38500\data.rpf 33816576 D:\GTA6\MM-transfer\openrage-clear\revisao.xml --xml
~~~

No PSO de data.rpf em 0x2040000, a coleção hash_76D87206 contém 11.171 pares Key/Value. Para cada chave, verificamos o Value imediatamente seguinte e os elementos MaskTextures. O quinto valor de oito registros é 10320005722939383126, equivalente a 8F380686FBCCDD56. No índice dos nove TTPF esse hash ocorre uma vez, em decorations_2_3.ttpf, entrada 912. O segundo PSO de data.rpf em 0x1900000 também contém oito referências em outra estrutura. Não assumir que sejam oito itens adicionais, nem que alterar só um dos PSO seja suficiente.

Os rótulos vêm do [catálogo comunitário NotHGM](https://github.com/NotHGM/gta6-hash-database/blob/66a512b7943ac226c3d1a6764b65f2f2eeac1410/data/save/items.tsv#L3544-L4125). Os oito nomes candidatos reproduzem as chaves locais por JOAAT. Isso confirma a correspondência matemática, sem comprovar o nome semântico ou o estado do personagem. Na fonte, a [branca](https://github.com/NotHGM/gta6-hash-database/blob/66a512b7943ac226c3d1a6764b65f2f2eeac1410/data/save/items.tsv#L4053) é named, a [aqua](https://github.com/NotHGM/gta6-hash-database/blob/66a512b7943ac226c3d1a6764b65f2f2eeac1410/data/save/items.tsv#L4125) é likely e ambas têm ressalva de observação apenas em saves editados. Nenhum save do usuário foi lido.

| Associação provável | Chave local | MaskTints na posição 5 | MaskFlags |
|---|---|---|---|
| Camiseta branca MR1 | E5EBEF7F | FF212121 | 0x72 |
| Camiseta aqua MR1 | 82394761 | FFCCCCCC | 0x40 |
| Camiseta branca FR1 | E2F5EA88 | FF212121 | 0x52 |
| Camiseta aqua FR1 | 72FF89BD | FFCCCCCC | 0x40 |
| Regatas | 40C61113, 45A8929C, CED4ACD3, 965CBAC8 | tons claros e escuros | consultar relatório |

O arquivo mask-912-references.json guarda as oito relações. Há outras quatro máscaras não nulas na branca MR1. Preservá-las. O verde visto no PNG não comprova que o material exiba cores fotográficas. O contraste escuro da branca e claro da aqua é coerente com a captura.

## Proposta técnica

1. Ensaiar no Studio uma composição de máscara com tinta única usando a arte sintética. Conservar a resolução e nove mipmaps. Separar o resultado visual de uma simulação do que o jogo realmente renderiza.
2. Para isolamento, exigir suporte documentado a um recurso independente e referência específica para a peça branca. Manter a máscara original para as outras peças. Validar as referências paralelas do outro PSO. Não reaproveitar outra textura presumida livre. Uma textura independente, ou uma substituição por material específica ao item, é um requisito ainda sem implementação demonstrada.
3. Se essa capacidade existir, testar primeiro o texto sintético, comparando as oito peças, formas de uso e restauração. Uma foto colorida precisa de material com suporte RGB demonstrado. Avaliar silhueta ou retícula de uma cor somente depois do ensaio sintético e da autorização.
4. O [escritor PS5](https://github.com/ragetools/openrage/blob/5f5c0d5dd4e38c6938434a289377b9694ededafc/docs/features/GTA_VI_Builds.md#L18) preserva o layout de uma imagem 2D existente. Não encontrei validação de inclusão de uma entrada nova ou montagem específica por peça no PS5 nativo. O [loader público](https://github.com/ragetools/openrage/blob/5f5c0d5dd4e38c6938434a289377b9694ededafc/README.md#L90-L96) depende de um emulador de Xbox. O [registro de variantes do OpenLeonidaLoader](https://github.com/bizkut/OpenLeonidaLoader/blob/main/LeonidaMenu/notes/teleport_wv.md) descreve pares peça/variante, sem demonstrar carregamento de TTPF personalizado. Não instalar componentes nem transferir arquivos ao console.
