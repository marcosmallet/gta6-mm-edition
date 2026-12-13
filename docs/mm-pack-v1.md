# M&M Pack v1

## Finalidade

Pacote privado do Studio para M&M TEST 001 na Drip Drops Mascot branca. O arquivo de trabalho é `MM-TEST-001-v1.zip`. O ZIP de arte anterior, `MM-TEST-001.zip`, permanece separado. O formato v1 não é um instalador para PS5, um arquivo TT62 ou uma extensão habilitada pelo LeonidaID. Não publicar o DDS nem transferir o ZIP ao aparelho.

~~~text
mm-pack/
  manifest.json
  textures/9AD9A9CD2697B2E7.dds
  previews/preview.png
  validation/hashes.json
  validation/audit.json
  rollback/manifest.json
~~~

## Dados e integridade

- O manifesto usa schema_version 1, título PPSA38500 e lista restrita à versão 01.002.002. O campo source_tTPF_path aponta para data/ttdb/peds/decorations_3_3.ttpf. A versão é o alvo de teste. Os hashes descrevem arquivos do HD local.
- A entrada 1019 usa a chave de textura 9AD9A9CD2697B2E7 e o item 4215264C, garment_s01_tshirtcrewneck_mr1_012_060. A referência azul-marinho é 674, chave 670891C1CAFD29E3 e item 34428AA7.
- source_sha256 identifica o TTPF de origem. replacement_sha256 identifica o DDS substituto inteiro. O relatório conserva também os hashes do TTPF experimental, do DDS branco original e do DDS azul-marinho.
- A área permitida é [168, 16, 856, 1008), com limites direito e inferior exclusivos. O canal alfa da imagem decodificada ocupa [205, 225, 819, 800). Há 695.526 pixels transparentes, 352.321 opacos e 729 parciais. A prévia usa um fundo branco.
- O DDS DX10 tem uma imagem BC7_UNORM_SRGB, formato DXGI 99. Os nove níveis quadrados medem 1024, 512, 256, 128, 64, 32, 16, 8 e 4 pixels. Cada nível tem SHA-256 próprio calculado sobre os blocos BC7, sem o cabeçalho.
- O ZIP usa ordem fixa, entradas sem compressão, metadados estáveis e JSON UTF-8 canônico. created_at fixa em UTC o instante do ativo aprovado da revisão, preservado a cada reconstrução. Não representa a hora de execução do simulador.
- hashes.json cobre os cinco arquivos restantes. O recibo externo `MM-TEST-001-v1.sha256.json` cobre todos os seis arquivos, inclusive hashes.json, e o ZIP completo. O recibo serve para conferência. O validador usa os valores de confiança da aplicação e reconstrói o ZIP em memória para comparação integral.
- O limite é 2 MiB. A lista de seis nomes é fechada. Caminhos externos, caminhos relativos extras, nomes duplicados, links, entradas comprimidas, tamanhos divergentes, campos extras e metadados adulterados são recusados. O servidor não extrai o ZIP para caminhos fornecidos pelo arquivo.
- O marcador contains_personal_media precisa ser falso. Além disso, o DDS precisa coincidir com o SHA-256 da arte sintética aprovada. Fotos renomeadas e pacotes com hashes recalculados não passam. O DDS de teste pode preservar valores de cor em pixels invisíveis da base. Manter o pacote fora do Git e de diretórios compartilhados.

## Reproduzir com os relatórios existentes

A partir da raiz do projeto e com o HD da prova RGB conectado, use o segundo comando para reconstruir. O primeiro é necessário apenas para gerar novamente o relatório independente.

~~~powershell
rtk proxy .venv\Scripts\python.exe -m scripts.viewer_check
rtk proxy .venv\Scripts\python.exe -m scripts.build_mm_pack
~~~

O módulo opcional espera o executável Windows x64 do [TTPF Viewer 0.6.0](https://github.com/paryzius/ttpf-viewer/releases/tag/v0.6.0) em `D:\GTA6\MM-transfer\ttpf-viewer-0.6.0.exe` com SHA-256 `a36b2d9477ff15c43d723f3efbd88e91baa538b47f6584f8e941259fa78af25d`. O Studio não baixa executáveis. O módulo compara as exportações independentes, usa subpastas temporárias exclusivas e salva viewer-check.json ao lado da prova. Uma execução incompleta bloqueia a construção até a conferência terminar com sucesso. Sem relatório disponível, a construção local registra a segunda leitura como pendente.

O construtor exige as evidências anteriores de [cor e auditoria](COLOR.md), consulta a CLI verificada do OpenRage 0.2.0, compara os descritores ETPF e exporta somente 674 e 1019 em cada TTPF. A leitura adicional segue o [layout documentado do Viewer](https://github.com/paryzius/ttpf-viewer/blob/1da9dd83e45ef097ee46d92e122e75848e8aae5e/docs/shared.md) e as tabelas de [descritores](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/crates/io/or-io/src/gta6/ttpf.rs#L340-L355) e [chaves](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/crates/io/or-io/src/gta6/ttpf.rs#L1371-L1377) do OpenRage. A listagem do Viewer não fornece a chave de nome. O código confere a chave separadamente na tabela ETPF. Não há leitura do executável do jogo.

A revisão com os dois leitores produziu 1.435.629 bytes com SHA-256 `92c11e9f5f1fd0a584e5366db31cbb4463f50dad168b63fda809c4733f6da4a5`. Qualquer mudança na arte, baseline ou serialização exige nova validação explícita.
