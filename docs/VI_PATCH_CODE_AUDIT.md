# VI-Patch · auditoria de imagens externas · 12/12/2026

**Achado principal.** O [README da revisão 64766a7](https://github.com/ZiZc3/VI-Patch/blob/64766a734ec364fa145f398bd0591a240f75b9a4/README.md#L51-L55) descreve capas por playlist no seletor de rádio do carro. A versão alvo aparece na [matriz do autor](https://github.com/ZiZc3/VI-Patch/blob/64766a734ec364fa145f398bd0591a240f75b9a4/README.md#L7-L12). A funcionalidade de rádio não está disponível só com o XML. A documentação distingue reprodução e apresentação dos nomes e capas, que dependem de um recurso adicional. Isto não é um guia de instalação.

## Evidências de código

| Fonte | Resultado |
|---|---|
| [Leitor da release](https://github.com/ZiZc3/VI-Patch/blob/v1.9.5/src/radio/player/vi_radio.c#L171-L197) | Decodificação de PNG e JPEG. A leitura exige tamanho positivo e estritamente inferior a 16 MiB. |
| [Conversão](https://github.com/ZiZc3/VI-Patch/blob/v1.9.5/src/radio/player/vi_radio.c#L198-L217) | Recorta no centro pelo menor lado, calcula médias de pixels e produz 128 × 128 RGBA. Uma cópia derivada é gravada em disco. A dimensão do desenho final na TV pode ser menor. |
| [Seleção](https://github.com/ZiZc3/VI-Patch/blob/v1.9.5/src/radio/player/vi_radio.c#L221-L255) | Procura nomes de capa conhecidos e pode escolher outra imagem da pasta na ausência deles. Evitar misturar imagens pessoais com música. |
| [Catálogo](https://github.com/ZiZc3/VI-Patch/blob/64766a734ec364fa145f398bd0591a240f75b9a4/src/PPSA38500.xml#L136-L145) | As trocas de personagem descritas usam aparência e trajes próprios. O [PR 248](https://github.com/ZiZc3/VI-Patch/pull/248) trata de falhas de modelos e persistência de roupas na .001. Não documenta importação de fotos. |

No recorte examinado de vipatch.c, patches.h, PPSA38500.xml e do leitor de rádio não foi identificada uma interface para substituir o DDS 1019. A [release v1.9.5](https://github.com/ZiZc3/VI-Patch/releases/tag/v1.9.5) e a [main](https://github.com/ZiZc3/VI-Patch/compare/v1.9.5...64766a734ec364fa145f398bd0591a240f75b9a4) diferem por dois commits. As linhas da conversão acima pertencem à tag. A auditoria é de fonte pública, sem atestar correspondência entre código e binário.

## Evidências em console

- [#192, retorno do autor do relato](https://github.com/ZiZc3/VI-Patch/issues/192#issuecomment-7447688647) e [#205](https://github.com/ZiZc3/VI-Patch/issues/205) descrevem capas visíveis e alternáveis em português brasileiro na 01.002.001. Os nomes continuaram com falhas. São relatos relacionados, não duas confirmações independentes.
- [#169](https://github.com/ZiZc3/VI-Patch/issues/169) cita 01.002.002 com firmware 9.60 e tentativa via XML. Não comprova imagem na .002 nem falha na combinação correta.
- [#222](https://github.com/ZiZc3/VI-Patch/issues/222) menciona imagens visíveis sem áudio. [#204](https://github.com/ZiZc3/VI-Patch/issues/204) e [PR 228](https://github.com/ZiZc3/VI-Patch/pull/228) discutem bibliotecas organizadas só em álbuns. [#253](https://github.com/ZiZc3/VI-Patch/issues/253) registra instabilidade de reprodução. Não se presumiu incorporação dos PRs à release.

**Conclusão B para a roda de rádio em outra revisão.** Não há confirmação equivalente para o painel físico do carro, para fotos no mundo 3D ou para o perfil completo do projeto.
