# Backlog de desenvolvimento (priorizado)

Concluído: matriz pontuada de alternativas, vínculo variante → drawable,
preset/paleta/canais 780E8D12 × 99DDD0B0, motor de correlação
MaskFlags + marcadores R/G/B (`backend/mask_flags.py`), marcadores
em DDS sintético com read-back (`backend/marker_dds.py`), legibilidade
de mips por filtro/fundo (`backend/mip_legibility.py`), marcadores
de orientação UV + classificador diedral (`backend/uv_orientation.py`), classificador de observação de canais (`backend/channel_observation.py`), decisão do filtro de mip (BOX como padrão do autor de DDS/interface, com massa de alfa em `backend/mip_legibility.py`) legibilidade a distância paramétrica angular + tela/mip
(`backend/distance_legibility.py`), sessão conjunta de observação
orientação+canais com proveniência (`backend/observation_session.py`), calibração
fotométrica dos patches pelas âncoras neutras com portões de qualidade
(`backend/photometric_calibration.py`, integrada à sessão via
`calibrate_patches=True`), robustez de captura do marcador de
orientação por cromaticidade + mediana de região
(`backend/capture_robustness.py`, fallback opt-in na sessão),
marcador/classificador do canal alfa do slot 4 — 7 hipóteses
(ignorado/blend sRGB/blend linear/pré-multiplicado/cutout×2/invertido)
com DDS e read-back (`backend/alpha_observation.py`, opt-in na sessão
via `alpha_patches`), robustez de captura do marcador de alfa por
ganho por canal — balanço de branco recuperado, gamma/offset recusam
(`backend/alpha_capture_robustness.py`, fallback opt-in na sessão via
`alpha_gain_fallback=True`), amostragem em perspectiva dos marcadores
de orientação/canais/alfa a partir de quadrilátero geométrico da foto
(`backend/perspective_sampling.py`, homografia + mediana + portões;
portão de faixa dinâmica no classificador de canais) com sessão
conjunta direto da foto (`observation_session.evaluate_photo`),
marcador unificado orientação+canais+alfa numa textura/foto só com
classificador conjunto de 560 combinações e resolução por dimensão
(`backend/unified_marker.py`; linhas de alfa amarelo/azure por luma
extrema e quebra da degenerescência R↔G sob alfa invertido),
robustez de captura do marcador unificado a balanço de branco/offset
por canal com famílias direto×tint e mono honestas
(`backend/unified_capture_robustness.py`), ajuste conjunto de gamma
da captura (grade × 560 combinações; sem correção gamma 0,5 lia
blend sRGB como linear resolvido-errado) + envelope de degradação
da foto tamanho/blur/JPEG/ruído/gamma (`backend/unified_gamma.py`),
sombreamento espacial do marcador unificado — gradiente de luz
compartilhado por alternância + portão de saturação >10% (gradiente
por canal livre rejeitado: imita hipóteses de canal)
(`backend/unified_spatial_shading.py`), captura conjunta do marcador
unificado — gamma × gradiente espacial × ganho/offset juntos (os
eixos separados resolviam alfa errado combinados; portão de
saturação na observação original)
(`backend/unified_joint_capture.py`), sombreamento radial do
marcador unificado — termo compartilhado −k·(x²+y²) de
vinheta/curvatura no ajuste espacial e no conjunto com gamma
(k=0,8 deixava alfa sem resolução em 3/7 no modelo linear;
com radial, 7/7 até k=1,2 e com gradiente+balanço+ruído)
(`backend/unified_radial_shading.py`), luz local do marcador
unificado — brilho especular/sombra localizada gaussianos
compartilhados com busca de centro em grade e portões de aceitação
(mascarar patches rejeitado: alfa WRONG)
(`backend/unified_local_light.py`), gamma + luz local do marcador
unificado por alternância — conjunto radial estima gamma, resgate
local procura o centro na observação corrigida e gamma é
reestimado com o termo local fixo (gamma 0,65 + brilho 80 deixava
alfa sem resolução em 4/7 no conjunto radial)
(`backend/unified_joint_local.py`), retenção do candidato local
significativo + refino fino de centro/σ no conjunto gamma+local —
o caso gamma 0,5 + sombra 0,7 era descartado pelo portão
intermediário antes de reestimar gamma; retido e refinado,
gamma 0,509 e RMSE 3,66 (33% do inicial), alfa no valor correto
mas margem abaixo do portão, sem WRONG e sem afrouxar portões
(`backend/unified_joint_local.py`), convergência do ajuste espacial
com termo local — s e A resolvidos juntos na regressão agrupada +
sobre-relaxação ω=1,5 com salvaguarda de melhor retrato (a
alternância simples parava em RMSE bruto 3,86 sob sombra 0,7 com o
modelo exato em ~0; agora 0,65 e margem de alfa 2,41→4,62, ainda
abaixo do portão 6) (`backend/unified_spatial_shading.py`), linha
azure do marcador unificado em alfa decrescente em u — as duas
linhas crescentes correlacionavam alfa com posição e o ajuste
espacial/local absorvia o sinal; invertida, margem do alfa sob
gamma 0,5 + sombra 0,7 vai de 4,62 a 7,94 (blend_linear 0,18→9,15),
acima do portão 6 sem afrouxá-lo (`backend/unified_marker.py`),
sessão em cascata do marcador unificado — ponto de entrada único
plain → radial → joint_local, estágio barato só aceito pronto com
RMSE ≤5 e saturação ≤10% (gamma 0,5 + gradiente 0,4 deixava plain
e radial prontos com alfa errado, RMSE 14,1/10,7; na varredura de
gamma nenhum pronto com RMSE ≤5 estava errado), orçamento
`max_stage` com `escalation_pending` e divergência de estágio
registrada (`backend/unified_session.py`), regeneração dos
relatórios dos arneses anteriores ao layout azure invertido
(capture/gamma/radial/joint/local/joint-local; zero WRONG nos
classificadores completos, cenário forte do joint melhora alfa
2→5 de 7, mas gamma 0,5 + sombra 0,7 no joint-local piora —
erro de gamma 0,077→0,340) e
refino centro/σ em toda passagem no joint-local — refinar só
na falha de aceitação aceitava gamma 0,84 com centro grosseiro
no caso gamma 0,5 + sombra 0,7; refino sempre (até 3 passagens)
recupera gamma 0,509, RMSE 1,41 e alfa ok, zero WRONG
(`backend/unified_joint_local.py`), multi-start de quadrantes
no joint-local — o caso rot90 do mesmo cenário estava preso num
mínimo local de centro (0, -0,3) e sem resgate; se o portão
final falha, os quatro quadrantes são triados na grade de gamma
e o melhor é polido, sem afrouxar portões
(`backend/unified_joint_local.py`), multi-start também quando o
candidato do estágio 2 nem é retido, com sementes de canto
(±0,45, σ 0,15) na triagem — blob estreito no canto com gamma
0,5 era devolvido sem triagem e as sementes de quadrante
pontuavam ~14 indistinguíveis; com cantos, score 2,31, gamma
0,497, T/A ok (`backend/unified_joint_local.py`), sementes de
borda (±0,45, 0)/(0, ±0,45) σ 0,15 e cantos nos dois gatilhos
do multi-start — blob estreito de borda (0,45, 0) pontuava
12,32 no quadrante e 13,46 no canto contra 2,31 na borda
(`backend/unified_joint_local.py`), sementes largas de periferia
(σ 0,28) nos dois gatilhos do multi-start — blob difuso de canto
(σ 0,28) era resgatado pelo canto errado e aceito sem resolver
canal/alfa; semente larga no canto verdadeiro pontua 2,36 contra
8,22 do canto errado (`backend/unified_joint_local.py`), sementes
centrais (0, 0) σ 0,15/0,2/0,28 nos dois gatilhos — blob difuso
central pontuava ~13,1–13,4 em todas as sementes existentes,
contra 6,31 da central σ 0,2; quadrante difuso já era enxergado
pela semente σ 0,2 (6,05 × 7,14 da larga), sem semente larga de
quadrante (`backend/unified_joint_local.py`), triagem do
multi-start em duas fases — grade grosseira de gamma (passo 0,3,
5 pontos) nas 23 sementes e completa só nas finalistas (4
melhores + margem 4,0), ~183 classificações típicas contra ~391,
mesma semente escolhida no caso central e fase registrada por
semente (`backend/unified_joint_local.py`), fator local
multiplicativo com o espacial — gradiente+radial+sombra+gamma
combinados eram resgatados com gamma enviesado e alfa sem
resolução porque o fator era espacial − s·w; com
espacial × (1 − s·w) e regressão linearizada nos parâmetros
atuais, alfa resolve (margem 6,17) e gamma acerta
(`backend/unified_spatial_shading.py`), segundo termo local
para sombra + brilho simultâneos — oráculo de um termo em
qualquer centro verdadeiro ficava em RMSE 16–18; ajuste
espacial com dois termos compondo multiplicativamente e
resgate duplo no joint-local (segundo centro triado em duas
fases com o primeiro fixo, mesmos portões finais + segundo
termo significativo), oráculo duplo com alfa resolvido
(margem 9,1) (`backend/unified_spatial_shading.py`,
`backend/unified_joint_local.py`), refino automático do
quadrilátero marcado na foto — erro de marcação além de ~6% da
aresta derrubava a leitura para `incompatible`; escore rápido do
modelo conjunto (warp + estatísticas suficientes) + descida
multi-escala com deslocamento limitado recupera 13/15 casos do
arnês sem pronto errado e sem inventar marcador em fundo
uniforme (`backend/unified_quad_refinement.py`), ruído de foto semeado e reproduzível nos arneses — `_degrade` ignorava `seed` (`Image.effect_noise` sem semente) e os resultados variavam entre execuções; Irwin–Hall via `randbytes` reescalado ao σ pedido (`backend/perspective_sampling.py`) + movimentos diagonais de canto na descida do refino (corner60 seed 2 preso em mínimo local; arnês determinístico 15/15) (`backend/unified_quad_refinement.py`), atualização de
CHANGELOG.md/docs/STATUS.md/docs/NEXT_STEPS.md com verificador de
consistência em `backend/docs_consistency.py` (17/12/2026), dobra
de tecido — sombreamento periódico `1 + a·sen(2πf·d) + b·cos(2πf·d)`
compondo multiplicativamente, triagem fina (f, θ) + classificação
completa nos finalistas com portões (pronto, RMSE ≤60% do sem
dobra, amplitude ≥0,05); arnês 3/15 → 15/15 sem WRONG
(`backend/unified_wrinkle_shading.py`), integração do resgate de
dobra à cascata — estágio `wrinkle` entre radial e joint_local
reaproveitando o veredito radial, aceito só com resgate aceito +
portões da cascata; foto com dobra sem gamma resolve em ~12 s em
vez de minutos no conjunto, foto com gamma recusa sem
pronto-errado e escala (`backend/unified_session.py`)., resgate conjunto dobra+gamma —
triagem (gamma, f, θ) com penalidade de gamma após o resgate sem
gamma recusar; arnês 3 verdades × gamma 0,65/1,3 prontos 6/6 sem
WRONG, gamma+gradiente sem dobra não aceito
(`backend/unified_wrinkle_shading.py`), integração do resgate
conjunto dobra+gamma à cascata — estágio `wrinkle_gamma` entre
`wrinkle` e `joint_local` reaproveitando o veredito de dobra;
foto dobra+gamma 0,65 resolve nele (RMSE 2,23, gamma 0,654), foto
sem dobra que escala ao conjunto paga ~50 s de triagem e recusa
sem pronto-errado (gamma+gradiente, gamma+brilho local medidos)
(`backend/unified_session.py`), borda de sombra — degrau de
iluminação `1 + a·σ((d − offset)/softness)` compondo
multiplicativamente, triagem (θ, offset, suavidade) com refino
em duas passagens + finalista suave de diversidade; degrau 0,3
derrubava o radial (RMSE ~10) e o arnês recupera os casos
nítidos sem WRONG, borda suave identity segue sem pronto por
margem de alfa (distorção barril medida e descartada: só quebra
em k=−0,3) (`backend/unified_shadow_edge.py`), integração do resgate de
borda de sombra à cascata — estágio `shadow` logo após o
radial, aceito só com resgate aceito + portões da cascata;
foto com sombra 0,5 resolve em ~14 s sem pagar dobra/conjunto,
fotos de dobra, dobra+gamma, gamma+gradiente e gamma+brilho
pagam ~34–42 s de triagem recusando sem pronto-errado
(controles negativos medidos; sombra+gamma 0,65 recusa no
resgate simples) (`backend/unified_session.py`), resgate
conjunto sombra+gamma — triagem (gamma, θ, offset, suavidade)
com penalidade de gamma após o resgate sem gamma recusar;
arnês 3 verdades × gamma 0,65/1,3 prontos 6/6 sem WRONG,
gamma+gradiente sem sombra não aceito; integração à cascata
após medir custo sem sombra+gamma
(`backend/unified_shadow_edge.py`), resgate conjunto
sombra+dobra — degrau + dobra periódica juntos deixavam o
radial em RMSE 22–26 e recusavam em cada resgate isolado e
nos conjuntos com gamma; triagem alternada
sombra→dobra→sombra→dobra (semente do topo da grade de
sombra já é a borda verdadeira; até 4 candidatos separados
da grade de dobra refinados, bacia fora da grade é
estreita) com portão de evidência dos dois termos (grades
isoladas melhoram o radial sem explicar sozinhas;
gamma+gradiente barra em ~15 s em vez de 312 s de triagem
recusando) e aceitação com os dois portões de termo ao
mesmo tempo; integrado à cascata como estágio
`shadow_wrinkle` após `shadow_gamma`
(`backend/unified_shadow_wrinkle.py`,
`backend/unified_session.py`), resgate conjunto
sombra+dobra+gamma — com gamma 0,65 o sem gamma recusa com
finalistas perto da verdade (RMSE de triagem 9,43); varredura
de ln(gamma) sobre os finalistas recusados (~2,5 s, score
penalizado) acha gamma≈0,67 e a observação corrigida aceita
nos portões do resgate + score ≤5 e saturação original ≤10%
(RMSE 3,637, score 4,437); só roda se a triagem alternada
tentou e recusou (gamma+gradiente barra no portão de
evidência, sem varredura) e só classifica a corrigida se o
score promete bacia (≤6,5); integrado à cascata como estágio
`shadow_wrinkle_gamma` após `shadow_wrinkle`, reaproveitando o
veredito dele (`backend/unified_shadow_wrinkle.py`,
`backend/unified_session.py`), gamma 1,3 nas três verdades
do arnês sombra+dobra+gamma — rot90/blend_linear e
flip/alpha_ignored aceitam com a varredura de alfa (4/4,
zero WRONG; flip vira teste, rot90 só arnês pelo custo de
382 s) e medição negativa sombra+dobra+brilho local: o
portão de evidência barra (razões 0,949/0,89) e o oráculo
triplo fica com score penalizado 6,179–9,44 acima do
portão de pronto, exigindo desenho de portão próprio
(`backend/unified_shadow_wrinkle.py`), resgate triplo
sombra+dobra+brilho local com portão próprio de três termos
— busca alternada sementes de sombra→grade de dobra→grade
de centro/σ→refinos finos, expansão de alfa sem bacia e
sonda que pula refinos sem promessa; amp 40 aceita (RMSE
bruto 2,756, margem de alfa 5,776, alfa não marcado
resolvido), amp 80 recusa sem WRONG, sombra+dobra sem
brilho recusa no termo local espúrio (amp 2,41) e
gamma+gradiente no RMSE bruto; integrado à cascata como estágio `shadow_wrinkle_local` após `shadow_wrinkle_gamma`, aceito só pelo portão triplo (alfa segue não resolvido; negativos gamma+gradiente/gamma+brilho recusam em ~105–113 s no módulo) (`backend/unified_shadow_wrinkle_local.py`, `backend/unified_session.py`), resgate quádruplo sombra+dobra+brilho+gamma — varredura de ln(gamma) e alfa sobre finalistas recusados do triplo, bacia própria 7,5 (score medido 7,021, gamma estimado 0,7408 p/ 0,65 verdadeiro), aceitação só pelo portão triplo na corrigida (RMSE bruto 3,511, margem de alfa 4,622, zero WRONG); integrado à cascata como estágio `shadow_wrinkle_local_gamma` após o triplo, reaproveitando o veredito dele e aceito só pelo portão quádruplo (alfa segue não resolvido; foto sombra+dobra+brilho40+gamma 0,65 aceita nele, zero WRONG; negativos gamma+gradiente e gamma+brilho 80 recusam nele sem pronto-errado, escalação pendente p/ o conjunto) (`backend/unified_shadow_wrinkle_local.py`, `backend/unified_session.py`).
, orçamento de tempo da cascata — `time_budget_s` impede estágio novo após estourar (primeiro sempre roda), `budget_exceeded`/`skipped_stages`/`elapsed_s` por estágio, sem pronto fingido (`backend/unified_session.py`); kraken-mount v0.6.1 registrado na matriz sem mudança de nota, orçamento sugerido por classe de foto (`limpa` 15 s → `desconhecida` 1200 s, string em `time_budget_s`) (`backend/unified_session.py`), auditoria de orçamento por classe com cenários reais limpa/termo_unico/gamma_composto (`audit_photo_class_budgets`) e teste caro das classes caras marcado `slow` p/ execução seletiva (`pytest.ini`, `--strict-markers`; `-m "not slow"` na suíte rápida), consistência interna na auditoria de orçamento — resultado contraditório (estouro abaixo do orçamento/aceitando/sem escalação, histórico fora do prefixo ou somando acima do total, cenário duplicado) recusado (`backend/unified_session.py`), proveniência de `max_stage` na auditoria — cascata truncada sem aceitar não mede a classe (plain+radial recusando passava como limpa), resultado registra `max_stage`, escalação sem estouro na cascata completa/aceite antes do fim do histórico/pulados desalinhados recusados (`backend/unified_session.py`), sufixo de pulados e limites do `max_stage` na auditoria — pulado parcial (estágio nem rodado nem pulado), aceite/histórico além do `max_stage`, histórico curto/vazio sem aceite nem estouro recusados (`backend/unified_session.py`), escalação sem estouro/max_stage, registro de histórico sem elapsed_s/accepted e estágio começando já no orçamento recusados; escalação derivada do estouro quando ausente (`backend/unified_session.py`), portão estatístico da correlação MaskFlags — slot raro inflava a acurácia bruta (96% sem auxiliar + flags constantes = 0,99 e `candidate_for_d` sem sinal); seleção do mapeamento por acurácia balanceada, baseline trivial reportado e candidato só com balanceada ≥0,95 e ≥10 linhas de cada classe por slot, senão `insufficient_slot_support` (`backend/mask_flags.py`), identificabilidade do mapeamento MaskFlags — bits perfeitamente correlacionados (flags só 0xF0/0x00) empatavam 24 permutações perfeitas e o `bit_for_slot` era arbitrário com `candidate_for_d`; equivalentes no topo agora são contados, bits ambíguos por slot reportados e empate gera `mapping_consistent_ambiguous` sem candidato (`backend/mask_flags.py`), pior slot da correlação MaskFlags — média balanceada 0,95 escondia slot com 0,80 (erra 20% das duas classes) e gerava `candidate_for_d`; candidato agora exige pior slot ≥0,95 (`mapping_consistent_weak_slot` sem candidato) e contraexemplos são só contados, sem expor chaves da tabela do titular (`backend/mask_flags.py`), rival aprovado nos portões da correlação MaskFlags — bits discordando em 4 de 200 linhas tinham mapeamento perfeito único no topo, mas a troca deles também passava em bruta/balanceada/pior slot (0,99/0,98) e gerava `candidate_for_d`; candidato agora exige ser o único `passing_mappings` aprovado, senão `mapping_consistent_ambiguous` (`backend/mask_flags.py`), sentinela zero de hash na correlação MaskFlags — ausência exportada como `0000000000000000`/`0x...0`/`null` contava como presente nos 4 slots e derrubava o veredito p/ `insufficient_data`; `_is_zero` aceita qualquer forma só de zeros (`backend/mask_flags.py`), chave duplicada com caixa diferente na correlação MaskFlags — a mesma peça (`780E8D12` x `780e8d12`) contava como peça nova e 15 peças duplicadas inflavam linhas/suporte até `candidate_for_d`; duplicada agora é detectada sem caixa (`backend/mask_flags.py`), chave duplicada com prefixo `0x`/zeros à esquerda na correlação MaskFlags — a mesma peça (`AB00CD` x `0xAB00CD` x `00ab00cd`) ainda contava como peça nova e 15 peças duplicadas viravam `candidate_for_d`; duplicada agora é detectada pela forma canônica do hash, sem colapsar chave não-hex (`backend/mask_flags.py`), hash agrupado com separadores na correlação MaskFlags — a mesma peça (`AB00CD` x `AB00-CD` x `0xAB00_CD`) ainda contava como peça nova e 15 peças duplicadas viravam `candidate_for_d`, e a sentinela zero agrupada (`0000-0000`) contava como presente; forma canônica e sentinela agora ignoram separadores `-`/`_`/espaço só em hash hex, sem colapsar chave não-hex (`K-001` ≠ `K001`) (`backend/mask_flags.py`), hash com invólucro GUID na correlação MaskFlags — a mesma peça (`AB00CD` x `{AB00-CD}` x `(ab00-cd)`) ainda contava como peça nova e 15 peças duplicadas viravam `candidate_for_d`, e a sentinela zero GUID (`{00000000-0000-...}`) contava como presente; normalização agora desembrulha `{}`/`()` só em hash hex, sem colapsar chave não-hex (`{K-001}` ≠ `K001`) (`backend/mask_flags.py`), hash entre aspas de exportação na correlação MaskFlags — a mesma peça (`AB00CD` x `"AB00CD"` x `'ab00cd'`) ainda contava como peça nova e 15 peças duplicadas viravam `candidate_for_d`, e a sentinela zero entre aspas (`"00000000"`) contava como presente; normalização agora desembrulha aspas simples/duplas em laço, inclusive sobre o GUID, sem colapsar chave não-hex (`"K-001"` ≠ `K001`) (`backend/mask_flags.py`), hash em forma de log na correlação MaskFlags — a mesma peça (`AB00CD` x `[AB00CD]` x `<ab00cd>` x `AB:00:CD`) ainda contava como peça nova e 15 peças duplicadas viravam `candidate_for_d`, e a sentinela zero `[00000000]` contava como presente; normalização agora desembrulha `[]`/`<>`/aspas curvas e remove separadores `:`/`.`, sem colapsar chave não-hex (`[K:001]` ≠ `K001`) (`backend/mask_flags.py`), hash com tabulação/fullwidth na correlação MaskFlags — a mesma peça (`AB00CD` x `AB<TAB>00CD` x dígitos fullwidth) ainda contava como peça nova e 15 peças duplicadas viravam `candidate_for_d`, e a sentinela zero com tabulação contava como presente; normalização agora aplica NFKC e remove qualquer whitespace interno, sem colapsar chave não-hex (`backend/mask_flags.py`), hash com caracteres invisíveis na correlação MaskFlags — a mesma peça (`AB00CD` x BOM/zero-width/hífen suave) ainda contava como peça nova e 15 peças duplicadas viravam `candidate_for_d`, e a sentinela zero invisível contava como presente; normalização agora remove invisíveis só em hash hex, sem colapsar chave não-hex (`backend/mask_flags.py`), coluna MaskFlags hex com valores só de dígitos na correlação — `"10"`/`"42"` eram lidos como decimal numa coluna hex e um mapeamento perfeito de 48 linhas saía falsificado (0,78); a base agora é da coluna, coluna só decimal segue decimal (`backend/mask_flags.py`), ingestão da exportação real da tabela MaskFlags — CSV do Excel pt-BR (delimitador `;`, texturas com `|`/`,`), BOM do Windows e cabeçalhos `MaskFlags`/`MaskTextures` morriam com `KeyError` e JSON com BOM devolvia zero linhas em silêncio; colunas normalizadas por alias, delimitador detectado no cabeçalho e coluna ausente vira erro nomeado (`backend/mask_flags.py`), escala da tabela real no motor MaskFlags — varrer as linhas dentro das 1.680 permutações passava de 120 s nas 11.171 peças; tabela de contingência bit×slot + presença cacheada dão o mesmo veredito em ~1 s, sem afrouxar portões (`backend/mask_flags.py`)., colunas por slot e flags binárias/float na ingestão MaskFlags — exportação com uma coluna por slot (`MaskTexture0`…`4`) morria como `mask_textures` ausente, flags `0b11110010` caíam no caminho hex e float de planilha (`242.0`) era recusado; as três formas carregam a mesma tabela e forma ambígua/incompleta recusa com erro nomeado (`backend/mask_flags.py`)., codificação/cabeçalhos pt-BR e texturas espaçadas na ingestão MaskFlags — UTF-16/cp1252 do Excel morriam com UnicodeDecodeError cru, cabeçalho acentuado ("Peça;MaskFlagsHex;Máscaras"), aliases hash/flags_hex/texturas, JSON {"records": [...]} com slots "slot0"…"slot4" e célula separada por espaço/"/" eram recusados; todas carregam a mesma tabela e forma ambígua recusa nomeada (`backend/mask_flags.py`)., pandas orient columns/split na ingestão MaskFlags — `orient="columns"` era lido como dump indexado pela chave ("key" virava peça) e `orient="split"` morria no erro genérico; as duas carregam a mesma tabela (inclusive colunas por slot) e índice divergente/coluna duplicada/largura errada recusam nomeados (`backend/mask_flags.py`)., sentinelas de valor faltante na ingestão MaskFlags — ausência como NaN do pandas (`to_json`), `<NA>`/`NaT`, `#N/A` do Excel ou `undefined` contava como textura presente nos 4 slots e derrubava um mapeamento perfeito p/ `insufficient_data`; agora são ausência (nenhuma é hash hex) e chave faltante recusa nomeada em vez de virar peça "nan" (`backend/mask_flags.py`), preâmbulo/cabeçalho repetido/índice
na ingestão MaskFlags — comentários e `sep=;` do Excel antes do
cabeçalho derrubavam a exportação, cabeçalho repetido de
concatenação saía como "fora de 0-255: 578" e posicional com
coluna de índice do pandas (4/8 colunas) era recusado; os três
carregam a mesma tabela sem afrouxar portões
(`backend/mask_flags.py`), exportação `.xlsx` nativa do Excel/LibreOffice na ingestão MaskFlags — o ZIP binário caía no decode cp1252 e morria com erro obscuro; 1ª planilha lida só com stdlib (sharedStrings/inlineStr/número, guarda de 64 MB) e convertida p/ o caminho CSV validado, `.xls` antigo recusa nomeado (`backend/mask_flags.py`), exportação `.ods` nativa do LibreOffice Calc na ingestão MaskFlags — o ZIP caía no erro "não é um .xlsx"; 1ª tabela com dados lida só com stdlib (`content.xml`: valor float canônico em vez do texto formatado pt-BR, repetições vazias enormes do Calc ignoradas, guarda de 64 MB) e convertida p/ o caminho CSV validado, `.odt`/ZIP estranho recusam nomeados (`backend/mask_flags.py`),
aba/tabela de capa antes dos dados na ingestão MaskFlags — pasta
`.xlsx`/`.ods` com "Leia-me" na 1ª aba derrubava a exportação
inteira como "sem cabeçalho reconhecido"; a aba/tabela com a
tabela MaskFlags agora é escolhida pelo caminho validado
(cabeçalho antes de posicional) e duas tabelas válidas
diferentes recusam como ambíguas (`backend/mask_flags.py`).

