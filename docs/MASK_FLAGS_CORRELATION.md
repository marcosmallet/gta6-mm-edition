# MaskFlags × máscaras — correlação e marcadores R/G/B

Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · controle 674 · arte sintética. Gerado por `backend/mask_flags.py`; nenhum nível elevado sem prova.

- A tabela real das 11.171 peças **não** está neste repositório (dado da cópia do titular); o motor roda localmente sobre exportação JSON/CSV e publica só agregados.
- Linhas analisadas nesta geração: 2 (só branca/controle conhecidos).
- Veredito: `insufficient_data` (evidência E; `candidate_for_d=false`).
- Melhor mapeamento bit→slot: bits [0, 1, 4, 5] para slots 0–3, acurácia 0.875 (balanceada 0.875, pior slot 0.5, baseline trivial 0.5; candidato exige balanceada e pior slot ≥0.95 e ≥10 linhas de cada classe por slot; 1 contraexemplo(s), contados sem expor chaves; 120 mapeamento(s) equivalente(s) no topo e 0 aprovado(s) nos portões — mais de um aprovado é ambíguo e não gera candidato).
- Marcadores sintéticos slot 4: grade 3×2 R/G/B/cinza128/branco/preto, alfa 255, controle 674 intacto; desvio de matiz falsifica `slot4_direct_rgb`.
- `native_ready=false`: correlação/marcador não são integração.

