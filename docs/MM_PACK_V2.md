# DDS independente e M&M Pack v2

O Material Studio exporta uma estampa local em DDS/DX10, BC7 sRGB, DXGI 99, 1024 × 1024 e nove mipmaps. O pacote v2 guarda a composição congelada e suas evidências. O Pack v1 auditado continua disponível na área de qualidade e no simulador.

## Uso no Studio

1. No ambiente do Studio, instale o codificador CPU opcional da lista com hashes. Os pacotes fixados são wheels CPython 3.11 ou mais recente para Windows e Linux x86-64.
2. Abra **Material Studio**, selecione a branca e compare os campos com a azul-marinho. Para o ensaio, selecione uma base sintética, mantenha o motivo M&M TEST 001 e ajuste a estampa.
3. Em **Produção DDS local**, use **Ajustar à região 1019** se necessário. Gere o DDS. A região admissível é `[168,856) × [16,1008)`. O backend recusa composições fora dela e verifica a igualdade RGBA fora da área enviada.
4. Inspecione os nove níveis com **Mip da última exportação**. A vista de comparação usa a base arquivada junto à exportação. A vista 3D continua genérica ou identificada pelo arquivo importado. Baixe o DDS, o Pack v2 ou o JSON de métricas.
5. Valide o ZIP localmente. Use `--reproduce` para recodificar a composição arquivada e exigir igualdade byte a byte com o DDS no pacote.

~~~powershell
rtk proxy uv pip install --python .venv/Scripts/python.exe --only-binary=:all: --require-hashes -r requirements-dds.txt
rtk proxy .venv/Scripts/python.exe -m backend.production caminho/para/MM-Pack-v2.zip
rtk proxy .venv/Scripts/python.exe -m backend.production caminho/para/MM-Pack-v2.zip --reproduce
~~~

A validação do ZIP e a leitura DDS funcionam sem o codificador. A opção de reprodução usa o wheel fixado. Com os mesmos pixels, Windows e Ubuntu via WSL produziram o mesmo DDS e o mesmo relatório de qualidade no ensaio sintético. Uma nova exportação pode produzir bytes PNG e SHA do ZIP diferentes por causa da versão da biblioteca de compressão. O verificador usa os PNGs arquivados para reproduzir o DDS. A administração da origem PS5 na aplicação segue o fluxo Windows existente.

## Contrato de arquivos

| Entrada | Conteúdo |
|---|---|
| `manifest.json` | Versão 2, referência 1019 e controle 674, fatos de máscara e UV, limites da área, procedência da base, hashes, versões, nível D e estado do PS5. |
| `base.png` | Base RGBA do ensaio, usada para conferir pixels protegidos. |
| `art.png` | Arte rasterizada pelo editor ou imagem fonte normalizada até 1024 px. A cópia normalizada pode divergir dos bytes do arquivo originalmente escolhido. |
| `composition.png` | Composição RGBA de entrada para a codificação reproduzível. |
| `stamp.dds` | DDS linear independente, com cabeçalho DX10 e nove níveis de blocos. |
| `quality.json` | SHA-256 e tamanho por nível, alfa, SSIM em preto e branco, PSNR, diferenças por canal e erro em luz linear. |

A autenticação da base 1019 exige a igualdade do SHA-256 dos pixels normalizados à base do ensaio auditado. Uma pintura genérica e uma base modificada pelo caminho de renderização recebem a classificação de base local sem autenticação. A referência à 1019 informa o perfil de compatibilidade e a área. A procedência do GLB, o shader e o conjunto UV da malha exigem evidência separada. A reprodução do pacote parte do raster arquivado, sem recompor o histórico de gestos ou de escala do editor.

A composição deve estar em sRGB. O leitor recebe o PNG que o canvas serializa, recusa perfis ICC e declarações incompatíveis de gama e primárias no fluxo direto, e normaliza o PNG para impedir dados auxiliares na exportação. A redução usa RGB em luz linear pré-multiplicado por alfa, com retorno a RGBA sRGB de alfa direto. Cada nível é reduzido a partir do Mip 0. O composto original permanece byte a byte fora do recorte na entrada do codificador. A quantização BC7 e a filtragem dos mips podem alterar amostras na borda ou fora dela na textura decodificada.

A leitura rejeita a presença de nível ou arquivo incorreto, caminhos divergentes, duplicatas, corrupção, metadados fora do esquema, hashes inconsistentes e perdas extremas de cobertura ou transparência no Mip 0. O teste de alfa extremo considera campos de pelo menos 1024 pixels com alfa abaixo de 16 ou a partir de 32 no PNG, conforme o caso. O relatório mostra os erros restantes. Maior qualidade de compressão requer avaliação por conteúdo e resolução.

O ZIP é limitado a 18 MiB e cada PNG a 5 MiB e 1024 px por eixo. O workspace mantém um arquivo por SHA do pacote e limita a uma codificação concorrente. A exportação local pode incluir pixels da base utilizada. Mantenha privados os pacotes de bases proprietárias. O fluxo trabalha com DDS independente, sem copiar ou alterar o TTPF e sem oferecer instalação no jogo.