aba oculta com rascunho na ingestão MaskFlags — aba
`hidden`/`veryHidden` (.xlsx) ou tabela `table:display="false"`
(.ods) com outra tabela válida derrubava a exportação como
ambígua mesmo com os dados na aba visível; oculta agora só
entra se nenhuma visível carregar, e duas visíveis válidas
seguem recusando como ambíguas (`backend/mask_flags.py`).

título/banner antes do cabeçalho na ingestão MaskFlags — linha
de título/fonte/branco na mesma aba ou no CSV derrubava a
exportação inteira, porque só a 1ª linha era tentada como
cabeçalho; o cabeçalho (≥2 colunas reconhecidas, incluindo
`mask_flags` após preâmbulo) agora é localizado nos três
formatos e cabeçalho incompleto após título segue recusando
nomeado (`backend/mask_flags.py`).

rodapé total/nota após os dados na ingestão MaskFlags — linha
de total da Tabela do Excel ("Total geral" + contagem) e
nota/fonte numa célula só derrubavam a exportação inteira;
só o bloco final inequívoco agora é descartado nos três
formatos, linha igual no meio segue recusando e peça
"Total" com as 5 texturas segue dado (`backend/mask_flags.py`).

hash com marcador de texto do Excel na correlação MaskFlags — a
mesma peça (`AB00CD` x `'AB00CD` x `="AB00CD"`, formas de preservar
zero à esquerda no CSV) ainda contava como peça nova e 15 peças
duplicadas viravam `candidate_for_d`, e a sentinela zero
`="00000000"` contava como presente; normalização agora desembrulha
o marcador só em hash hex, sem colapsar chave não-hex
(`'K-001` ≠ `K001`) (`backend/mask_flags.py`).

