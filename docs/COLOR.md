# Teste de cores em 12/12/2026

A candidata é a [Drip Drops Mascot branca, chave 4215264C](https://github.com/NotHGM/gta6-hash-database/blob/66a512b7943ac226c3d1a6764b65f2f2eeac1410/data/save/items.tsv#L4055). O nome vem da comunidade. A tabela local 0x2040000 contém uma única chave que referencia a textura 9AD9A9CD2697B2E7. O valor decimal aparece uma vez também no XML 0x1900000. Isso deixa em aberto outros usos no jogo.

A peça tem a mesma cor de tecido e as mesmas quatro primeiras máscaras da Vice City branca E5EBEF7F. O quinto MaskTint é zero na Drip Drops e FF212121 na Vice City. MaskFlags difere entre elas (F2 e 72 em hexadecimal). A aparência da textura extraída motivou o ensaio. O significado dos flags no material ainda precisa de confirmação.

## Reprodução local

Com a origem, o manifesto verificado, o OpenRage e os dois XML locais disponíveis, executar `rtk proxy .venv\Scripts\python.exe -m scripts.probe_color` na raiz do projeto. Cada execução cria outra pasta rgb-* e consome cerca de 2,6 GB no HD. O painel Camiseta Vice City exibe a comparação mais recente aprovada.

## Resultado

Em rgb-fee46041e161, a entrada 1019 de decorations_3_3.ttpf foi substituída em cópia e reaberta. O formato BC7 sRGB, a resolução 1024 × 1024, os nove níveis declarados e os metadados listados das 1.716 entradas permaneceram iguais. Ambos os arquivos medem 2.592.739.328 bytes. O SHA-256 da origem bateu com o manifesto.

Na resolução principal, não houve diferenças fora do retângulo [168, 16, 856, 1008) nem nos dois vizinhos 1018 e 1020. As cinco amostras de cor coincidiram. A compressão produziu diferenças pequenas no restante da arte, com erro máximo de alfa de 1 em 255. A auditoria posterior comparou os nove níveis em blocos BC7 nos DDS. Não houve avaliação visual de cada nível menor no personagem.

## Verificação integral da cópia RGB

Com a origem e a pasta privada do teste no HD, executar na raiz do projeto.

~~~powershell
rtk proxy .venv\Scripts\python.exe -m scripts.audit_shirt
rtk proxy .venv\Scripts\python.exe -m scripts.shirt_bundle
~~~

Em 12/12/2026 a CLI exportou 1.716 arquivos DDS do original e 1.716 da cópia, sem falhas de leitura. O ensaio verificou os hashes dos pacotes e a cobertura dos índices 0 a 1715. Os hashes SHA-256 de 1.715 pares de DDS coincidiram, inclusive o da camiseta azul-marinho (674). A [identificação das duas variantes](ALTERNATIVAS.md) continua baseada na tabela local e nos catálogos da comunidade.

Só o arquivo 1019.dds mudou. As duas exportações têm cabeçalho DDS DX10, BC7 sRGB e nove níveis quadrados de 1024 a 4 pixels. O script verificou o tamanho de cada nível pela quantidade de blocos BC7 e comparou os hashes de cada faixa. Todos os nove níveis diferiram na entrada 1019. Esse resultado mede a diferença na saída do leitor do OpenRage. Não comprova como o jogo interpreta os níveis nem a aparência de perto ou de longe.

As exportações ficam em diretórios temporários no HD. A evidência audit-dds.json fica junto ao teste. O painel mostra o resultado histórico associado aos dois hashes. O leitor não acessa o console.

## Pacote de arte

O MM-TEST-001.zip gerado contém apenas stamp.png, com 688 × 992 pixels, e manifest.json. O desenho sintético foi criado em tela limpa para excluir os canais de cor invisíveis da textura original. A substituição do retângulo, inclusive dos pixels transparentes, sobre a base local reproduziu todos os bytes RGBA do PNG de teste de 1024 × 1024. O primeiro ZIP verificado tem 23.740 bytes. Trata-se de um formato interno de arte, sem instalador ou compatibilidade de carregamento no PS5. Não transferir o ZIP ao aparelho.

A prévia é um recorte sobre branco. Não houve envio ao console. Para avançar, verificar compatibilidade de carregamento e restauração na versão nativa, depois conferir posição, leitura, cores, distância e outras roupas no jogo com a arte sintética antes de usar fotos.
