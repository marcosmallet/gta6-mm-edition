# Legibilidade a distância (modelo paramétrico)

Evidência D (laboratório local, arte sintética). A largura real da
estampa é desconhecida (F): as larguras abaixo são assumidas e
mapeadas aos 1024 px da textura. Limiares angulares são referências
convencionais de acuidade (5′ = optótipo 20/20; 10′ confortável;
20′ relance), não medição do jogo. `native_ready=false`; controle
674 intacto. Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019.

## Altura mínima de caractere (px de textura) por largura × distância

| Estampa assumida | Distância | Limiar 5′ | Confortável 10′ | Relance 20′ |
|---|---|---|---|---|
| 15 cm | 1 m | 10 | 20 | 40 |
| 15 cm | 2 m | 20 | 40 | 80 |
| 15 cm | 3 m | 30 | 60 | 120 |
| 15 cm | 5 m | 50 | 100 | 199 |
| 15 cm | 10 m | 100 | 199 | 398 |
| 20 cm | 1 m | 8 | 15 | 30 |
| 20 cm | 2 m | 15 | 30 | 60 |
| 20 cm | 3 m | 23 | 45 | 90 |
| 20 cm | 5 m | 38 | 75 | 149 |
| 20 cm | 10 m | 75 | 149 | 298 |
| 25 cm | 1 m | 6 | 12 | 24 |
| 25 cm | 2 m | 12 | 24 | 48 |
| 25 cm | 3 m | 18 | 36 | 72 |
| 25 cm | 5 m | 30 | 60 | 120 |
| 25 cm | 10 m | 60 | 120 | 239 |
| 30 cm | 1 m | 5 | 10 | 20 |
| 30 cm | 2 m | 10 | 20 | 40 |
| 30 cm | 3 m | 15 | 30 | 60 |
| 30 cm | 5 m | 25 | 50 | 100 |
| 30 cm | 10 m | 50 | 100 | 199 |

## Lente de tela/mip (altura mínima de caractere em px de textura)

| Estampa na tela | Mip ≈ | Limiar (≥6 px tela) | Confortável (≥10 px tela) |
|---|---|---|---|
| 1024 px | 0 | 6 | 10 |
| 512 px | 1 | 12 | 20 |
| 256 px | 2 | 24 | 40 |
| 128 px | 3 | 48 | 80 |
| 64 px | 4 | 96 | 160 |
| 32 px | 5 | 192 | 320 |

## Leitura para a homenagem

Com estampa assumida de 25 cm, texto confortável (10′) pede
caractere de pelo menos 12 px a 1 m, 24 px a 2 m, 36 px a 3 m, 60 px a 5 m, 120 px a 10 m. Na lente de tela, quando a estampa ocupa 128 px (mip ≈3),
confortável pede ≥80 px de textura; a 64 px de tela (mip ≈4, onde
o BOX ainda preserva traço de 16 px — `docs/MIP_LEGIBILITY.md`),
≥160 px. Ou seja: nomes grandes leem de longe; texto miúdo só de
perto, independentemente do filtro de mip. Confirmar na peça/jogo
segue pendente de referência fotométrica e de integração nativa.
