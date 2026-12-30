# Sessão conjunta de observação (orientação + canais)

Evidência D (ferramenta local, arte sintética). Une `backend/uv_orientation.py` e `backend/channel_observation.py` num veredito único com proveniência obrigatória. `native_ready=false`; nenhum veredito eleva evidência sozinho. Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

## Regras

- Proveniência completa é pré-requisito: fonte, variante, entrada 1019, controle 674 intacto, arte sintética, quem e quando registrou. Sem ela: `blocked_provenance`.
- Qualquer classificador `incompatible` ⇒ sessão `incompatible`.
- `ready_for_review` exige orientação classificada e canal classificado — ou ambíguo restrito à família direta/tint (`slot4_direct_rgb`, `color_tint_multiply_argb/abgr`), que é inseparável com sombreamento livre e preserva a foto RGB a ±14% de escurecimento quase neutro.
- Ambiguidade fora da família ou orientação ambígua ⇒ `inconclusive`.

## Auto-teste sintético (identidade + direto)

- Orientação: `classified` (identity, margem 721.25).
- Canal: `ambiguous` (candidatos: slot4_direct_rgb, color_tint_multiply_abgr, color_tint_multiply_argb).
- Sessão: `ready_for_review` (ambiguidade de família: true).

Uma captura futura autorizada entra por `evaluate()` com os cantos e patches amostrados, ou por `evaluate_photo()` direto de fotos não alinhadas (imagem + quadrilátero geométrico tl/tr/br/bl por marcador, amostragem em perspectiva com fallbacks de captura), sempre com a proveniência registrada; a revisão humana decide qualquer promoção de elo.
