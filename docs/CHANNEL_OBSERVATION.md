# Observação de canais — classificador dos marcadores R/G/B

Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · controle 674 · arte sintética. Gerado por `backend/channel_observation.py`; ferramenta D, hipóteses E, nenhum nível elevado.

Dada a cor observada dos 6 patches do slot 4, o classificador ajusta um fator escalar de sombreamento/exposição por hipótese e compara RMSE (0–255). Recusa concluir se a melhor hipótese tem RMSE > 20 (`incompatible`), faixa dinâmica < 40 entre patches (fundo uniforme de quadrilátero errado caberia em qualquer hipótese com sombreamento baixo) ou margem < 6 para a segunda (`ambiguous`).

## Separabilidade (observação perfeita, sombreamento livre)

| Hipótese | Veredito | Rival mais próximo | RMSE do rival |
|---|---|---|---|
| `slot4_direct_rgb` | ambiguous | `color_tint_multiply_abgr` | 2.675 |
| `color_tint_multiply_argb` | ambiguous | `slot4_direct_rgb` | 2.364 |
| `color_tint_multiply_abgr` | ambiguous | `slot4_direct_rgb` | 2.364 |
| `grayscale_luma` | classified | `color_tint_multiply_abgr` | 79.297 |
| `red_mask_tinted` | classified | `grayscale_luma` | 84.148 |
| `perm_rbg` | classified | `grayscale_luma` | 91.51 |
| `perm_grb` | classified | `grayscale_luma` | 91.51 |
| `perm_gbr` | classified | `grayscale_luma` | 91.51 |
| `perm_brg` | classified | `grayscale_luma` | 91.51 |
| `perm_bgr` | classified | `grayscale_luma` | 91.51 |

- `ColorTint` da branca (`FFDCE3E5`) é quase neutro: `slot4_direct_rgb` e as hipóteses de tint diferem por RMSE ≈2,4–2,7 após ajustar o sombreamento — **inseparáveis** com estes marcadores e exposição livre. O classificador devolve `ambiguous` para essa família.
- Desvio máximo direto × tint: 35.0/255 por canal (branco). Sob qualquer uma das duas, a foto RGB é preservada a ±14% de escurecimento quase neutro.
- Cinza/máscara R/permutações se separam por RMSE ≥79: uma observação limpa falsifica ou confirma essas famílias.
- Separar direto × tint exige referência de exposição conhecida ou declaração de material; não editar o controle 674 para isso. `native_ready=false`.