campo duplicado com o mesmo nome na ingestão MaskFlags — o
`DictReader` colapsava `key,key`/`mask_texture_0` repetido e o
`json.loads` fazia o mesmo com chave repetida no objeto (inclusive
a mesma peça duas vezes no dump indexado), ficando com o último
valor em silêncio e trocando identidade/flags/textura sem aviso,
enquanto a coluna alias duplicada já recusava; forma ambígua
agora recusa nomeada nos dois formatos, coluna desconhecida
repetida segue tolerada (`backend/mask_flags.py`).

slots numerados de 1 a 5 na ingestão MaskFlags — ferramenta/UI
que numera "MaskTexture1"…"MaskTexture5" (ou dict `{"1": …, "5": …}`/
`slot1`…`slot5`) recusava a exportação inteira como incompleta/
desconhecida; conjunto completo 1-5 agora desloca p/ 0-4 nos dois
formatos, parcial 1-4 e misto 0-5 seguem recusando nomeados
(`backend/mask_flags.py`).

hash com prefixo de cor/log na correlação MaskFlags — a mesma
peça (`AB00CD` x `#AB00CD`) ainda contava como peça nova e 15
peças duplicadas viravam `candidate_for_d`, e a sentinela zero
`#00000000` contava como presente; normalização agora remove o
prefixo `#` só em hash hex, sem colapsar chave não-hex
(`#K-001` ≠ `K001`) (`backend/mask_flags.py`).

