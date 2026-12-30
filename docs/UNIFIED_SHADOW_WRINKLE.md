# Resgate conjunto sombra+dobra do marcador unificado

Evidência D (ferramenta local, arte sintética). Metade da peça na sombra (degrau de iluminação) e dobras do tecido (sombreamento periódico) coexistem na foto real; medido, o espacial+radial fica em RMSE 22–26 sem leitura e cada resgate isolado recusa, enquanto os dois termos juntos nos parâmetros verdadeiros leem prontos (RMSE 3,6–3,8). A busca é alternada — grade de sombra (a semente do topo já é a borda verdadeira mesmo com a dobra presente), grade fina de dobra com a sombra fixa, refinos alternados — com parada antecipada na bacia e expansão de alfa se ela não aparece. Aceitação exige os dois portões ao mesmo tempo (pronto, RMSE ≤60% do radial, |a| ≥0,1, amplitude ≥0,05): foto só com dobra ou só com sombra não é aceita aqui. Com gamma de captura junto, o sem gamma recusa com finalistas perto da verdade; varrer ln(gamma) sobre eles (~2,5 s) acha o gamma e a observação corrigida aceita nos mesmos portões + score penalizado ≤5 e saturação original ≤10% (sombra+dobra+gamma 0,65 medido: gamma estimado 0,6703, RMSE 3,637, score 4,437). A varredura também percorre as hipóteses de alfa: com gamma 1,3 o radial escolhe alfa errado e preso a ele o score era 12,288 sem prometer bacia; varrendo o alfa, gamma estimado 1,3165, RMSE 3,599, score 4,149, zero WRONG — e o mesmo gamma 1,3 aceita nas outras duas verdades do arnês (rot90/blend_linear: gamma 1,284, RMSE 3,696, score 4,196, 382 s; flip/alpha_ignored: gamma 1,284, RMSE 3,884, score 4,384, 151 s).

Arnês: 0/6 prontos sem resgate, 6/6 com o resgate conjunto, 0 WRONG.

| Verdade | Caso | RMSE radial | RMSE resgate | Pronto | Amplitude | shadow_a | Julgamento |
|---|---|---:|---:|---|---:|---:|---|
| identity/slot4_direct_rgb/alpha_blend_srgb | sombra_0.5_45+dobra_0.2_f5_30 | 24.17 | 3.629 | sim | 0.1997 | -0.4928 | {'transform': 'ok', 'channel': 'family-ok', 'alpha': 'ok'} |
| identity/slot4_direct_rgb/alpha_blend_srgb | sombra_0.4_38+dobra_0.18_f4.7_52_fora_da_grade | 19.332 | 3.403 | sim | 0.1746 | -0.3539 | {'transform': 'ok', 'channel': 'family-ok', 'alpha': 'ok'} |
| rot90_cw/perm_grb/alpha_blend_linear | sombra_0.5_45+dobra_0.2_f5_30 | 25.826 | 3.631 | sim | 0.2011 | -0.5059 | {'transform': 'ok', 'channel': 'ok', 'alpha': 'ok'} |
| rot90_cw/perm_grb/alpha_blend_linear | sombra_0.4_38+dobra_0.18_f4.7_52_fora_da_grade | 17.185 | 4.503 | sim | 0.1412 | -0.3519 | {'transform': 'ok', 'channel': 'ok', 'alpha': 'ok'} |
| flip_top_bottom/grayscale_luma/alpha_ignored | sombra_0.5_45+dobra_0.2_f5_30 | 22.108 | 3.843 | sim | 0.1945 | -0.5008 | {'transform': 'ok', 'channel': 'ok', 'alpha': 'ok'} |
| flip_top_bottom/grayscale_luma/alpha_ignored | sombra_0.4_38+dobra_0.18_f4.7_52_fora_da_grade | 15.591 | 4.337 | sim | 0.1232 | -0.4337 | {'transform': 'ok', 'channel': 'ok', 'alpha': 'ok'} |

Arnês sombra+dobra+gamma: 4/4 prontos com o resgate conjunto com gamma, 0 WRONG.

| Verdade | Gamma | RMSE radial | RMSE resgate | Gamma estimado | Score | Pronto | Julgamento |
|---|---:|---:|---:|---:|---:|---|---|
| identity/slot4_direct_rgb/alpha_blend_srgb | 0.65 | 21.76 | 3.637 | 0.6703 | 4.437 | sim | {'transform': 'ok', 'channel': 'family-ok', 'alpha': 'ok'} |
| identity/slot4_direct_rgb/alpha_blend_srgb | 1.3 | 27.602 | 3.599 | 1.3165 | 4.149 | sim | {'transform': 'ok', 'channel': 'family-ok', 'alpha': 'ok'} |
| rot90_cw/perm_grb/alpha_blend_linear | 1.3 | 29.775 | 3.696 | 1.284 | 4.196 | sim | {'transform': 'ok', 'channel': 'ok', 'alpha': 'ok'} |
| flip_top_bottom/grayscale_luma/alpha_ignored | 1.3 | 25.603 | 3.884 | 1.284 | 4.384 | sim | {'transform': 'ok', 'channel': 'ok', 'alpha': 'ok'} |

Hipóteses seguem E; `native_ready=false`; controle 674 intacto.

