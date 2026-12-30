# Dobra de tecido do marcador unificado

Dobras do tecido produzem sombreamento periódico ao longo de uma direção — degradação realista que gradiente, radial e blob local não modelam (blur/JPEG/downscale, medidos, não afetam a mediana nos centros). Modelo: fator `1 + a·sen(2πf·d) + b·cos(2πf·d)` compondo multiplicativamente com gradiente+radial, penalidade por `a² + b²`. A bacia em (f, θ) é estreita (errar f por 0,5 ou θ por 15° devolve RMSE ~10–15), então a busca tria uma grade fina (f 1–7 passo 0,25; θ passo 15°, com refino local) só na melhor combinação sem dobra e roda a classificação completa nos finalistas; o resgate exige pronto, RMSE ≤60% do sem dobra e amplitude ≥0,05, senão vale o veredito sem dobra.

Arnês sintético (3 verdades × 5 casos, nível de observação): prontos sem resgate 3/15, com resgate 15/15, WRONG 0.

| Verdade | Caso | Sem dobra (RMSE) | Com resgate (RMSE) | f/θ ajustados | Amplitude |
|---|---|---|---|---|---|
| identity/slot4_direct_rgb/alpha_blend_srgb | limpo | 0.0 | 0.0 | — | 0.0 |
| identity/slot4_direct_rgb/alpha_blend_srgb | dobra_0.15_f6 | 12.159 | 1.898 | 6.0/0.0° | 0.156 |
| identity/slot4_direct_rgb/alpha_blend_srgb | dobra_0.2_f5_30graus | 20.0 | 2.249 | 5.0/30.0° | 0.2002 |
| identity/slot4_direct_rgb/alpha_blend_srgb | dobra_0.25_f3_90graus | 16.911 | 2.608 | 3.0/90.0° | 0.2193 |
| identity/slot4_direct_rgb/alpha_blend_srgb | dobra_0.2_f4_45+gradiente | 16.086 | 2.795 | 4.0/45.0° | 0.1968 |
| rot90_cw/perm_grb/alpha_blend_linear | limpo | 0.059 | 0.059 | — | 0.0 |
| rot90_cw/perm_grb/alpha_blend_linear | dobra_0.15_f6 | 10.685 | 1.74 | 6.0/0.0° | 0.1432 |
| rot90_cw/perm_grb/alpha_blend_linear | dobra_0.2_f5_30graus | 16.428 | 2.117 | 5.0/30.0° | 0.2015 |
| rot90_cw/perm_grb/alpha_blend_linear | dobra_0.25_f3_90graus | 25.557 | 2.498 | 3.0/90.0° | 0.2564 |
| rot90_cw/perm_grb/alpha_blend_linear | dobra_0.2_f4_45+gradiente | 19.92 | 3.25 | 4.0/45.0° | 0.201 |
| flip_top_bottom/grayscale_luma/alpha_ignored | limpo | 0.0 | 0.0 | — | 0.0 |
| flip_top_bottom/grayscale_luma/alpha_ignored | dobra_0.15_f6 | 10.304 | 2.036 | 5.95/0.0° | 0.1432 |
| flip_top_bottom/grayscale_luma/alpha_ignored | dobra_0.2_f5_30graus | 17.483 | 2.363 | 5.0/30.0° | 0.1957 |
| flip_top_bottom/grayscale_luma/alpha_ignored | dobra_0.25_f3_90graus | 17.162 | 3.152 | 3.0/90.0° | 0.2458 |
| flip_top_bottom/grayscale_luma/alpha_ignored | dobra_0.2_f4_45+gradiente | 19.441 | 3.028 | 4.0/45.0° | 0.2023 |

## Dobra + gamma de captura (resgate conjunto)

Foto de tecido vem com gamma junto, e dobra+gamma recusava no resgate acima. O RMSE radial em função do gamma é plano sob dobra (mínimo no gamma errado, alfa trocado compensando), então (gamma, f, θ) são triados juntos: grade grosseira de ln(gamma) ±0,2–0,6 passo 0,2 × grade fina (f, θ) nos alfas plausíveis (o da melhor combinação radial + par blend sRGB/linear), refino de gamma e (f, θ), classificação completa na observação corrigida. Aceitação exige pronto, RMSE ≤60% do radial, amplitude ≥0,05, score penalizado por |ln gamma| ≤5 e saturação da observação original ≤10%.

Arnês sintético (3 verdades × gamma 0.65/1.3, dobra 0,2 f5/30°): prontos com resgate conjunto 6/6, WRONG 0.

| Verdade | Gamma | Gamma estimado | RMSE | Aceito |
|---|---|---|---|---|
| identity/slot4_direct_rgb/alpha_blend_srgb | 0.65 | 0.6538 | 2.231 | True |
| identity/slot4_direct_rgb/alpha_blend_srgb | 1.3 | 1.3165 | 2.228 | True |
| rot90_cw/perm_grb/alpha_blend_linear | 0.65 | 0.6538 | 2.116 | True |
| rot90_cw/perm_grb/alpha_blend_linear | 1.3 | 1.284 | 2.159 | True |
| flip_top_bottom/grayscale_luma/alpha_ignored | 0.65 | 0.6538 | 2.36 | True |
| flip_top_bottom/grayscale_luma/alpha_ignored | 1.3 | 1.284 | 2.392 | True |

Limite: se a melhor combinação sem dobra já tiver a transformação errada, a triagem não resgata. Hipóteses seguem E; `native_ready=false`; controle 674 intacto.