hash com travessão tipográfico na correlação MaskFlags — a mesma
peça (`AB00CD` x `AB00–CD` x `AB00—CD`, autocorretor de documento
trocando o hífen de agrupamento) ainda contava como peça nova e 15
peças duplicadas viravam `candidate_for_d`, e a sentinela zero
`0000–0000` contava como presente; travessões Unicode agora são
separador só em hash hex, sem colapsar chave não-hex (`K–001` ≠
`K001`) (`backend/mask_flags.py`).

tabela Markdown na ingestão MaskFlags — cópia de documento/issue
(`| key | mask_flags | … |` + separadora `|---|---|`) caía no
caminho CSV por `|` e a exportação inteira morria com
`MaskFlags inválido: '---'`; cabeçalho reconhecido + separadora
da mesma largura agora converte p/ o caminho CSV validado
(alinhamento `:---:`, `\|` escapado nas texturas, título antes,
tabelas concatenadas), separadora de largura errada e linha de
dados torta seguem recusando nomeados (`backend/mask_flags.py`).

tabela HTML na ingestão MaskFlags — cópia de ferramenta web /
`pandas.to_html` / Excel "salvar como página" caía no caminho
CSV e morria como "sem cabeçalho reconhecido"; cada `<table>`
agora vira CSV só com o texto das células (`<br>` = separador
`;`, script/style ignorados) e passa pelo caminho validado,
oculta (`display:none`) é rascunho, duas visíveis válidas
diferentes recusam como ambíguas (`backend/mask_flags.py`).

