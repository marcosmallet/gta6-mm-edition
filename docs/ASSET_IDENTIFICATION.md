# Como interpretar o catálogo

| Campo | Significado |
|---|---|
| ID | Chave local do SQLite. Pode mudar ao trocar de área de trabalho. |
| Origem | Caminho relativo ao diretório escolhido. |
| Plataforma | Perfil PS5 configurado. A extensão, sozinha, não comprova a plataforma. |
| Hash dos arquivos soltos | SHA-256 do conteúdo até 32 MiB. Difere dos identificadores internos da RAGE. |
| Tipo | Triagem por extensão. Uma classificação como textura, modelo, metadados ou arquivo continua hipotética até inspeção. |
| Formato e resolução | Decodificação por Pillow para imagens válidas, considerando a orientação EXIF. |
| Mipmaps | Para DDS aceito, contagem declarada no cabeçalho, com nível principal quando a contagem é zero. A visualização utiliza apenas esse nível. |
| Pontuação | Ordem heurística explicada em [Investigação](SHIRT_DISCOVERY.md). Não representa probabilidade. |

Combine parte do nome e do caminho com resolução no formato `1024x1024`, favorito ou trecho hexadecimal do SHA-256. As páginas contêm até 24 registros. Resultados sem prévia podem indicar formato proprietário, limite de tamanho, corrupção ou codec indisponível.

Compare R, G, B e A individualmente antes de editar. Um canal alfa com estruturas complexas pode carregar outras informações. Não deduza a função de um canal pela aparência. Procure a referência do material ao recurso na ferramenta de origem e anote qual variante a utiliza.

A seleção para ZIP admite até 24 imagens, com até 128 MiB de conteúdo PNG. O ZIP reúne cópias de visualização sem EXIF e serve apenas à inspeção local. Não distribua essas imagens. Elas não preservam compressão DDS, mipmaps, perfil de cor ou metadados do jogo. Use a exportação da personalização separadamente.
