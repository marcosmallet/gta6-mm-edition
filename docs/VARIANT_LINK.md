# Vínculo variante 4215264C → kit/estado → drawable

Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · controle 674 · arte sintética. Gerado por `backend/variant_link.py` a partir de `docs/TRACE_1019.md` e `docs/LOCAL_KIT_SEARCH.md`; nenhum nível foi elevado sem prova.

| Etapa | De | Para | Estado | Evidência | Fonte |
|---|---|---|---|---|---|
| item_variant | `item:4215264C` | `variant:branca-060` | confirmed | D | docs/TRACE_1019.md (0x2040000.pso) |
| layer_record | `variant:branca-060` | `record:780E8D12` | confirmed | D | docs/TRACE_1019.md (0x1900000.pso) |
| category | `record:780E8D12` | `category:B7174333` | confirmed | D | docs/TRACE_1019.md (JOAAT TShirts) |
| kit_state | `category:B7174333` | `—` | unknown | F | docs/TRACE_1019.md (0x14C0000/0x17C0000.pso) |
| drawable | `kit_state:desconhecido` | `—` | unknown | F | docs/LOCAL_KIT_SEARCH.md |
| lod_slots_shader_uv | `drawable:desconhecido` | `—` | unknown | F | docs/REMAINING_BLOCKERS.md |
| texture_entry | `record:780E8D12` | `entry:decorations_3_3.ttpf#1019` | confirmed | D | docs/TRACE_1019.md (ETPF) |

Confirmados: 4 · candidatos: 0 · desconhecidos: 3. Pronto para integração nativa: não.

## Bloqueios

- kit_state: Ramos 74D6FEC5 e C5703B23 dependem de contexto; nenhum campo liga um ramo a 4215264C. GarmentPreset por herança pendente.
- drawable: Candidato de família tshirtcrewneck_mr1_012_regular_cc_un_short_full+hi aparece em outro registro, sem vínculo à 1019; DrawableName=0 nos registros da variante.
- lod_slots_shader_uv: Sem GLB/glTF autorizado da variante: LOD, primitivas, shader final e conjunto UV (Uv=1 ≠ TEXCOORD_1 comprovado) em aberto.

## Simetria do controle 674

Diferenças branca × azul-marinho: record_id, texture_hash (esperado: record_id, texture_hash; simétrico: sim).

Próxima evidência que mudaria o estado: catálogo de kits ou GLB/glTF autorizado ligando 4215264C a drawable, LOD, slots, shader e conjunto UV — ou registro de GarmentPreset/herança que resolva o ramo de categoria.

