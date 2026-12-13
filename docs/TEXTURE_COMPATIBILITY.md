# Imagens no GTA VI · compatibilidade por destino · 12/12/2026

Perfil informado e registrado anteriormente no Studio. PS5 nativo, PPSA38500 01.002.002, firmware 13.60 informado, PKG no SSD M.2, modo história offline. A [escala A–F](evidence-matrix.md) mede a proximidade da prova. A evidência da interface não se transfere à roupa.

| Formato | Evidência | Limite para este projeto |
|---|---|---|
| PNG e JPEG | [VI-Patch](VI_PATCH_CODE_AUDIT.md) lê capas externas e converte em RGBA 128². | Só o seletor de rádio tem evidência visual direta de usuário. |
| DDS, BC7 sRGB, TTPF | [OpenRage](https://github.com/ragetools/openrage/blob/5f5c0d5dd/README.md#L171) e [TTPF Viewer](https://github.com/paryzius/ttpf-viewer) permitem editar ou verificar no PC. | A [prova anterior](runtime-report.md) preservou 674 e alterou apenas 1019 em 1.716 pares. Não atesta renderização. |
| TT62 | [LeonidaID](LEONIDAID_CODE_AUDIT.md) descreve pacotes do telefone. | Não foi encontrado conversor público para uma foto escolhida pelo usuário na .002. |
| RPF9 | [ShadowMount+ #239](https://github.com/drakmor/ShadowMountPlus/issues/239) relata SIGBUS ao redirecionar RPF original no perfil próximo. | Não há teste de roupa nessa issue. Não extrapolar automaticamente a TTPF. |
| YTD | Referência histórica para dicionários de texturas. | Nenhuma ponte demonstrada para esta estampa no PS5. |

## Alternativas no mundo do jogo

| Ideia | O que falta |
|---|---|
| Porta-retrato na casa ou foto no quebra-sol do carro | Evidência de um objeto com imagem substituível isoladamente. Um material compartilhado repetiria a foto em locais imprevistos. |
| Adesivo ou pintura exclusiva de um veículo | Importação de imagem pessoal no modo história e vínculo com um veículo específico. |
| Cartaz, mural ou outdoor | Canal documentado de substituição, identificação de repetições e controle de privacidade. Menos adequado a fotos familiares. |
| Camiseta branca | A [entrada 1019](COLOR.md) está preparada em PC. A seleção em tempo de execução permanece sem suporte demonstrado. |
| Telefone, menu ou carregamento | São imagens de interface. O telefone preserva melhor a sensação de que a foto pertence ao personagem. |

Não localizei importador oficial de fotos pessoais para esses destinos no modo história. A [galeria da Rockstar](https://www.rockstargames.com/VI/launch-gallery) não estabelece essa capacidade. O [SDK ScriptHook](https://github.com/modpapi/scripthook-vi/blob/d19b57468378d7272b20da71fdc5cc53b72175fc/README.md#L527-L547) descreve desenho 2D e ressalva que seus renderizadores PS5 ignoram imagens. A extensão de um desses recursos à roupa continua hipotética.
