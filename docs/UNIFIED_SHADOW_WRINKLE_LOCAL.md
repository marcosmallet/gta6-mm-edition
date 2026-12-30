# Resgate triplo sombra+dobra+brilho local do marcador unificado

Evidência D (ferramenta local, arte sintética). Sombra, dobras e brilho local do flash coexistem na foto real; medido (amp 40), o radial fica em RMSE 24,955, o resgate sombra+dobra barra no portão de evidência (razões 0,949/0,89) e o oráculo triplo tem RMSE bruto ~3,2 mas score penalizado ~6,1 e margem de alfa ~5,6, abaixo do portão genérico de um termo. A busca é alternada (sementes de sombra, grade de dobra, grade de centro/σ do blob, refinos finos) com expansão de alfa se a bacia não aparece, e a aceitação usa portão próprio de três termos: RMSE bruto ≤4, score ≤60% do radial, transformação resolvida, margem de alfa ≥4,5, canal resolvido ou da mesma família, os três termos significativos e saturação ≤10%. Controles negativos medidos recusam: sombra+dobra sem brilho (termo local espúrio amp 2,41) e gamma 0,65+gradiente (RMSE bruto 5,786, amplitude 0,043, alfa errado). A dimensão alfa não é marcada resolvida. Resgate quádruplo sombra+dobra+brilho+gamma: varredura de ln(gamma) sobre os finalistas recusados do triplo, também nas hipóteses de alfa, com bacia própria 7,5 (o triplo aceito pontua 5,492 e a penalidade de gamma soma ~0,86; medido score 7,021 com gamma estimado 0,7408 para gamma verdadeiro 0,65, amp 40) e aceitação só pelo portão triplo na observação corrigida (RMSE bruto 3,511, margem de alfa 4,622, alfa segue não resolvido, zero WRONG).

Arnês: 1/1 aceitos pelo portão triplo, 0 WRONG.

| Verdade | Amp | RMSE radial | RMSE resgate | RMSE bruto | Margem alfa | Aceito | Julgamento |
|---|---:|---:|---:|---:|---:|---|---|
| identity/slot4_direct_rgb/alpha_blend_srgb | 40.0 | 24.955 | 5.492 | 2.756 | 5.776 | sim | {'transform': 'ok', 'channel': 'family-ok', 'alpha': 'unresolved'} |

Hipóteses seguem E; `native_ready=false`; controle 674 intacto.

