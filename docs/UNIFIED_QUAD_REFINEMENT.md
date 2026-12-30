# Refino do quadrilátero do marcador unificado

Erro de marcação do quadrilátero geométrico tem um penhasco: até ~6% da aresta classifica, além disso os centros cruzam para o patch vizinho e a leitura vira `incompatible`. O refino procura quadrilátero melhor perto do marcado (deslocamento ≤20% da menor aresta) minimizando um escore rápido do modelo conjunto (warp 256×256 + estatísticas suficientes; blend linear aproximado por sRGB só no escore, piso ~12 RMSE). O refinado só é usado se o escore cair a ≤60% do inicial e o veredito continua sendo o da cascata completa. Quadrilátero refinado não é geometria verdadeira: há platô de RMSE baixo e o erro de canto pode seguir de dezenas de px — ele só alinha os centros de amostragem.

Arnês sintético (3 verdades × 5 perturbações, foto em perspectiva, exposição 0,85, ruído 3): prontos antes 0/15, depois 15/15.

| Verdade | Perturbação | Antes (RMSE) | Depois (RMSE) |
|---|---|---|---|
| identity/slot4_direct_rgb/alpha_blend_srgb | shift40 | incompatible (65.55) | ambiguous (0.41) |
| identity/slot4_direct_rgb/alpha_blend_srgb | shift-40+30 | incompatible (52.62) | ambiguous (0.24) |
| identity/slot4_direct_rgb/alpha_blend_srgb | scale0.85 | incompatible (27.77) | ambiguous (0.23) |
| identity/slot4_direct_rgb/alpha_blend_srgb | scale1.15 | incompatible (25.09) | ambiguous (0.27) |
| identity/slot4_direct_rgb/alpha_blend_srgb | corner60 | ambiguous (12.08) | ambiguous (0.23) |
| rot90_cw/perm_grb/alpha_blend_linear | shift40 | incompatible (69.55) | classified (0.49) |
| rot90_cw/perm_grb/alpha_blend_linear | shift-40+30 | incompatible (49.99) | classified (1.04) |
| rot90_cw/perm_grb/alpha_blend_linear | scale0.85 | incompatible (23.33) | classified (0.65) |
| rot90_cw/perm_grb/alpha_blend_linear | scale1.15 | incompatible (38.67) | classified (0.82) |
| rot90_cw/perm_grb/alpha_blend_linear | corner60 | incompatible (32.42) | classified (0.58) |
| flip_top_bottom/grayscale_luma/alpha_ignored | shift40 | incompatible (38.61) | classified (0.53) |
| flip_top_bottom/grayscale_luma/alpha_ignored | shift-40+30 | incompatible (51.69) | classified (0.98) |
| flip_top_bottom/grayscale_luma/alpha_ignored | scale0.85 | incompatible (27.87) | classified (0.76) |
| flip_top_bottom/grayscale_luma/alpha_ignored | scale1.15 | incompatible (29.7) | classified (0.55) |
| flip_top_bottom/grayscale_luma/alpha_ignored | corner60 | incompatible (35.62) | classified (1.12) |

Controles negativos medidos: fundo uniforme e quadrilátero longe do marcador seguem não prontos após o refino (sem marcador inventado); foto com gamma 0,65 + deslocamento de 40 px tem o quadrilátero recuperado pelo refino e segue para a cascata, que decide. Hipóteses seguem E; `native_ready=false`; controle 674 intacto.

