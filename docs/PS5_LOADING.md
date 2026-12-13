# Carregamento no PS5 em 12/12/2026

**Decisão** · Manter o ensaio 1019 no HD. A documentação localizada cobre sobreposição genérica, edição e gerenciamento de arquivos. Ainda falta uma demonstração reproduzível de que a versão nativa de GTA VI em questão lê um pacote TTPF substituído, usa a entrada na camiseta e retorna ao original após a remoção da modificação.

## Evidências consultadas

| Projeto | Licença | O que está documentado |
|---|---|---|
| [ShadowMountPlus original](https://github.com/drakmor/ShadowMountPlus/blob/9655b9d8c757c2b937ccc36a89f0e391d299dcde/README.md#L191-L200) | GPL v3 | O instalador web identifica pastas de backport com fakelib. A cópia contendo somente a textura experimental não corresponde a esse fluxo. Não substituir um backport existente. |
| [ShadowMountPlus, revisão alternativa](https://github.com/PS5-Exploits/ShadowMountPlus/blob/98c524890176c7b474fcb03387bec88c4a559861/README.md#L175-L181) | GPL v3 | Redirecionamento de arquivos em determinados pacotes instalados. Não identifica a versão instalada pelo usuário e não comprova leitura do TTPF. |
| [Akeno](https://github.com/YTDxDAkeno/AKENO-PS5-MOD-MANAGER/blob/097a3e05e5951cfe2c8c71858813b32a36ce79d4/README.md#L7-L14) | GPL v3 | Testes parciais no firmware 12.20. O autor ainda não valida a instalação em hardware. |
| [PS5Mods Manager](https://github.com/BRGZ3/PS5Mods-manager/blob/bb970c026f53e1ea731df8cac9b7b7a5ddc94303/README.md#L9-L27) | MIT | Instala arquivos no diretório do jogo e oferece backup. Não comprova compatibilidade com o material da camiseta. |
| [TTPF Studio](https://github.com/woreksami/ttpf-studio/blob/a2fe110d8e7aeb8ed3be37c365c75078a408c089/README.md#L63) | MIT | Autor registra PS5 como não testado. |
| [OpenRage](https://github.com/ragetools/openrage/blob/5f5c0d5dd4e38c6938434a289377b9694ededafc/README.md#L90-L96) | MIT | Carregamento por emulador de Xbox. A [prova RGB](COLOR.md) usou a CLI 0.2.0 no PC. |

Não houve instalação, transferência ou execução de ferramentas no PS5. Nenhum código dos projetos foi incorporado nesta etapa.

## Identificação sem alterações

A foto das informações do jogo mostra versão 1.002.002, 221,2 GB e SSD M.2. A consulta autorizada em 12/12/2026 confirmou ShadowMount+ 1.7beta12, PPSA38500, 01.002.002, origem pkg e installed_pkg verdadeiro, sem diretório de backport listado. O firmware 13.60 permanece informado pelo usuário. A consulta não verificou o hash do TTPF remoto. Os testes em disco continuam vinculados aos hashes do manifesto original, sem atribuição retroativa de versão.

Foram usadas somente as consultas version e games/info da [API da beta12](https://github.com/drakmor/ShadowMountPlus/blob/cef1579a496240f14d0aad28397b02f283a25b7a/docs/api.md#L48-L64). A [definição dos campos](https://github.com/drakmor/ShadowMountPlus/blob/cef1579a496240f14d0aad28397b02f283a25b7a/docs/openapi.yaml#L2217-L2237) distingue pacote, pasta e imagem. O Studio exibe o registro histórico local console-profile.json no HD. Não consulta o console automaticamente. Alterar a versão do perfil remove a declaração de aprovação anterior.

**Risco de falha na inicialização** · A [beta12, GPL v3](https://github.com/drakmor/ShadowMountPlus/blob/cef1579a496240f14d0aad28397b02f283a25b7a/README.md#L265-L272) documenta redirecionamento por NSFS para pacotes instalados. Na [issue 239](https://github.com/drakmor/ShadowMountPlus/issues/239), aberta na consulta, um usuário com PPSA38500 em pacote, firmware 13.60 e a mesma beta relata SIGBUS repetido ao redirecionar um RPF original. O relato não estabelece a revisão do jogo nem testa TTPF. Não foi localizada correção demonstrada para esta combinação. Não redirecionar o arquivo de teste.

No Studio, abra Conexão PS5 e expanda Conferir versão por arquivo local. Se já disponível, selecione um param.json com titleId e contentVersion ou um [registro individual do ShadowMount+](https://github.com/drakmor/ShadowMountPlus/blob/9655b9d8c757c2b937ccc36a89f0e391d299dcde/docs/api.md#L208-L224) com title_id e version. O navegador lê no máximo 1 MiB, sem envio ou persistência. O resultado é uma conferência do perfil. A versão base pode diferir da atualização ativa. A presença de backport_path não comprova ativação.

## Restauração local

Executar `rtk proxy .venv\Scripts\python.exe -m scripts.rehearse_restore` apenas com o HD conectado e o ensaio RGB disponível. O script verifica o manifesto e os PSO, lê os arquivos, grava a cópia experimental em um temporário, guarda os blocos originais divergentes em outro e confere o SHA-256 antes e depois de restaurar. Os temporários são descartados ao fechar. Somente o relatório restore-check.json permanece junto ao ensaio. O Studio mostra o resultado histórico vinculado aos hashes daquela validação.

O teste rgb-fee46041e161 recuperou 23 blocos de 64 KiB, total de 1.507.328 bytes de dados temporários de restauração. O arquivo completo de 2.592.739.328 bytes voltou ao SHA-256 do manifesto. Essas contagens usam blocos de comparação do script e não representam o número de texturas. Esse ensaio não constitui backup persistente nem comprova recuperação no console.

Para uma futura homologação seguir [o protocolo offline](PS5_VALIDATION.md). A identificação do ambiente por si só não libera a instalação.
