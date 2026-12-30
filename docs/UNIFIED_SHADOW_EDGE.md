# Borda de sombra do marcador unificado

Metade da peça na sombra (sol pela janela, sombra do braço/parede) é um degrau de iluminação ao longo de uma reta — degradação que gradiente, radial, blob local e dobra periódica não representam (medido: profundidade 0,3 já deixa o espacial+radial em RMSE ~10 ambíguo, 0,5 em ~15–20; distorção de lente barril só derruba em k = −0,3). Modelo: fator `1 + a·σ((d − offset)/softness)` compondo multiplicativamente com gradiente+radial, penalidade por `a²`. A busca tria (θ passo 15°, offset −0,3–0,3 passo 0,1, suavidade 0,01/0,03/0,08) só na melhor combinação sem sombra, refina (θ, offset, suavidade) e roda a classificação completa nos finalistas; o resgate exige pronto, RMSE ≤60% do sem sombra e |a| ≥0,1, senão vale o veredito sem sombra.

Arnês sintético (3 verdades × 5 casos, nível de observação): prontos sem resgate 3/15, com resgate 14/15, WRONG 0.

| Verdade | Caso | Sem sombra (RMSE) | Com resgate (RMSE) | θ/offset/suavidade | a |
|---|---|---|---|---|---|
| identity/slot4_direct_rgb/alpha_blend_srgb | limpo | 0.0 | 0.0 | — | 0.0 |
| identity/slot4_direct_rgb/alpha_blend_srgb | sombra_0.3_0graus | 8.897 | 1.86 | 0.0°/0.0/0.01 | -0.2747 |
| identity/slot4_direct_rgb/alpha_blend_srgb | sombra_0.5_45graus | 19.738 | 2.852 | 50.0°/0.1/0.01 | -0.4922 |
| identity/slot4_direct_rgb/alpha_blend_srgb | sombra_0.5_90graus_suave | 10.334 | 10.334 | — | 0.0 |
| identity/slot4_direct_rgb/alpha_blend_srgb | sombra_0.4_30+gradiente | 12.08 | 2.972 | 30.0°/0.0/0.02 | -0.3964 |
| rot90_cw/perm_grb/alpha_blend_linear | limpo | 0.059 | 0.059 | — | 0.0 |
| rot90_cw/perm_grb/alpha_blend_linear | sombra_0.3_0graus | 8.693 | 1.866 | 345.0°/0.025/0.01 | -0.2896 |
| rot90_cw/perm_grb/alpha_blend_linear | sombra_0.5_45graus | 19.628 | 2.871 | 45.0°/0.1/0.01 | -0.5067 |
| rot90_cw/perm_grb/alpha_blend_linear | sombra_0.5_90graus_suave | 14.211 | 3.152 | 90.0°/-0.125/0.03 | -0.383 |
| rot90_cw/perm_grb/alpha_blend_linear | sombra_0.4_30+gradiente | 11.777 | 2.858 | 30.0°/0.0/0.02 | -0.4023 |
| flip_top_bottom/grayscale_luma/alpha_ignored | limpo | 0.0 | 0.0 | — | 0.0 |
| flip_top_bottom/grayscale_luma/alpha_ignored | sombra_0.3_0graus | 7.936 | 2.238 | 0.0°/0.0/0.02 | -0.3074 |
| flip_top_bottom/grayscale_luma/alpha_ignored | sombra_0.5_45graus | 18.398 | 3.191 | 45.0°/0.1/0.01 | -0.5032 |
| flip_top_bottom/grayscale_luma/alpha_ignored | sombra_0.5_90graus_suave | 6.297 | 3.414 | 85.0°/-0.125/0.05 | -0.269 |
| flip_top_bottom/grayscale_luma/alpha_ignored | sombra_0.4_30+gradiente | 12.132 | 3.229 | 30.0°/0.0/0.02 | -0.4046 |

## Borda de sombra + gamma de captura (resgate conjunto)

Foto real vem com gamma junto, e sombra+gamma recusava no resgate acima (medido: sombra 0,5/45° + gamma 0,65/1,3, RMSE 17–23 nas 3 verdades, sem WRONG). (gamma, θ, offset, suavidade) são triados juntos: grade grosseira de ln(gamma) ±0,2–0,6 passo 0,2 × grade (θ, offset, suavidade) nos alfas plausíveis (o da melhor combinação radial + par blend sRGB/linear), refino de gamma e da borda, classificação completa na observação corrigida. Aceitação exige pronto, RMSE ≤60% do radial, |a| ≥0,1, score penalizado por |ln gamma| ≤5 e saturação da observação original ≤10%. Integração à cascata fica para ciclo futuro, após medir o custo sem sombra+gamma.

Arnês sintético (3 verdades × gamma 0.65/1.3, sombra 0,5/45°): prontos com resgate conjunto 6/6, WRONG 0.

| Verdade | Gamma | Gamma estimado | RMSE | Aceito |
|---|---|---|---|---|
| identity/slot4_direct_rgb/alpha_blend_srgb | 0.65 | 0.6538 | 2.849 | True |
| identity/slot4_direct_rgb/alpha_blend_srgb | 1.3 | 1.284 | 2.896 | True |
| rot90_cw/perm_grb/alpha_blend_linear | 0.65 | 0.6538 | 2.869 | True |
| rot90_cw/perm_grb/alpha_blend_linear | 1.3 | 1.284 | 2.911 | True |
| flip_top_bottom/grayscale_luma/alpha_ignored | 0.65 | 0.6538 | 3.197 | True |
| flip_top_bottom/grayscale_luma/alpha_ignored | 1.3 | 1.284 | 3.2 | True |

Limite: se a melhor combinação sem sombra já tiver a transformação errada, a triagem não resgata. Evidência D (local, sintética); hipóteses seguem E e `native_ready=false`. Alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.
