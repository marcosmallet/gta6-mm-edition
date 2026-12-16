# Ensaios das hipóteses de material

A análise binária da branca e da azul-marinho está em [TRACE_1019](TRACE_1019.md). `MaskTint`, `MaskFlags`, `ColorTint`, `MaskTextures`, `OverlayPreset`, `Uv`, `UvTransform`, `UvOffset` e `Shear` são observações dos registros. O `OverlayPreset` vazio não resolve a herança de `GarmentPreset`. A ordem da mistura, a semântica do seletor e a ligação com os atributos da malha seguem em aberto.

A execução de `rtk proxy .venv/Scripts/python.exe -m scripts.material_hypotheses` usa uma arte sintética e compara seis interpretações controladas. O teste mantém o alfa obrigatório em todas as versões e checa resultados RGBA distinguíveis. A opção `--output` grava as imagens calculadas em uma pasta nova.

| Hipótese | SSIM global no branco em relação ao RGB original | Diferença demonstrada |
|---|---:|---|
| RGB direto | 1,00000 | Referência RGBA preservada |
| Máscara pela luma e duas cores | 0,98709 | Cores diferentes com a mesma luma perdem distinção |
| Tint por canal | 0,90235 | A permutação preserva o número de canais e altera as cores |
| Tint multiplicativo | 0,94382 | A diminuição de intensidade difere entre R, G e B |
| Composição em camadas | 0,96690 | A máscara deixa aparecer a camada inferior |
| Paleta em três cores | 0,99708 | A luma mantém estrutura mesmo quando o RGB muda |

O alfa ficou idêntico em todos os casos. A paleta obteve SSIM alto apesar da mudança de cor, o que mostra por que é importante conferir canais e diferença de cor além desse índice global. As comparações refutam a equivalência das interpretações no ensaio. Nenhuma delas demonstra o comportamento do shader proprietário. A única confirmação que permitiria aplicá-las como regra é uma declaração autorizada de material ou um resultado observável na própria variante.
