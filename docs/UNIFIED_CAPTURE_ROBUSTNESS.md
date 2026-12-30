# Robustez de captura do marcador unificado (ganho/offset)

Evidência D (ferramenta local, arte sintética). O classificador escalar de `unified_marker` confunde RGB direto com tint sob balanço de branco e aproxima-se do limiar de recusa; `backend/unified_capture_robustness.py` ajusta ganho e offset por canal sobre o compósito nas mesmas 560 combinações, com portões de plausibilidade. Gamma não é ajustado (imitaria blend sRGB × linear); a tolerância a ele é medida. Degenerescências sob ganho livre: direto × tint e `grayscale_luma` × `red_mask_tinted` — canal ambíguo só dentro da família, transformação e alfa resolvidos. Hipóteses seguem E; `native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

Arnês sintético: 7 combinações representativas por cenário; contagens de transformação/alfa resolvidos e corretos e canal correto ou ambíguo só na família.

| Cenário | Robusto T/A/C | Escalar T/A/C | RMSE máx. robusto | RMSE máx. escalar |
|---|---|---|---|---|
| limpo | 7/7/7 | 7/7/7 | 0.09 | 0.02 |
| balanco_branco | 7/7/7 | 7/5/6 | 0.09 | 16.55 |
| balanco_forte | 7/7/7 | 0/0/4 | 1.10 | 30.45 |
| balanco_offset | 7/7/7 | 7/5/5 | 0.95 | 15.15 |
| balanco_gamma_ruido | 7/7/7 | 7/5/5 | 3.83 | 13.20 |
| gamma_085 | 7/7/7 | 7/7/7 | 4.08 | 4.54 |

Uma foto futura com balanço de branco automático passa a ser classificável sem assumir ganho igual nos três canais; nenhuma dimensão é elevada sem a fonte registrada da observação.
