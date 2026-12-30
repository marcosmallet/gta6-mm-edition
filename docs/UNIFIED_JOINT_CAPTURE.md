# Marcador unificado: captura conjunta (gamma + gradiente)

Evidência D (ferramenta local, arte sintética). Gamma e gradiente espacial eram ajustados em módulos separados, mas uma foto real tem os dois juntos — e combinados eles quebram os dois classificadores, inclusive com alfa resolvido errado. `backend/unified_joint_capture.py` ajusta gamma (grade logarítmica com penalidade), gradiente espacial compartilhado e ganho/offset por canal juntos nas 560 combinações, com o portão de saturação medido na observação original. Hipóteses seguem E; `native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

Arnês sintético: 7 combinações representativas por cenário; contagens por dimensão (`ok` resolvido correto, `family-ok` ambíguo só na família, `unresolved` recusa honesta, `WRONG` resolvido errado), na ordem transformação/canal/alfa.

| Cenário | Conjunto T/C/A | Só espacial T/C/A | Só gamma T/C/A | Erro máx. gamma | Erro máx. gradiente |
|---|---|---|---|---|---|
| gamma_0.5_gradiente_0.4 | ok 7 / ok 3, family-ok 4 / ok 7 | ok 6, unresolved 1 / ok 3, family-ok 3, unresolved 1 / ok 3, unresolved 2, WRONG 2 | ok 7 / ok 4, family-ok 2, unresolved 1 / ok 4, unresolved 2, WRONG 1 | 0.003 | 0.00 |
| gamma_0.65_gradiente_0.8_balanco_ruido | ok 7 / ok 4, family-ok 2, unresolved 1 / ok 5, unresolved 2 | ok 6, unresolved 1 / ok 3, family-ok 1, unresolved 3 / ok 3, unresolved 4 | ok 4, unresolved 3 / ok 1, family-ok 3, unresolved 3 / ok 1, unresolved 3, WRONG 3 | 0.110 | 0.23 |
| gamma_1.4_gradiente_0.4 | ok 7 / ok 3, family-ok 4 / ok 7 | ok 7 / ok 3, family-ok 4 / ok 6, unresolved 1 | ok 7 / ok 4, family-ok 1, unresolved 2 / ok 5, unresolved 2 | 0.116 | 0.11 |

Leitura: nenhum dos eixos sozinho basta — sem modelar o outro, gamma e gradiente se contaminam e o alfa pode ser resolvido errado, o único resultado inaceitável. O ajuste conjunto elimina o WRONG em todos os cenários e resolve transformação e alfa em 7 de 7 nos cenários moderados (gamma 0,5 e 1,4 com gradiente 0,4; erro de gamma 0,003 a gamma 0,5, mas 0,116 a gamma 1,4 com o layout azure invertido — veredito certo, parâmetro enviesado). No cenário forte (gradiente 0,8 + balanço + ruído) o recorte por saturação enviesa gamma (erro até 0,110) e a leitura fica parcial — alfa resolvido em 5 de 7, sem WRONG: exposição sem recorte segue requisito. Canal segue `family-ok` onde a degenerescência direto × tint / mono já era conhecida. Custo de dezenas de de segundos por foto em Python puro, aceitável para uma sessão de observação única. Nenhuma dimensão é elevada sem a fonte registrada da observação.

