# Marcadores de orientação UV — DDS sintético + classificador

Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · controle 674 · arte sintética. Gerado por `backend/uv_orientation.py`; evidência D, nenhum nível elevado.

- Cantos únicos (TL (255, 0, 0), TR (0, 255, 0), BR (255, 255, 255), BL (0, 0, 255)), centro cinza128, fundo preto, só no slot 4: layout assimétrico sob as 8 transformações diedrais (identidade, rotações de 90/180/270°, flips e transposições).
- DDS BC7 sRGB (DXGI 99) 1024×1024, 9 mipmaps, 1398244 bytes, SHA-256 `2be949a653d3b634b819ec2c1c6c83faeeb5a20146d5678f93baa5d15f761f36`; erro máximo nos cantos (mips ≥ 64): 1 (tolerância 1).
- Classificador recusa concluir: `incompatible` se algum canto estiver a mais de 90 (euclidiana RGB) da cor esperada — ex.: tint/paleta alterando as cores — e `ambiguous` se a margem para a 2ª hipótese for < 40.
- Não entra no M&M Pack v2; pacote próprio determinístico `mm-orientation-pack/1` com manifest/audit/hashes.
- `readback_ok=true` e classificação `identity` provam só o artefato local; `native_ready=false`, orientação no jogo continua desconhecida (F).