exportação XML na ingestão MaskFlags — `pandas.to_xml`,
`<records><record>` de ferramenta e Excel "salvar como XML"
(SpreadsheetML) caíam no caminho CSV e morriam como "sem
cabeçalho reconhecido"; registro XML agora vira dict p/ o
caminho validado (campo como elemento/atributo, texturas
como itens/slots) e SpreadsheetML vira CSV por aba com capa
pulada, campo repetido/`DOCTYPE` com entidade recusam
nomeados (`backend/mask_flags.py`).

exportação YAML na ingestão MaskFlags — dump de
ferramenta/config (`- key: …`, embrulho `records:`, indexado
pela chave, flow) caía no caminho CSV e morria como "sem
cabeçalho reconhecido"; subconjunto estrito agora vira a
mesma estrutura do JSON e passa pelo caminho validado,
detecção só com coluna conhecida em posição de campo e
âncora/tabulação/duplicado recusando nomeados
(`backend/mask_flags.py`).

exportação TOML na ingestão MaskFlags — dump de
ferramenta/config (`[[records]]`, `[chave]`, inline tables)
caía no caminho JSON e morria como "JSON/NDJSON inválido na
linha 1"; `tomllib` (stdlib) agora vira a mesma estrutura do
JSON e passa pelo caminho validado, detecção só com coluna
conhecida em posição de campo TOML e duplicado/array aberto/
valor sem aspas recusando nomeados (`backend/mask_flags.py`).

