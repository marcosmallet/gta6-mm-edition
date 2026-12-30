# Robustez de captura do marcador de orientação

Evidência D (ferramenta local, arte sintética). O classificador cru de cantos (`backend/uv_orientation.py`, distâncias RGB absolutas) recusa uma captura perfeita apenas escurecida: exposição 0,55 já é `incompatible` nas 8 transformações. `backend/capture_robustness.py` adiciona classificação por cromaticidade (invariante a exposição/gamma) e amostragem por mediana da região do canto. `native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

## Arnês sintético (8 transformações por cenário)

| Cenário | Cru: certo/recusa/errado | Cromaticidade+mediana: certo/recusa/errado |
|---|---|---|
| exposure_0.5 | 0/8/0 | 8/0/0 |
| exposure_0.35 | 0/8/0 | 8/0/0 |
| noise_sigma40 | 8/0/0 | 8/0/0 |
| jpeg_q30 | 8/0/0 | 8/0/0 |
| blur_down64 | 8/0/0 | 8/0/0 |
| monochrome | 0/8/0 | 0/8/0 |

## Limites honestos

- Cromaticidade apaga intensidade e tint: serve só para orientação. Sob hipótese monocromática todos os cantos viram cinza e o veredito é `incompatible` — nunca uma orientação deduzida de luminância.
- Canto com soma RGB < 30 recusa (`incompatible`): cromaticidade de canto quase preto é instável sob ruído.
- Na sessão conjunta o uso é opt-in (`chromaticity_fallback=True`) e só entra quando o cru recusa; o veredito cru fica registrado ao lado.
