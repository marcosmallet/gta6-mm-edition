# Compatibilidade por plataforma

- **Windows x64** é o ambiente do Studio e da CLI selecionada. O programa gráfico completo do OpenRage é opcional.
- **PS5 PPSA38500 01.002.002** é o perfil confirmado pelo ShadowMount+ [na consulta de 12/12/2026](PS5_LOADING.md). A revisão 01.002.001 é a referência anterior. O [perfil](https://github.com/ragetools/openrage/blob/v0.2.0/crates/title/or-title/src/game/profiles.rs#L486) reconhece o Title ID e o [estudo das plataformas](https://github.com/ragetools/openrage/blob/v0.2.0/docs/direction/GTA_VI_Platforms_Plan.md#L22) cita essa versão. O nome de um eboot.bin isolado não comprova a origem. O firmware 13.60 não foi verificado no aparelho.
- **Xbox Series 1.0.2.1 em Windows** aparece no [loader oficial do OpenRage](https://github.com/ragetools/openrage/blob/v0.2.0/README.md#L74-L83) com uma DLL carregada pelo emulador. Esse componente não atende ao PS5 nativo.
- **Outras builds** precisam de nova análise. Não extrapolar hashes, formatos, suporte de shaders ou comportamento de montagem.

Os [limites específicos da plataforma](https://github.com/ragetools/openrage/blob/v0.2.0/docs/features/GTA_VI_Builds.md#L7-L19) incluem shaders PS5 recusados e substituição de imagem em pacote PS5 restrita a 2D com o mesmo layout. O leitor diferencia a plataforma pelo arquivo. Os pares de RPF do PS5 são arquivos independentes, sem necessidade de concatená-los.