exportação INI na ingestão MaskFlags — dump de
ferramenta/config (uma seção `[chave]` por peça, valores sem
aspas) caía no caminho JSON e morria como "JSON/NDJSON
inválido na linha 1"; `configparser` (stdlib, sem interpolação,
estrito) agora vira a mesma estrutura do JSON indexado e passa
pelo caminho validado — seções numeradas `[record_N]` com a
chave dentro, slots por nome e registro único `[record]`
carregam; seção/campo duplicado, `[DEFAULT]` e chave interna
divergente recusam nomeados sem vazar a chave
(`backend/mask_flags.py`).

exportação SQL na ingestão MaskFlags — dump de
ferramenta/banco (sqlite `.dump`, mysqldump) caía no caminho
CSV e morria como "Sem linhas na exportação"; INSERT/REPLACE
agora vira dict p/ o caminho validado — lista de colunas,
ordem do CREATE TABLE (coluna `key` não é constraint),
posicional 3/7, `SET` do MySQL, slots por nome e moldura de
dump carregam, só valores literais; coluna duplicada,
INSERT…SELECT, valor não literal e cláusula que mudaria o
valor gravado recusam nomeados sem vazar a chave
(`backend/mask_flags.py`).


banco SQLite binário na ingestão MaskFlags — arquivo .db/.sqlite
da ferramenta caía no decode cp1252 e morria com
UnicodeDecodeError cru; desserializado em memória, só tabelas
reais (sem view/virtual), colunas reconhecidas vencem posicional
3/7, duas válidas diferentes recusam ambíguas e corrompido
recusa nomeado sem vazar chave (`backend/mask_flags.py`).

literal Python na ingestão MaskFlags — dump `repr()` de
console/ferramenta (`[{'key': …, 'mask_flags': 'F2', …}]`)
caía no caminho JSON e morria como "JSON/NDJSON inválido na
linha 1"; parser literal estrito (AST, nada executado) agora
vira a mesma estrutura do JSON e passa pelo caminho validado
— lista de dicts, indexado, `records`, slots por nome, tuplas
posicionais 3/7 e tupla única carregam; campo duplicado,
nome solto, chamada/operação e largura errada recusam
nomeados sem vazar a chave (`backend/mask_flags.py`).


