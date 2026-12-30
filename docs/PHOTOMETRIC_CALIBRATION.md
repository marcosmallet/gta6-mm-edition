# Calibração fotométrica dos patches R/G/B

Evidência D (ferramenta local, arte sintética). Normaliza os 6 patches do slot 4 pelas âncoras neutras black/gray128/white antes de `backend/channel_observation.py`, corrigindo exposição, balanço de branco e lift de preto aproximadamente afins. `native_ready=false`. Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

## Portões de qualidade (recusa = `calibration_unreliable`)

- Faixa dinâmica white-black < 60 em algum canal.
- Branco clipado (canal em 255): ganho real desconhecido.
- Preto esmagado (todos os canais em 0): offset desconhecido.
- Resíduo do gray128 normalizado > 12: suspeita de gamma/tone mapping fora do modelo afim.

## Limite honesto

Normalizar por canal apaga a assinatura de tinta por canal: direto × tint da branca seguem inseparáveis e nunca devem ser separados por esta via. A calibração recupera a separação cinza/máscara R/permutações sob distorção fotométrica, que sem ela degrada para RMSE próximo ou além do limiar de `incompatible`.

## Varredura sintética (RMSE bruto → calibrado)

| Distorção | Hipótese | Bruto | Calibrado |
|---|---|---|---|
| leve | `slot4_direct_rgb` | ambiguous (RMSE 5.597) | ambiguous (RMSE 0.0) |
| leve | `grayscale_luma` | classified (RMSE 6.225) | classified (RMSE 0.003) |
| leve | `perm_bgr` | classified (RMSE 7.23) | classified (RMSE 0.0) |
| leve | `red_mask_tinted` | classified (RMSE 6.747) | classified (RMSE 2.675) |
| moderada | `slot4_direct_rgb` | ambiguous (RMSE 16.451) | ambiguous (RMSE 0.0) |
| moderada | `grayscale_luma` | classified (RMSE 15.681) | classified (RMSE 0.003) |
| moderada | `perm_bgr` | classified (RMSE 18.19) | classified (RMSE 0.0) |
| moderada | `red_mask_tinted` | classified (RMSE 16.88) | classified (RMSE 2.675) |
| forte | `slot4_direct_rgb` | incompatible (RMSE 29.035) | ambiguous (RMSE 0.0) |
| forte | `grayscale_luma` | incompatible (RMSE 26.406) | classified (RMSE 0.003) |
| forte | `perm_bgr` | incompatible (RMSE 30.66) | classified (RMSE 0.0) |
| forte | `red_mask_tinted` | incompatible (RMSE 28.579) | classified (RMSE 2.675) |

Uso: `evaluate(patches)` devolve classificação bruta, calibração e classificação calibrada; a sessão conjunta aceita `calibrate_patches=True` e só usa o caminho calibrado quando os portões passam.
