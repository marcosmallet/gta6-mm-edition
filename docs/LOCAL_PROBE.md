# Leitura do SSD M.2 e ensaio de contorno

## Origem e escopo

O usuário autorizou baixar nove TTPF de personagens e os RPF auxiliares via FTP da cópia em execução. A operação usou LIST e RETR. A seleção fechada está em scripts/copy_assets.py. Destino em D:\GTA6\PPSA38500 e evidências privadas em D:\GTA6\MM-transfer. A primeira transferência não incluiu eboot.bin, credenciais, saves ou pacote completo de instalação. O servidor web permanece no loopback. A pasta de projetos existente foi mantida no perfil local. O conteúdo dos jogos e as miniaturas ficaram fora do Git.

Cada arquivo tem o tamanho conferido com a listagem FTP. O script calcula SHA-256 durante a recepção, sincroniza o destino e relê o arquivo para conferir o hash antes de publicar a cópia local. O manifesto registra o resultado em manifest.json. O PS5 não forneceu um hash independente. Não se pode afirmar autenticidade pelo hash local. O script de cópia não deve ser iniciado de novo sem autorização. Não execute duas instâncias concorrentes.

## Resultado da transferência

14 arquivos, 26.158.101.392 bytes. A listagem de tamanhos no PS5 permaneceu igual ao fim da transferência. Os nove TTPF apresentaram 38.988 entradas e 38.987 hashes distintos, com 9.162 nomes associados pelo vocabulário. A chave da candidata 912 apareceu uma única vez. Os cinco RPF estão no HD, mas não foram abertos pela CLI. O manifesto, o relatório analysis.json e a lista outline.json ficam na pasta privada de evidências. O Studio usa a origem do HD e mostra a comparação em Camiseta Vice City. Os 5.498 recortes são a seleção de imagens com transparência dentre 5.994 entradas analisadas dos quatro pacotes de decorações.

## Investigação local

O adaptador indexa as linhas da saída de ttpf info da CLI verificada, conserva os hashes e confronta a listagem com o vocabulário de nomes. O índice é mantido em archives.sqlite. As linhas da CLI são separadas do catálogo físico. Uma inferência pelo vocabulário pode falhar. O filtro do Explorador aceita tipo BC7, resolução, nome ou hash. Scripts de análise local para a pasta configurada, sem FTP, na raiz do projeto.

~~~powershell
rtk proxy .venv\Scripts\python.exe -m scripts.inspect_assets
rtk proxy .venv\Scripts\python.exe -m scripts.scan_decals
rtk proxy powershell -NoProfile -ExecutionPolicy Bypass -File scripts\read_labels.ps1 -Folder D:\GTA6\MM-transfer\candidates\decorations_2_3
rtk proxy .venv\Scripts\python.exe -m scripts.match_outline
~~~

A consulta de RPF foi recusada pelo OpenRage sem contexto adicional da mesma versão. Não foi usado outro método de abertura. A triagem TTPF independeu da leitura de RPF.

O recorte seletivo abrange os quatro pacotes decorations, texturas sRGB e BC7 de pelo menos 512 pixels em ambas as dimensões. Uma imagem temporária por processo é decodificada de cada vez. O classificador descarta campos quase vazios e quase opacos e pequenas regiões. Guarda JPEGs reduzidos, notas e painéis. O OCR do Windows foi usado em cada uma das quatro pastas. Alguns logotipos são difíceis para ele. A entrada 912 foi encontrada por inspeção visual. A hipótese revisada aparece em primeiro lugar por curadoria explícita, independentemente da pontuação. A comparação de silhuetas usa interseção sobre união de imagens de contraste normalizadas. A segunda maior semelhança foi 0,2476. Isto não exclui uma variante em outro pacote, com outra composição ou que reutilize a mesma textura.

## Hipótese em avaliação

O arquivo data/ttdb/peds/decorations_2_3.ttpf, entrada decimal 912, hash_8F380686FBCCDD56, contém VICE sobre CITY, em contorno com sombra deslocada. A textura é BC7 UNORM, 1024 × 1024, com nove mipmaps. Muitos pixels opacos têm RGBA (0,128,0,255). Verde e alfa podem atuar como máscara. Não se pode inferir a cor mostrada pelo material nem prometer uma foto colorida. A ligação com o Jason, o item da loja, a variante azul e outros usos do recurso permanece incerta.

## Ensaio isolado no HD

scripts/probe_outline.py foi executado uma vez. O ensaio exige o perfil e a entrada observados. Não substitui o arquivo de origem. Emite uma nova pasta probe com nome aleatório e escreve uma cópia completa de 2,63 GB que não deve ser distribuída. O editor geral continua limitando a escrita de TTPF a 256 MiB. O script permite testar somente este caso com estrutura e região verificadas.

Foi usada tinta verde uniforme e o desenho M&M TEST 001 no alfa, em lugar da arte de contorno. A região foi [44,168,980,856] com bordas finais exclusivas. Os arquivos privados do ensaio estão em D:\GTA6\MM-transfer\probe-cd23b694fd8a. Abra comparison.png para comparar os PNGs decodificados sobre branco e validation.json para as métricas. O arquivo test.ttpf não é um instalador.

- Tamanho do original e da cópia de teste de 2.631.540.736 bytes.
- A CLI voltou a abrir o arquivo, preservou os metadados listados das 1.728 entradas e relatou nove mipmaps. A comparação de pixels foi feita no mip principal.
- Nas entradas 911 e 913, PNGs decodificados idênticos. Não houve comparação pixel a pixel das demais entradas nem de todos os mips.
- Na entrada 912, nenhuma alteração RGBA fora da caixa. A recompressão BC7 produziu erro médio absoluto no alfa de 0,0302 em 255 e máximo de 10, em relação à arte de teste.
- SHA-256 da origem após a operação igual ao do recebimento. O pacote de teste tem hash próprio e permanece apenas no HD.
- Nenhum envio ao console. A referência visual da loja foi confirmada posteriormente. Faltam ligação do recurso à roupa, evidência de carregamento e restauração em PS5 nativo.

## Segunda consulta autorizada · 12/12/2026

Após autorização específica, eboot.bin foi copiado separadamente para a pasta da origem. O recibo local eboot-receipt.json registra 195.234.072 bytes e o SHA-256 conferido na releitura. O manifesto inicial permanece com 14 arquivos. O binário foi passado somente como entrada para o OpenRage, sem execução. O resultado privado está em catalogue-result.json.

O comando rpf9 catalogue peds com --exe da CLI oficial 0.2.0 retornou código 1 e nenhuma linha de catálogo em common.rpf, data.rpf, textures.rpf, textures_concat.rpf e pack/story000/story000.rpf. A listagem JSON de textures.rpf com o mesmo executável confirmou a recusa. A CLI não reconheceu o executável para fornecer o contexto da leitura. Isso não demonstra corrupção nem estabelece a causa. Não foram tentados contornos. A consulta não estabeleceu a associação da roupa à entrada 912. A configuração padrão de executável no Studio permanece vazia para não registrar a combinação como funcional.