tabela Lua na ingestão MaskFlags — dump de ferramenta de
jogo/mod (`return {{key = …, mask_flags = 'F2', …}}`) caía
no caminho CSV e morria como "sem cabeçalho reconhecido";
parser estrito (nada executado) agora vira a mesma estrutura
do JSON e passa pelo caminho validado — lista de tabelas,
indexado, `records = {...}`, slots por nome, tabela única e
posicionais 3/7 carregam; campo duplicado, nome solto,
chamada, concatenação e largura errada recusam nomeados sem
vazar a chave (`backend/mask_flags.py`).

objeto JS/JSON5 na ingestão MaskFlags — dump de ferramenta
web/console (`[{key: …, mask_flags: 'F2', …},]`, `const
records = […]`) caía no caminho JSON e morria como
"JSON/NDJSON inválido na linha 1"; parser estrito (nada
executado) agora vira a mesma estrutura do JSON e passa
pelo caminho validado — lista de objetos, indexado,
`{records: [...]}`, slots por nome, objeto único e
posicionais 3/7 carregam; campo duplicado, nome solto,
chamada, spread, template interpolado e largura errada
recusam nomeados sem vazar a chave (`backend/mask_flags.py`).

array PHP na ingestão MaskFlags — dump de ferramenta web
(var_export `array ('key' => …)`, `<?php return […]`,
`$records = […]` e print_r `Array ( [key] => … )`) caía no
caminho CSV e morria como "sem cabeçalho reconhecido";
parser estrito (nada executado) agora vira a mesma estrutura
do JSON e passa pelo caminho validado — lista de arrays,
indexado, `records`, slots por nome, array único e
posicionais 3/7 carregam; campo duplicado (inclusive após
coerção de chave numérica), variável, chamada, interpolação,
concatenação e largura errada recusam nomeados sem vazar a
chave (`backend/mask_flags.py`).

hash Ruby na ingestão MaskFlags — dump de ferramenta
(inspect `[{:key => …}]`, rocket com chave string, sintaxe
nova com `%w[…]`/`nil`, atribuição) caía no caminho PHP/JS
e morria nomeado; parser estrito (nada executado) agora vira
a mesma estrutura do JSON e passa pelo caminho validado —
lista de hashes, indexado, `records`, slots por nome, hash
único e posicionais 3/7 carregam; campo duplicado
(símbolo vs string), interpolação, chamada, constante e
largura errada recusam nomeados sem vazar a chave
(`backend/mask_flags.py`).

dump Java na ingestão MaskFlags — dump de ferramenta JVM
(`List.of(Map.of(...))`, `new ArrayList<>(...)`,
`Map.ofEntries(Map.entry(...))`, `new String[][]{{...}}`,
record posicional) caía no CSV/C# e morria nomeado; parser
estrito (nada executado) agora vira a mesma estrutura do
JSON e passa pelo caminho validado — lista de mapas,
indexado, `records`, slots por nome e posicionais 3/7
carregam; campo duplicado, variável, método, concatenação,
`Map.of` ímpar e largura errada recusam nomeados sem vazar
a chave (`backend/mask_flags.py`).

dump Go na ingestão MaskFlags — dump de ferramenta Go
(`fmt %#v`: `[]main.Record{{Key: ...}}`,
`map[string]Record{...}`, `records := []map[string]any{...}`)
caía no JS/CSV e morria nomeado; parser estrito (nada
executado) agora vira a mesma estrutura do JSON e passa
pelo caminho validado — lista de structs/maps, indexado,
`records`, slots por nome, struct único e posicionais 3/7
carregam; campo duplicado, variável, chamada, concatenação,
mistura com/sem chave e largura errada recusam nomeados
sem vazar a chave (`backend/mask_flags.py`).

dump Rust na ingestão MaskFlags — dump de ferramenta Rust
(Debug `{:#?}`: `vec![Record { ... }]`, `[Record { ... }]`,
`HashMap::from([...])` com `Some(...)`) caía no CSV/JS e
morria nomeado; parser estrito (nada executado) agora vira a
mesma estrutura do JSON e passa pelo caminho validado —
lista de structs, indexado, `records`, slots por nome,
tupla/tuple struct posicional e `const` com raw string
carregam; campo duplicado, shorthand/variável,
concatenação, método, struct update e largura errada
recusam nomeados sem vazar a chave (`backend/mask_flags.py`).

initializer list C++ na ingestão MaskFlags — dump de
ferramenta nativa (`std::vector<Record> records = {{...}}`,
designated initializer, array C, `std::map` indexado)
caía no CSV posicional e carregava identidade trocada em
silêncio; parser estrito (nada executado) agora vira a
mesma estrutura do JSON e passa pelo caminho validado —
lista de structs, indexado, `records`, slots por nome,
raw string/`nullptr`/`nullopt` e posicionais 3/7
carregam; campo duplicado, variável, chamada,
concatenação, designated misturado e largura errada
recusam nomeados sem vazar a chave
(`backend/mask_flags.py`).

dump Kotlin na ingestão MaskFlags — dump de ferramenta JVM
(`listOf(mapOf("key" to …))`, data class nomeada
`Record(key = …, maskFlags = …)`, mapa indexado com slots,
`arrayOf` posicional) caía no CSV e morria nomeado; parser
estrito (nada executado) agora vira a mesma estrutura do
JSON e passa pelo caminho validado — `Pair`, embrulho
`records`, string raw, binário e comentários aninhados
carregam; campo duplicado, variável, template,
concatenação, nomeado misturado e largura errada recusam
nomeados sem vazar a chave (`backend/mask_flags.py`).

