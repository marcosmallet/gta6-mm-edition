# Marcador unificado: gamma conjunto e envelope de degradação

Classificador conjunto (gamma em grade × 560 combinações,
ganho/offset por canal) sobre foto sintética do marcador
unificado. Contagens por dimensão nos 7 casos do arnês:
`ok` resolvido correto, `family-ok` ambíguo só dentro da
família de canal, `unresolved` recusa honesta, `WRONG`
resolvido errado (inaceitável). Evidência D; hipóteses E;
`native_ready=false`; controle 674 intacto.

| Cenário | Estampa | Transformação | Canal | Alfa | Gamma estimado |
|---|---|---|---|---|---|
| limpa_256 | 256px | ok 7 | ok 3, family-ok 4 | ok 7 | 1.00–1.00 |
| pequena_96 | 96px | ok 7 | ok 3, family-ok 4 | ok 7 | 1.00–1.00 |
| pequena_64 | 64px | ok 7 | ok 3, family-ok 4 | ok 7 | 1.00–1.00 |
| blur3_128 | 128px | ok 7 | ok 4, family-ok 3 | ok 7 | 0.98–1.03 |
| jpeg15_128 | 128px | ok 7 | ok 3, family-ok 4 | ok 7 | 0.88–1.08 |
| ruido20_128 | 128px | ok 7 | ok 3, family-ok 4 | ok 7 | 1.00–1.03 |
| gamma0.65_128 | 128px | ok 7 | ok 3, family-ok 4 | ok 7 | 0.65–0.65 |
| gamma0.5_128 | 128px | ok 7 | ok 3, family-ok 4 | ok 7 | 0.50–0.51 |
| gamma1.4_128 | 128px | ok 7 | ok 3, family-ok 4 | ok 7 | 1.38–1.42 |
| combinada_96 | 96px | ok 7 | ok 4, family-ok 3 | ok 7 | 0.80–1.00 |

Leitura: tamanho/blur/JPEG/ruído isolados não quebram a
classificação conjunta; gamma sem correção era o eixo que
produzia leitura errada resolvida (blend sRGB → linear a
gamma 0,5) e o ajuste conjunto o recupera. Tone mapping
local de foto de celular não é gamma puro: captura de tela
ou foto sem HDR segue preferível, e o veredito continua
exigindo proveniência e revisão humana.

