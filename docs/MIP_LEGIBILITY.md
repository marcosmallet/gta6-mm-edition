# Legibilidade de mips por filtro (carta sintética)

Gerado por `backend/mip_legibility.py`. Evidência **D** (laboratório local, arte sintética); `native_ready=false`. Não prova filtragem na GPU nem o shader do jogo. Controle 674 não lido nem alterado. Alvo: PPSA38500, 01.002.002, FW 13.60, entrada 1019.

Referência: BOX (média de área no pipeline linear pré-multiplicado de `backend/dds_author.py`). Menor traço legível = menor largura original (px em 1024) com contraste local ≥50% do contraste em resolução cheia.

## Resumo (mips ≤128)

| Filtro | Fundo | MAE médio vs BOX | Retenção de contraste | Menor traço legível em 64×64 (px) |
|---|---|---:|---:|---:|
| box | claro | 0.0 | 1.0 | 16 |
| box | cinza | 0.0 | 1.0 | 16 |
| box | escuro | 0.0 | 1.0 | 16 |
| bilinear | claro | 6.9974 | 0.7967 | 32 |
| bilinear | cinza | 3.0244 | 0.7966 | 32 |
| bilinear | escuro | 0.9251 | 0.7984 | 32 |
| bicubic | claro | 5.1148 | 0.8709 | 32 |
| bicubic | cinza | 2.1563 | 0.8735 | 32 |
| bicubic | escuro | 0.5594 | 0.8841 | 32 |
| lanczos | claro | 5.2254 | 0.8922 | 32 |
| lanczos | cinza | 2.1877 | 0.897 | 32 |
| lanczos | escuro | 0.5672 | 0.9146 | 32 |

## Leitura

- BOX é a referência (MAE 0 por construção); os demais filtros são julgados por quanto se afastam da média de área e por quanto contraste/traço preservam a distância.
- Resultado: BOX preserva traço de 16 px em 64×64 contra 32 px dos demais; bilinear (padrão anterior do autor de DDS) tem a pior retenção de contraste a distância (~0,80) e o maior MAE; Lanczos lidera o contraste entre os não-BOX (~0,89) e bicubic tem o menor MAE deles.
- Massa de alfa (deriva máxima entre os 9 níveis): box 0.000458, bilinear 0.008363, bicubic 0.007872, lanczos 0.008608. BOX preserva a cobertura da estampa a distância; os demais a distorcem ~17× mais nos mips pequenos.
- Decisão registrada em 17/12/2026: BOX é o filtro padrão do autor de DDS e da interface (`DEFAULT_FILTER`); os demais seguem selecionáveis para comparação.
- Fundo escuro com traço azul-marinho tem contraste de origem baixo: serve de controle de pior caso, não de recomendação.
- A confirmação na estampa real continua pendente de referência fotométrica da peça e do comportamento no jogo; a decisão vale para o laboratório/autor local (evidência D).