dump Swift na ingestão MaskFlags — dump de ferramenta
macOS/iOS (dicionário `["key": …]`, struct rotulada
`Record(key: …, maskFlags: …)`, mapa indexado com slots,
tupla posicional sob `let`) caía no JSON/JS e morria
nomeado; parser estrito (nada executado) agora vira a
mesma estrutura do JSON e passa pelo caminho validado —
`records`, tupla rotulada, `Dictionary(uniqueKeysWithValues:)`,
string raw, octal e slots por índice inteiro carregam;
campo duplicado, variável, interpolação, concatenação,
rotulado misturado e largura errada recusam nomeados sem
vazar a chave (`backend/mask_flags.py`).

dump Dart na ingestão MaskFlags — dump de ferramenta
Flutter/Dart (`const records = <Map<String, Object?>>[...]`,
record nomeado `(key: '...', maskFlags: ...)`, construtor
com tipo declarado) caía no JS/Swift e morria nomeado;
parser estrito (nada executado) agora vira a mesma estrutura
do JSON e passa pelo caminho validado — indexado com slots,
`records`, `Map.fromEntries`/`MapEntry`, string raw+adjacente,
chave símbolo, conjunto de texturas e record posicional
carregam; campo duplicado, variável, interpolação, spread,
collection if/for, concatenação, nomeado misturado e largura
errada recusam nomeados sem vazar a chave
(`backend/mask_flags.py`).


dump Scala na ingestão MaskFlags — dump de ferramenta
JVM/Scala (`val records = List(Map("key" -> ...))`,
case class nomeada em `Vector(Record(...))`, indexado
com slots sob tipo anotado, `Tuple3` posicional,
chave símbolo `'key`, cons `:: Nil`, `Some`/binário)
caía no CSV/TOML e morria nomeado; parser estrito
(nada executado) agora vira a mesma estrutura do JSON
e passa pelo caminho validado — vizinhos Kotlin
(`listOf`) e Java (`List.of`/`var ... = Map.of`)
seguem nos parsers próprios; campo duplicado,
variável, interpolação, concatenação, spread e
largura errada recusam nomeados sem vazar a chave
(`backend/mask_flags.py`),
dump Elixir de ferramenta BEAM/Elixir (mapa
`%{key: ...}` sob `records = [...]`, par
`"key" => valor`, struct `%Record{...}`, keyword
list, tupla posicional, embrulho `records` com
sigil `~w`, indexado com slots sob binário e chave
átomo) caía no JS/Ruby e morria nomeado; parser
estrito (nada executado) agora vira a mesma
estrutura do JSON e passa pelo caminho validado —
vizinhos Ruby (hash sem `%{}`) e JS seguem nos
parsers próprios; campo duplicado, variável,
update de mapa, interpolação, concatenação,
keyword misturado com posicional e largura errada
recusam nomeados sem vazar a chave
(`backend/mask_flags.py`).

fuzz de truncamento/mutação da ingestão MaskFlags — dump
cortado no meio vazava `IndexError` cru em 13 formatos
(`"" in "\"'"` é True em Python: EOF caía no parser de
string), octal Go `0362`/`08`, separador Rust `24_` e
decimal Rust `042` vazavam `ValueError` cru; dispatch por
tupla, guardas de EOF e conversão numérica nomeada —
truncamento recusa nomeado e ~138 mil mutações sem crash
(`backend/mask_flags.py`).

notação científica na ingestão MaskFlags — float de planilha
(`2.42E+02`, pt-BR `2,42E+02`, `242e+0`) caía no caminho hex
pelo `e` do expoente e ainda marcava a coluna como hex,
deslocando a base dos valores só com dígitos; formas
inequívocas (separador decimal ou expoente com sinal) agora
carregam como decimal, `1E2` ambíguo segue hex e não inteiro
recusa nomeado (`backend/mask_flags.py`).

notação de base na ingestão MaskFlags — octal/binário
inequívoco de ferramenta/assembly/VB (`0o362`, `&O362`,
`362o`/`362q`, `&B11110010`, `%11110010`) recusava a
exportação inteira como inválido e o `b` de `&B101` marcava
a coluna como hex, deslocando a base dos valores só com
dígitos; agora carrega como o `0b`/`&H` já aceitos, zero na
notação é ausência e dígito fora da base recusa nomeado.
Sufixo `b`/`d` segue hex (`1B` = 0x1B): são dígitos hex
(`backend/mask_flags.py`).

marcador de texto do Excel na ingestão MaskFlags — a forma
de preservar texto no CSV (`'242`, `="242"`) já era aceita
no hash, mas na coluna MaskFlags recusava a exportação
inteira, e `="2.42E+02"` ainda marcava a coluna como hex
pelo `e` do expoente, deslocando a base dos valores só com
dígitos; o conteúdo agora carrega na base dele, conteúdo
inválido recusa nomeado e coluna hex de verdade segue hex
(`backend/mask_flags.py`).

marcador hex explícito na ingestão MaskFlags — o prefixo de
cor/log (`#F2`) já era aceito no hash, mas na coluna MaskFlags
recusava a exportação inteira, e marcador só com dígitos
(`$10`/`&H10`/`10h`) não marcava a coluna como hex, lendo o
`10` puro em decimal e deslocando bits; `#` carrega e
marcador explícito declara a base da coluna
(`backend/mask_flags.py`).

1. Rodar `backend/mask_flags.py` sobre a exportação local das 11.171
   peças (máquina do titular; só agregados no repo) para o veredito da
   hipótese mask_flags_enable_slots. (Fallback concluído em
   17/12/2026: marcadores R/G/B em DDS sintético com read-back.)
2. Acompanhar ShadowMountPlus #239/#237/#245 e kraken-mount #130; reavaliar
   provedores e a matriz pontuada a cada mudança documentada de
   compatibilidade.
3. Ao surgir metadado novo, promover elos F→E/D em `variant_link.py` e
   hipóteses E→D em `material_preset.py` somente com fonte registrada.

hash numérico na ingestão MaskFlags — hash exportado como
número (JSON/SQLite) era gravado como texto decimal
(`11206861`), que não casa com a mesma peça em hex
(`AB00CD`, contava duas vezes) e colide com a peça hex
`11206861`; o inteiro agora é o valor do hash (forma
canônica hex, chave e texturas), índice hex com campo
interno numérico casa, e negativo/float não inteiro
recusam nomeados (`backend/mask_flags.py`).
