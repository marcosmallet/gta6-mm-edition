# Robustez de captura do marcador de alfa (slot 4)

O classificador de alfa ajusta um sombreamento escalar único: absorve exposição pura, mas ganhos de balanço de branco por canal (1,25/1,0/0,70) fazem as 7 hipóteses serem recusadas. `backend/alpha_capture_robustness.py` adiciona a via com ganho por canal (`classify_per_channel_gain`), mesmos portões (`ambiguous` margem < 6, `incompatible` RMSE > 20), como fallback opt-in da sessão conjunta (`alpha_gain_fallback=True`, veredito cru em `alpha_raw`).

## Arnês sintético (7 hipóteses por cenário)

| Cenário | Via crua corretas | Ganho/canal corretas | Menor margem (ganho) |
|---|---|---|---|
| `clean` | 7/7 | 7/7 | 15.34 |
| `exposure_0.5` | 7/7 | 7/7 | 7.67 |
| `white_balance` | 0/7 | 7/7 | 17.276 |
| `white_balance_exposure` | 2/7 | 7/7 | 10.365 |
| `gamma_1.4` | 6/7 | 6/7 | 3.761 |
| `gamma_0.7` | 5/7 | 5/7 | 0.139 |
| `offset_30_clip` | 6/7 | 6/7 | 3.464 |
| `noise_4` | 7/7 | 7/7 | 11.933 |

Balanço de branco é recuperado exatamente (RMSE ≈ 0, margem ≥ 10 mesmo com exposição 0,6 combinada) e nenhuma hipótese errada vence em cenário algum. Gamma/offset não são corrigidos: a margem encolhe e o veredito vira `ambiguous` (recusa honesta), nunca classificação inventada. Ganho por canal apaga a assinatura de tinta/base, por isso a via crua segue primária. Evidência D (local, sintética); hipóteses seguem E; `native_ready=false`; controle 674 intacto.
