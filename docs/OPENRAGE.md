# OpenRage CLI v0.2.0

A [release oficial](https://github.com/ragetools/openrage/releases/tag/v0.2.0) distribui `openrage-0.2.0-windows-x64.zip`. SHA-256 do ZIP conforme GitHub e scripts/tools.py

```text
0633b85f68acd25ee7643c19adfbb73c0c30a5cf9fac6d1a364e8dc1305926fa
```

O [guia da tag](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/docs/guides/GTA_VI_Modding.md) e o [código da CLI](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/crates/tools/or-cli/src/rpf9.rs#L86-L97) são a referência da integração. O [guia em main](https://github.com/ragetools/openrage/blob/main/docs/guides/GTA_VI_Modding.md) pode mudar. Conferir o auxílio local antes de trocar de versão. Exemplos PowerShell para consulta manual, com variáveis de caminho apontando para arquivos válidos do usuário.

```powershell
$cli = "$env:LOCALAPPDATA\MMStudio\tools\openrage-0.2.0-windows-x64\openrage-cli.exe"
& $cli --help
& $cli rpf9 --help
& $cli ttpf --help
& $cli rpf9 list $arquivo --json
& $cli rpf9 list $arquivo $interno --json
& $cli rpf9 find $origem --name outline
& $cli rpf9 find $origem --hash $hashConhecido
& $cli rpf9 find $origem --kind resource
& $cli rpf9 catalogue peds $arquivo
```

As consultas RPF9 dependem de um contexto autorizado da própria versão. Se o leitor recusar a tabela, registrar a falha e parar. Não tentar outro jogo, extrair segredos ou alterar proteções. A opção `--names` de RPF9 recebe uma pasta de nomes. O catálogo de personagens em TSV associa kits a modelos quando os metadados são legíveis.

Em [list](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/crates/tools/or-cli/src/rpf9.rs#L311-L334), JSON retorna antes da navegação textual de `--nested`. Consultar cada nível por caminho interno. Cada linha do array contém index, name, hash, name32, start, stored, real, cipher e kind. Preservar hashes como texto. Não confundir identificador do jogo e SHA-256 de integridade.

## Extração seletiva e avaliação de cópia

São recursos externos, sujeitos à disponibilidade dos dados. Usar uma pasta de saída nova dentro do workspace, nunca dentro do jogo. O índice deve vir da listagem. A consulta info pode ler todo o pacote e a substituição pode gerar outro pacote do mesmo porte. Verificar espaço antes.

```powershell
& $cli rpf9 extract $arquivo $saida --entry $entrada
& $cli ttpf info $pacote
& $cli ttpf export $pacote $saida --format png --index $indice
& $cli ttpf export $pacote $saida --format dds --index $indice
```

O [código TTPF](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/crates/tools/or-cli/src/ttpf.rs#L1099-L1128) exporta o nível principal em PNG e os níveis lidos em DDS. O [substituidor](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/crates/tools/or-cli/src/gta6_texture_replace.rs) aceita PNG e DDS. Somente após confirmar textura 2D isolada, dimensões, compressão, alfa e mipmaps, o teste externo em cópia descartável tem a sintaxe abaixo. Usar o marcador sintético e um novo caminho de saída.

```powershell
& $cli ttpf replace $pacote "#$indice" $testePNG -o $novaCopia
& $cli ttpf info $novaCopia
& $cli ttpf export $novaCopia $conferencia --format dds --index $indice
```

Comparar dimensões, formato, níveis, canais e conteúdo das demais entradas. Uma recompressão pode alterar pixels. Não instalar essa cópia. O [README](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/README.md#L112) usa .#td para dicionários e .ptd no PS5. O desktop mostra dicionários e modelos. Um PTD não deve ser renomeado para TTPF. A [biblioteca Rust](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/crates/io/or-io/src/gta6/ttpf_write.rs) trata a organização física da imagem no pacote. Sem amostra da camiseta não há ida e volta PTD comprovada.
