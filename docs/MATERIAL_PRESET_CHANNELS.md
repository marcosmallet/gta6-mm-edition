# Preset, paleta e canais — 780E8D12 × 99DDD0B0

Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · controle 674 · arte sintética. Gerado por `backend/material_preset.py` a partir de `docs/TRACE_1019.md` e `docs/MATERIAL_RESEARCH.md`; nenhum nível foi elevado sem prova.

| Slot | Textura branca | Controle | Tint branca | Chaves | Editável |
|---|---|---|---|---|---|
| 0 | `F689DBDD85B0F79C` | `0` | `70D1D1D1` | 233 | não |
| 1 | `1F1E10FACFDD318B` | `0` | `35CECECE` | 86 | não |
| 2 | `981DADCFCDCBD873` | `0` | `4EBBBBBB` | 107 | não |
| 3 | `5E4C62E908A811CC` | `0` | `12AFAFB1` | 91 | não |
| 4 | `9AD9A9CD2697B2E7` | `670891C1CAFD29E3` | `0` | 1 | sim |

- Registros de camada idênticos exceto record_id, texture_hash (D).
- `ColorTint` FFDCE3E5 × FF41210E; `MaskFlags` F2 × C0 (XOR 32, bits [1, 4, 5]); `MaskScale` igual; `OverlayPreset` vazio nos dois (D).
- `GarmentPreset`/herança: desconhecido (F). Cor final **não** previsível só pelos valores brutos.
- Só o slot 4 é exclusivo (1 chave) e editável; slots 0–3 são compartilhados (233/86/107/91 chaves) e ficam intactos.

## Hipóteses de canal

| Hipótese | Evidência | Teste de falsificação |
|---|---|---|
| aux_slots_tint_mask | E | Arte sintética monocromática por canal no slot 4 e comparação com/sem máscaras auxiliares em prévia local; se a cor final não depender das MaskTints, a hipótese cai. |
| slot4_direct_rgb | E | Marcadores sintéticos R/G/B puros e cinza médio no slot 4; desvio sistemático de matiz indica tinta/preset atuando. |
| mask_flags_enable_slots | E | Correlacionar MaskFlags × nº de máscaras não nulas nas 11.171 peças da tabela local; quebra do padrão falsifica o mapeamento bit→slot. |
| garment_preset_inheritance | F | Obter declaração autorizada de preset/material da variante ou GLB/glTF com materiais; sem isso permanece F. |

