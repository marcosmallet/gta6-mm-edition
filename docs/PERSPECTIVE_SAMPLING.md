# Amostragem em perspectiva dos marcadores

Gerado por `backend/perspective_sampling.py` (arnês sintético,
evidência D; hipóteses E; `native_ready=false`). O quadrilátero
é dado em ordem geométrica tl/tr/br/bl da foto — identificar os
cantos pela cor apagaria a transformação UV. Detecção automática
do quadrilátero fica fora do escopo.

- Orientação: 32/32 corretas (4 quadriláteros × 8 transformações, exposição 0,6, ruído σ6).
- Canais: 40/40 corretas (4 quadriláteros × 10 hipóteses, exposição 0,75, ruído σ4; família direta/tint conta como correta só como `ambiguous` contendo a hipótese).
- Alfa: 28/28 corretas (4 quadriláteros × 7 hipóteses, exposição 0,75, ruído σ4).
- Portões: quadrilátero convexo, aresta mínima 48px, janela de mediana dentro da imagem; violação recusa com erro, nunca amostra inventada.

| Caso | Veredito | Classificado como | Correto |
|---|---|---|---|
| orientation: inset_aligned/identity | classified | identity | sim |
| orientation: inset_aligned/rot90_cw | classified | rot90_cw | sim |
| orientation: inset_aligned/rot180 | classified | rot180 | sim |
| orientation: inset_aligned/rot90_ccw | classified | rot90_ccw | sim |
| orientation: inset_aligned/flip_left_right | classified | flip_left_right | sim |
| orientation: inset_aligned/flip_top_bottom | classified | flip_top_bottom | sim |
| orientation: inset_aligned/transpose | classified | transpose | sim |
| orientation: inset_aligned/transverse | classified | transverse | sim |
| orientation: rotated_15deg/identity | classified | identity | sim |
| orientation: rotated_15deg/rot90_cw | classified | rot90_cw | sim |
| orientation: rotated_15deg/rot180 | classified | rot180 | sim |
| orientation: rotated_15deg/rot90_ccw | classified | rot90_ccw | sim |
| orientation: rotated_15deg/flip_left_right | classified | flip_left_right | sim |
| orientation: rotated_15deg/flip_top_bottom | classified | flip_top_bottom | sim |
| orientation: rotated_15deg/transpose | classified | transpose | sim |
| orientation: rotated_15deg/transverse | classified | transverse | sim |
| orientation: perspective_trapezoid/identity | classified | identity | sim |
| orientation: perspective_trapezoid/rot90_cw | classified | rot90_cw | sim |
| orientation: perspective_trapezoid/rot180 | classified | rot180 | sim |
| orientation: perspective_trapezoid/rot90_ccw | classified | rot90_ccw | sim |
| orientation: perspective_trapezoid/flip_left_right | classified | flip_left_right | sim |
| orientation: perspective_trapezoid/flip_top_bottom | classified | flip_top_bottom | sim |
| orientation: perspective_trapezoid/transpose | classified | transpose | sim |
| orientation: perspective_trapezoid/transverse | classified | transverse | sim |
| orientation: perspective_side/identity | classified | identity | sim |
| orientation: perspective_side/rot90_cw | classified | rot90_cw | sim |
| orientation: perspective_side/rot180 | classified | rot180 | sim |
| orientation: perspective_side/rot90_ccw | classified | rot90_ccw | sim |
| orientation: perspective_side/flip_left_right | classified | flip_left_right | sim |
| orientation: perspective_side/flip_top_bottom | classified | flip_top_bottom | sim |
| orientation: perspective_side/transpose | classified | transpose | sim |
| orientation: perspective_side/transverse | classified | transverse | sim |
| channel: inset_aligned/slot4_direct_rgb | ambiguous | None | sim |
| channel: inset_aligned/color_tint_multiply_argb | ambiguous | None | sim |
| channel: inset_aligned/color_tint_multiply_abgr | ambiguous | None | sim |
| channel: inset_aligned/grayscale_luma | classified | grayscale_luma | sim |
| channel: inset_aligned/red_mask_tinted | classified | red_mask_tinted | sim |
| channel: inset_aligned/perm_rbg | classified | perm_rbg | sim |
| channel: inset_aligned/perm_grb | classified | perm_grb | sim |
| channel: inset_aligned/perm_gbr | classified | perm_gbr | sim |
| channel: inset_aligned/perm_brg | classified | perm_brg | sim |
| channel: inset_aligned/perm_bgr | classified | perm_bgr | sim |
| channel: rotated_15deg/slot4_direct_rgb | ambiguous | None | sim |
| channel: rotated_15deg/color_tint_multiply_argb | ambiguous | None | sim |
| channel: rotated_15deg/color_tint_multiply_abgr | ambiguous | None | sim |
| channel: rotated_15deg/grayscale_luma | classified | grayscale_luma | sim |
| channel: rotated_15deg/red_mask_tinted | classified | red_mask_tinted | sim |
| channel: rotated_15deg/perm_rbg | classified | perm_rbg | sim |
| channel: rotated_15deg/perm_grb | classified | perm_grb | sim |
| channel: rotated_15deg/perm_gbr | classified | perm_gbr | sim |
| channel: rotated_15deg/perm_brg | classified | perm_brg | sim |
| channel: rotated_15deg/perm_bgr | classified | perm_bgr | sim |
| channel: perspective_trapezoid/slot4_direct_rgb | ambiguous | None | sim |
| channel: perspective_trapezoid/color_tint_multiply_argb | ambiguous | None | sim |
| channel: perspective_trapezoid/color_tint_multiply_abgr | ambiguous | None | sim |
| channel: perspective_trapezoid/grayscale_luma | classified | grayscale_luma | sim |
| channel: perspective_trapezoid/red_mask_tinted | classified | red_mask_tinted | sim |
| channel: perspective_trapezoid/perm_rbg | classified | perm_rbg | sim |
| channel: perspective_trapezoid/perm_grb | classified | perm_grb | sim |
| channel: perspective_trapezoid/perm_gbr | classified | perm_gbr | sim |
| channel: perspective_trapezoid/perm_brg | classified | perm_brg | sim |
| channel: perspective_trapezoid/perm_bgr | classified | perm_bgr | sim |
| channel: perspective_side/slot4_direct_rgb | ambiguous | None | sim |
| channel: perspective_side/color_tint_multiply_argb | ambiguous | None | sim |
| channel: perspective_side/color_tint_multiply_abgr | ambiguous | None | sim |
| channel: perspective_side/grayscale_luma | classified | grayscale_luma | sim |
| channel: perspective_side/red_mask_tinted | classified | red_mask_tinted | sim |
| channel: perspective_side/perm_rbg | classified | perm_rbg | sim |
| channel: perspective_side/perm_grb | classified | perm_grb | sim |
| channel: perspective_side/perm_gbr | classified | perm_gbr | sim |
| channel: perspective_side/perm_brg | classified | perm_brg | sim |
| channel: perspective_side/perm_bgr | classified | perm_bgr | sim |
| alpha: inset_aligned/alpha_ignored | classified | alpha_ignored | sim |
| alpha: inset_aligned/alpha_blend_srgb | classified | alpha_blend_srgb | sim |
| alpha: inset_aligned/alpha_blend_linear | classified | alpha_blend_linear | sim |
| alpha: inset_aligned/alpha_premultiplied | classified | alpha_premultiplied | sim |
| alpha: inset_aligned/alpha_cutout_half | classified | alpha_cutout_half | sim |
| alpha: inset_aligned/alpha_cutout_any | classified | alpha_cutout_any | sim |
| alpha: inset_aligned/alpha_inverted_blend | classified | alpha_inverted_blend | sim |
| alpha: rotated_15deg/alpha_ignored | classified | alpha_ignored | sim |
| alpha: rotated_15deg/alpha_blend_srgb | classified | alpha_blend_srgb | sim |
| alpha: rotated_15deg/alpha_blend_linear | classified | alpha_blend_linear | sim |
| alpha: rotated_15deg/alpha_premultiplied | classified | alpha_premultiplied | sim |
| alpha: rotated_15deg/alpha_cutout_half | classified | alpha_cutout_half | sim |
| alpha: rotated_15deg/alpha_cutout_any | classified | alpha_cutout_any | sim |
| alpha: rotated_15deg/alpha_inverted_blend | classified | alpha_inverted_blend | sim |
| alpha: perspective_trapezoid/alpha_ignored | classified | alpha_ignored | sim |
| alpha: perspective_trapezoid/alpha_blend_srgb | classified | alpha_blend_srgb | sim |
| alpha: perspective_trapezoid/alpha_blend_linear | classified | alpha_blend_linear | sim |
| alpha: perspective_trapezoid/alpha_premultiplied | classified | alpha_premultiplied | sim |
| alpha: perspective_trapezoid/alpha_cutout_half | classified | alpha_cutout_half | sim |
| alpha: perspective_trapezoid/alpha_cutout_any | classified | alpha_cutout_any | sim |
| alpha: perspective_trapezoid/alpha_inverted_blend | classified | alpha_inverted_blend | sim |
| alpha: perspective_side/alpha_ignored | classified | alpha_ignored | sim |
| alpha: perspective_side/alpha_blend_srgb | classified | alpha_blend_srgb | sim |
| alpha: perspective_side/alpha_blend_linear | classified | alpha_blend_linear | sim |
| alpha: perspective_side/alpha_premultiplied | classified | alpha_premultiplied | sim |
| alpha: perspective_side/alpha_cutout_half | classified | alpha_cutout_half | sim |
| alpha: perspective_side/alpha_cutout_any | classified | alpha_cutout_any | sim |
| alpha: perspective_side/alpha_inverted_blend | classified | alpha_inverted_blend | sim |

