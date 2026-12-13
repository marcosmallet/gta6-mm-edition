# Inventário incremental no HD externo

1. Em Configuração, aponte a origem para uma pasta dedicada da sua cópia autorizada ou para uma pasta com imagens exportadas. Evite apontar para Documentos ou outra pasta geral. A varredura inclui subpastas.
2. Escolha uma área de trabalho local separada da origem, fora de sincronizadores. Uma unidade externa atende às duas funções em pastas distintas. Mantenha mais de 64 MiB livres, além do espaço para o catálogo, miniaturas e projetos.
3. Inicie a indexação. Cancele se precisar desconectar o HD e espere o estado de execução terminar. Ao reconectar, indique a mesma pasta e repita a indexação. Se o Windows mudar a letra da unidade, o catálogo tratará o caminho como outra origem.

O inventário de arquivos soltos usa `catalog.sqlite3` na área de trabalho. O estágio de consulta ao conteúdo de arquivos proprietários é separado e está descrito em [OpenRage](OPENRAGE.md). Os arquivos .ttpf são classificados como textura e as listagens internas passam pelo adaptador OpenRage. A extensão .rpf é apenas uma pista de contêiner. O inventário de disco não lê entradas internas.

## Custo e consistência

- Um leitor percorre os arquivos e ignora links, pontos de nova análise do Windows e pastas .git. Em unidades com arquivos sob demanda, copie apenas a seleção autorizada para uma pasta local comum.
- Até 32 MiB por arquivo, calcula SHA-256. Acima disso, registra somente metadados do sistema de arquivos. Assim, um contêiner de dezenas de gigabytes fica no HD. A primeira passagem ainda pode ler muitos arquivos pequenos.
- PNG, JPEG e DDS aceitos pelo Pillow recebem assinatura visual se tiverem até 16.777.216 pixels. O limite também vale para a referência. Miniaturas de até 256 px são criadas na primeira consulta.
- Os lotes são gravados a cada 32 arquivos ou após cerca de um segundo, entre arquivos. Cancelar preserva o que já foi lido. A retomada revisita os caminhos e reutiliza registros com tamanho e data de modificação idênticos. Só uma varredura integral sem falha de leitura exclui registros ausentes.
- Uma alteração com mesmo tamanho e data pode escapar do índice. A visualização completa e a exportação recalculam o SHA-256 e recusam divergências. Nesse caso atualize a data da cópia de trabalho ou reindexe em outra área. Preserve os originais.
- Ajuste `$env:MM_CACHE_MIB = '32'` ou `$env:MM_IMAGE_JOBS = '1'` no PowerShell antes de iniciar. O padrão permite 64 MiB de miniaturas (1 a 512) e duas operações de imagem simultâneas (1 a 4), além do leitor. A rota DELETE `/api/catalog/cache` descarta as miniaturas de todas as origens desta área. O SQLite pode reutilizar o espaço sem reduzir imediatamente o arquivo.
- Favoritos e candidatos ficam vinculados à origem. A escolha manual do candidato é removida quando o arquivo muda. Não troque a configuração durante a varredura.

## Verificação

Na raiz, rode `rtk proxy .venv\Scripts\python.exe -m pytest -q tests/test_catalog.py`. A suíte cria imagens e contêineres fictícios temporários. Não conecta ao PS5 nem depende da instalação do jogo.
