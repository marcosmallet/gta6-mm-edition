# Marcador unificado: luz local (brilho/sombra)

Evidência D (ferramenta local, arte sintética). Gradiente + radial modelam luz suave, mas a foto também tem luz localizada: ponto quente do flash e sombra de dobra/mão. `backend/unified_local_light.py` procura o centro do blob em grade grosseira com refino e refaz o ajuste com o termo gaussiano compartilhado (sombra multiplicativa `−s·w` + brilho aditivo `A·w`, penalidade por `s² + (A/60)²`); o resgate só é tentado com RMSE inicial > 5 e só aceito se o RMSE cair a ≤60% com termo local significativo. Mascarar patches de maior resíduo foi medido e rejeitado (alfa WRONG em até 2 de 7). Hipóteses seguem E; `native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

Arnês sintético: 7 combinações representativas por cenário; contagens por dimensão (`ok` resolvido correto, `family-ok` ambíguo só na família, `unresolved` recusa honesta, `WRONG` resolvido errado), na ordem transformação/canal/alfa.

| Cenário | Com luz local T/C/A | Só radial T/C/A | Resgates |
|---|---|---|---|
| limpo | ok 7 / ok 3, family-ok 4 / ok 7 | ok 7 / ok 3, family-ok 4 / ok 7 | 0 |
| brilho_40 | ok 7 / ok 4, family-ok 3 / ok 7 | ok 7 / ok 4, family-ok 2, unresolved 1 / ok 6, unresolved 1 | 6 |
| brilho_80_fora_centro | ok 7 / ok 3, family-ok 4 / ok 7 | ok 7 / ok 4, family-ok 1, unresolved 2 / ok 3, unresolved 4 | 7 |
| sombra_0.7_fora_centro | ok 6, unresolved 1 / ok 3, family-ok 1, unresolved 3 / ok 4, unresolved 3 | ok 5, unresolved 2 / ok 2, family-ok 1, unresolved 4 / ok 2, unresolved 5 | 6 |
| brilho_60_ruido | ok 7 / ok 4, family-ok 3 / ok 7 | ok 7 / ok 4, family-ok 1, unresolved 2 / ok 4, unresolved 3 | 7 |

Leitura registrada no relatório do ciclo em `docs/MUSE_PROGRESS.md`. Nenhuma dimensão é elevada sem a fonte registrada da observação.

