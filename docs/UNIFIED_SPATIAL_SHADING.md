# Marcador unificado: sombreamento espacial (gradiente)

Evidência D (ferramenta local, arte sintética). O classificador global de ganho/offset por canal pressupõe captura fotometricamente uniforme; sobre um torso curvo o fator de luz varia ao longo da estampa. `backend/unified_spatial_shading.py` ajusta um gradiente espacial compartilhado (gx, gy) entre os canais nas 560 combinações, por alternância de mínimos quadrados, com penalidade por gradiente assumido e portões de plausibilidade. Gradiente por canal livre foi rejeitado (imita hipóteses de canal e colapsa margens). Saturação acima de 10% dos valores amostrados rebaixa o veredito para ambíguo sem dimensão resolvida — mascarar saturados foi medido e piora. Hipóteses seguem E; `native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

Arnês sintético: 7 combinações representativas por cenário; contagens por dimensão (`ok` resolvido correto, `family-ok` ambíguo só na família, `unresolved` recusa honesta, `WRONG` resolvido errado).

| Cenário | Espacial T/C/A | Global T/C/A | Erro máx. do gradiente | Saturação máx. |
|---|---|---|---|---|
| limpo | ok 7 / ok 3, family-ok 4 / ok 7 | ok 7 / ok 3, family-ok 4 / ok 7 | 0.00 | 0.0% |
| gradiente_0.4 | ok 7 / ok 3, family-ok 4 / ok 7 | ok 7 / ok 3, family-ok 2, unresolved 2 / ok 4, unresolved 3 | 0.00 | 4.5% |
| gradiente_0.8 | ok 7 / ok 3, family-ok 4 / ok 7 | ok 1, unresolved 6 / ok 1, unresolved 6 / unresolved 7 | 0.18 | 9.1% |
| gradiente_0.8_balanco_ruido | ok 7 / ok 4, family-ok 3 / ok 6, unresolved 1 | unresolved 7 / unresolved 7 / unresolved 7 | 0.16 | 9.1% |
| gradiente_1.2_saturado | ok 4, unresolved 3 / ok 3, family-ok 1, unresolved 3 / ok 3, unresolved 4 | unresolved 7 / unresolved 7 / unresolved 7 | 0.34 | 22.7% |

Leitura: gradiente moderado já degradava a leitura global (alfa sem resolução em 3 de 7) e o forte a recusava; o ajuste espacial resolve transformação e alfa em 7 de 7 até o gradiente forte, e parcialmente com balanço de branco e ruído somados — sem nenhum WRONG em cenário algum. No cenário saturado o portão recusa em vez de resolver errado: a captura futura deve evitar recorte nos patches claros. Nenhuma dimensão é elevada sem a fonte registrada da observação.

