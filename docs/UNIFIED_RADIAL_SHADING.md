# Marcador unificado: sombreamento radial (vinheta)

Evidência D (ferramenta local, arte sintética). O gradiente espacial era só linear, mas vinheta da lente e curvatura do torso escurecem as bordas em todas as direções. `backend/unified_radial_shading.py` liga o termo compartilhado `−k·(x²+y²)` no ajuste espacial (penalidade por `k²`, mesmos portões de plausibilidade e saturação); centro deslocado já é coberto pela combinação radial + gradiente + ganho. Hipóteses seguem E; `native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

Arnês sintético: 7 combinações representativas por cenário; contagens por dimensão (`ok` resolvido correto, `family-ok` ambíguo só na família, `unresolved` recusa honesta, `WRONG` resolvido errado), na ordem transformação/canal/alfa.

| Cenário | Com radial T/C/A | Só linear T/C/A | Erro máx. k |
|---|---|---|---|
| limpo | ok 7 / ok 3, family-ok 4 / ok 7 | ok 7 / ok 3, family-ok 4 / ok 7 | 0.003 |
| radial_0.4 | ok 7 / ok 3, family-ok 4 / ok 7 | ok 7 / ok 3, family-ok 4 / ok 7 | 0.003 |
| radial_0.8 | ok 7 / ok 3, family-ok 4 / ok 7 | ok 7 / ok 3, family-ok 2, unresolved 2 / ok 3, unresolved 4 | 0.003 |
| radial_1.2 | ok 7 / ok 3, family-ok 4 / ok 7 | ok 6, unresolved 1 / ok 3, family-ok 1, unresolved 3 / ok 3, unresolved 4 | 0.007 |
| radial_0.8_gradiente_balanco_ruido | ok 7 / ok 4, family-ok 3 / ok 7 | ok 7 / ok 4, family-ok 1, unresolved 2 / ok 3, unresolved 4 | 0.028 |

Leitura: com o termo radial, transformação e alfa resolvem em 7 de 7 em todos os cenários (k estimado a ±0,03 do verdadeiro, inclusive com gradiente + balanço de branco + ruído somados) e o cenário limpo não inventa vinheta (erro de k ≤0,003). Só com o modelo linear, k=0,8 deixa o alfa sem resolução em 4 de 7 e k=1,2 em 4 de 7. Nenhum `WRONG` em nenhum cenário; canal segue `family-ok` onde a degenerescência direto × tint / mono já era conhecida. Nenhuma dimensão é elevada sem a fonte registrada da observação.

