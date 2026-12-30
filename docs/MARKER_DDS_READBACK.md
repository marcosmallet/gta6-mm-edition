# Marcadores R/G/B no DDS sintético — read-back

Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · controle 674 · arte sintética. Gerado por `backend/marker_dds.py`; evidência D, nenhum nível elevado.

- DDS BC7 sRGB (DXGI 99) 1024×1024, 9 mipmaps, 1398244 bytes, SHA-256 `c7d0fb4bb9dcc941d2f29da56b233a750acd1fcc128bfe38c34c51ea8e1f5d30`.
- Blocos BC7 modo 6 de cor constante gerados sem encoder externo; erro máximo nos centros dos patches (mips ≥ 64): 1 (tolerância 1).
- Grade 3×2 R/G/B/cinza128/branco/preto só no slot 4; controle 674 intacto; fronteiras quantizadas por bloco 4×4.
- Não entra no M&M Pack v2 (amarrado por hash ao TEST 001 e alfa na estampa); pacote próprio determinístico `mm-marker-pack/1` com manifest/audit/hashes.
- `readback_ok=true` prova só o artefato local; `native_ready=false`.

