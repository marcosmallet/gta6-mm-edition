# Marcador e classificador do canal alfa (slot 4)

Evidência D (ferramenta local, arte sintética). A semântica do alfa da entrada 1019 segue F; as 7 hipóteses abaixo são E e nenhuma é elevada por este documento. `native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

- Marcador 6×2 magenta/ciano × alfa 0/51/102/153/204/255 só no slot 4, em DDS BC7 sRGB 1024×1024 com 9 mipmaps (1398244 bytes); read-back RGBA nos centros (mips ≥ 64) com erro máximo 1 (tolerância 1). Não entra no M&M Pack v2.
- O classificador ajusta sombreamento e cor de base por mínimos quadrados em cada hipótese e recusa concluir: `ambiguous` se a margem RMSE < 6, `incompatible` se o melhor RMSE > 20.

## Separabilidade sintética (base 225/228/230, sombreamento 0,8)

| Hipótese simulada | Veredito | Margem RMSE p/ 2ª |
|---|---|---|
| `alpha_ignored` | classified | 34.0 |
| `alpha_blend_srgb` | classified | 15.459 |
| `alpha_blend_linear` | classified | 17.417 |
| `alpha_premultiplied` | classified | 17.882 |
| `alpha_cutout_half` | classified | 27.144 |
| `alpha_cutout_any` | classified | 41.581 |
| `alpha_inverted_blend` | classified | 63.635 |

Sem família inseparável: a menor margem passa de 15 RMSE, contra ≈2,4–2,7 da família direta/tint dos canais RGB. Uma observação autorizada dos 12 patches decide a semântica do alfa — e, com ela, se a arte precisa de fundo sob a transparência, de alfa binário ou de pré-multiplicação. Até lá, hipóteses seguem E e a integração nativa ainda não implementada.
