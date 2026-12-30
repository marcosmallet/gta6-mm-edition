# Progresso da missão Muse

## 16/12/2026 — primeiro ciclo
- Auditoria: main em `ffa5eec` (PR #1 Material Studio, PR #2 DDS/Pack v2);
  arquitetura de provedores existente em `backend/providers.py` reaproveitada.
- Branch `muse/mm-texture-bridge` criada; `main` preservada.
- Implementado o primeiro componente funcional do M&M Texture Bridge
  (leitura do Pack v2, validação DDS BC7/mipmaps/hashes, registro e
  compatibilidade de provedores, plano de integração e diagnóstico JSON).
- 11 testes novos aprovados com fixtures sintéticas.
- Bloqueio principal inalterado: nenhum provedor nativo comprovado para
  textura de vestuário em PPSA38500 01.002.002.
- Próxima implementação: laboratório gráfico independente (ciclo de vida).

## 17/12/2026 — laboratório de ciclo de vida
- Implementado `backend/texture_lab.py`: slots de material, alternância
  original/personalizada, nove mipmaps, cache com orçamento/evicção,
  controle 674 imutável, restauração verificada e diagnóstico.
- 8 testes novos; Bridge+Lab somam 19 aprovados.
- Cadência de desenvolvimento intensificada por M2 para ciclos a cada 2h.
- Próxima implementação: matriz pontuada de alternativas de integração.

## 17/12/2026 — matriz pontuada de alternativas
- Sincronização: `origin/main` segue em `ffa5eec`; branch local
  `muse/mm-texture-bridge` estava 2 commits à frente, sem sobrescrita.
- Fonte primária reverificada: ShadowMountPlus em 1.7beta12,
  kraken-mount em v0.5.1; issues #239/#237/#245 e #130 sem correção
  documentada para o alvo. Nenhuma evidência elevada (A–F inalterados).
- Implementado `backend/integration_matrix.py`: critérios com pesos
  somando 100, justificativa e fonte obrigatórias para nota positiva,
  evidência F sem pontuação, ranking determinístico, lacuna até o
  portão e saída JSON/Markdown. Documento gerado em
  `docs/INTEGRATION_MATRIX_SCORED.md`.
- Resultado: laboratório local 82 (D, não nativo); melhor nativa 28
  (VI-Patch, C, zero em vestuário/preservação/restauração). Nenhuma
  alternativa passa no portão; integração nativa segue bloqueada.
- 14 testes novos; Bridge+Lab+Matriz somam 33 aprovados.
- Próxima implementação: vínculo variante 4215264C → kit/estado →
  drawable, ou modelo de preset/paleta/canais se faltar metadado.

## 17/12/2026 — vínculo variante → kit/estado → drawable
- Sincronização: `origin/main` segue em `ffa5eec` (PRs #1/#2 fechados, sem
  issues novas); branch local sem sobrescrita.
- Fonte primária reverificada: ShadowMountPlus 1.7beta12, kraken-mount
  v0.5.1; issues #239/#237/#245 e #130 com mesmo estado/comentários.
  Nenhuma evidência capaz de resolver a integração nativa; A–F inalterados.
- Implementado `backend/variant_link.py`: cadeia de identidade em 7 etapas
  (item/variante → registro de camada → categoria → kit/estado → drawable
  → LOD/slots/shader/UV → entrada de textura), com regras que impedem
  elevar hipótese (F sem destino, E exige justificativa, A/B/C proibidos
  na cadeia local) e simetria do controle 674 (só id do registro e hash
  da textura diferem). Documento gerado em `docs/VARIANT_LINK.md`.
- Resultado: 4 elos confirmados (D), 3 desconhecidos (F: kit/estado,
  drawable, LOD/slots/shader/UV); `native_ready=false`. O candidato de
  família `tshirtcrewneck_mr1_012...` segue sem vínculo à entrada 1019.
- 12 testes novos; Bridge+Lab+Matriz+Vínculo somam 45 aprovados.
- Próxima implementação: preset/paleta/canais (780E8D12 × 99DDD0B0),
  ou atualizar CHANGELOG/STATUS/NEXT_STEPS.

## 17/12/2026 — preset, paleta e canais (780E8D12 × 99DDD0B0)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita. Fonte primária reverificada: ShadowMountPlus 1.7beta12
  (issue #239 aberta, sem correção) e kraken-mount #130 sem correção
  documentada para o alvo. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados.
- Implementado `backend/material_preset.py`: slots 0–4 com textura/tint
  das duas variantes, diff bruto (ColorTint, MaskFlags F2×C0, XOR 32,
  bits 1/4/5), regra testável de que só o slot 4 é editável (1 chave;
  slots 0–3 compartilhados por 233/86/107/91 chaves) e 4 hipóteses de
  canal (3×E, 1×F) com teste de falsificação obrigatório. Documento
  gerado em `docs/MATERIAL_PRESET_CHANNELS.md`.
- Resultado: `GarmentPreset`/herança segue F e a cor final não é
  previsível só pelos valores brutos; `color_predictable=false`.
- 13 testes novos; Bridge+Lab+Matriz+Vínculo+Preset somam 58 aprovados,
  ruff limpo nos arquivos novos.
- Próxima implementação: atualizar CHANGELOG/STATUS/NEXT_STEPS, ou
  correlação MaskFlags × máscaras nas 11.171 peças se houver tabela local.

## 17/12/2026 — documentos de estado atualizados (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita. Fonte primária reverificada: ShadowMountPlus
  #239/#237/#245 e kraken-mount #130 sem correção documentada para o
  alvo. Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`.
- Item 1 do backlog concluído: CHANGELOG.md, docs/STATUS.md e
  docs/NEXT_STEPS.md atualizados do estado de 12/12/2026 para o
  pós-Material Studio/Pack v2 e ciclos Muse.
- Implementado `backend/docs_consistency.py`: marcadores obrigatórios
  do estado atual, links internos resolvidos e data de STATUS nunca
  anterior à última entrada do CHANGELOG.
- 6 testes novos; suíte dos ciclos Muse soma 64 aprovados, ruff limpo
  nos arquivos novos.
- Próxima implementação: correlação MaskFlags × máscaras nas 11.171
  peças, se a tabela local estiver acessível.

## 17/12/2026 — correlação MaskFlags + marcadores R/G/B (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita. Fonte primária reverificada: ShadowMountPlus #239
  (SIGBUS PPSA38500 FW 13.60, sem correção) e kraken-mount #130
  (streaming FW 11.40, sem correção para o alvo). Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados.
- A tabela real das 11.171 peças não está neste clone (dado da cópia
  do titular, PSO 0x2040000): correlação real segue pendente de
  exportação local, sem publicar dados brutos.
- Implementado `backend/mask_flags.py`: ingestão JSON/CSV, contingência
  MaskFlags × nº de máscaras, estatísticas por bit, Pearson
  popcount × aux, busca do melhor mapeamento injetivo bit→slot com
  contraexemplos e vereditos que nunca elevam evidência sozinhos
  (perfeito = só `candidate_for_d`; quebra = falsifica mapeamento
  simples; <30 linhas = `insufficient_data`, caso branca/controle).
  Marcadores sintéticos slot 4: grade 3×2 R/G/B/cinza128/branco/preto
  com interpretação por hipótese e controle 674 intacto.
  Documento gerado em `docs/MASK_FLAGS_CORRELATION.md`.
- 11 testes novos; suíte dos ciclos Muse soma 75 aprovados, ruff limpo
  nos arquivos novos.
- Próxima implementação: rodar a correlação sobre a exportação local
  das 11.171 peças (na máquina do titular) ou, sem ela, marcadores
  R/G/B no DDS sintético do Pack v2 com leitura de volta.

## 17/12/2026 — marcadores R/G/B no DDS sintético (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita. Fonte primária reverificada: ShadowMountPlus
  #239/#237/#245 e kraken-mount #130 sem correção documentada para
  PPSA38500 01.002.002 FW 13.60. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
- Fallback do backlog executado (tabela real das 11.171 peças segue
  fora deste clone): implementado `backend/marker_dds.py` — grade
  3×2 R/G/B/cinza128/branco/preto do slot 4 em DDS BC7 sRGB (DXGI 99)
  1024×1024 com 9 mipmaps e mesmo tamanho do DDS do Pack v2
  (1.398.244 bytes), via blocos BC7 modo 6 de cor constante gerados
  sem encoder externo (erro ≤1/canal pelo p-bit compartilhado).
  Read-back independente (Pillow DDS + decodificador BC7 por mip)
  amostra os centros dos patches nos mips ≥64: `readback_ok=true`,
  erro máximo 1. Pacote próprio determinístico `mm-marker-pack/1`
  (manifest/audit/hashes); não entra no Pack v2, amarrado por hash ao
  TEST 001 e ao alfa na estampa. Documento gerado em
  `docs/MARKER_DDS_READBACK.md`; controle 674 intacto.
- 12 testes novos; suíte dos ciclos Muse soma 87 aprovados, ruff
  limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliar provedores
  a cada mudança documentada das issues monitoradas.

## 17/12/2026 — legibilidade de mips por filtro (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (8 commits à frente antes deste ciclo). Fonte primária
  reverificada: ShadowMountPlus #239/#237/#245 e kraken-mount #130 sem
  correção documentada para PPSA38500 01.002.002 FW 13.60. Nenhuma
  evidência capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login neste ambiente: push/PR
  seguem bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente independente dos bloqueios executada (tabela real das 11.171
  peças segue fora deste clone): implementado
  `backend/mip_legibility.py` — carta sintética de traços/texto nos 9
  mips × 4 filtros do autor de DDS × fundos claro/cinza/escuro, com
  MAE/PSNR vs BOX, retenção de contraste, energia de gradiente e menor
  traço legível (≥50% do contraste cheio). Documento gerado em
  `docs/MIP_LEGIBILITY.md`; controle 674 não lido nem alterado.
- Resultado (evidência D): BOX preserva traço de 16 px em 64×64 contra
  32 px dos demais; bilinear (padrão atual) tem pior retenção de
  contraste a distância (~0,80) e maior MAE; Lanczos lidera contraste
  entre não-BOX (~0,89), bicubic tem menor MAE deles. Trocar o padrão
  exige decisão registrada.
- 10 testes novos; suíte dos ciclos Muse soma 97 aprovados, ruff limpo
  nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, decisão sobre o filtro
  padrão de mip ou reavaliação de provedores a cada mudança das issues.

## 17/12/2026 — marcadores de orientação UV (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (9 commits à frente antes deste ciclo). Fonte primária
  reverificada: ShadowMountPlus segue em 1.7beta12, issues
  #239/#237/#245 sem correção documentada; kraken-mount #130 fechada
  sem correção para PPSA38500 01.002.002 FW 13.60. API do GitHub com
  rate limit no IP compartilhado — verificação feita nas páginas das
  issues/releases. Nenhuma evidência capaz de resolver a integração
  nativa; A–F inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (blocker 2 pede marcadores de
  orientação no UV; tabela real das 11.171 peças segue fora deste
  clone): implementado `backend/uv_orientation.py` — DDS BC7 sRGB
  1024×1024, 9 mipmaps, mesmo tamanho do Pack v2 (1.398.244 bytes),
  cantos únicos TL vermelho/TR verde/BR branco/BL azul + centro
  cinza128, assimétrico sob as 8 transformações diedrais, só slot 4.
  Classificador de cantos observados com margem para a 2ª hipótese e
  vereditos que recusam concluir (`incompatible` se tint/paleta
  afastar algum canto >90 RGB; `ambiguous` se margem <40). Pacote
  próprio determinístico `mm-orientation-pack/1`; documento gerado em
  `docs/UV_ORIENTATION.md`; controle 674 intacto.
- Resultado (evidência D): read-back classifica `identity` nos mips
  ≥64 com erro máximo 1; as 8 transformações do Pillow são recuperadas
  corretamente em teste; orientação no jogo continua desconhecida (F).
- 17 testes novos; suíte dos ciclos Muse soma 114 aprovados, ruff
  limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, decisão sobre o filtro
  padrão de mip ou reavaliação de provedores a cada mudança das issues.

## 17/12/2026 — classificador de observação de canais (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (PRs #1/#2 fechados,
  nenhum aberto); branch local sem sobrescrita (10 commits à frente
  antes deste ciclo). Fonte primária reverificada: ShadowMountPlus
  segue em 1.7beta12, issues #239/#237/#245 sem correção documentada;
  kraken-mount segue em v0.5.1, #130 sem correção para
  PPSA38500 01.002.002 FW 13.60. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`. GitHub CLI
  sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (fecha a ferramenta de falsificação
  das hipóteses de canal; tabela real das 11.171 peças segue fora
  deste clone): implementado `backend/channel_observation.py` —
  classifica a cor observada dos 6 patches R/G/B do slot 4 entre 10
  hipóteses (direto, tint ARGB/ABGR, cinza, máscara R, 5 permutações)
  ajustando sombreamento escalar por mínimos quadrados, com recusa
  `ambiguous` (margem RMSE <6) e `incompatible` (RMSE >20).
  Documento gerado em `docs/CHANNEL_OBSERVATION.md`; controle 674
  intacto.
- Resultado (ferramenta D, hipóteses seguem E): o `ColorTint` da
  branca (`FFDCE3E5`, 220/227/229) é quase neutro — direto × tint
  diferem por RMSE ≈2,4–2,7 após ajustar o sombreamento, logo
  **inseparáveis** com estes marcadores e exposição livre; o
  classificador devolve `ambiguous` para a família. Desvio máximo
  direto × tint de 35/255 por canal: sob qualquer uma das duas, a
  foto RGB é preservada a ±14% de escurecimento quase neutro. Cinza,
  máscara R e permutações se separam por RMSE ≥79.
- 17 testes novos; suíte dos ciclos Muse soma 131 aprovados, ruff
  limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, decisão sobre o filtro
  padrão de mip ou reavaliação de provedores a cada mudança das issues.

## 17/12/2026 — decisão do filtro de mip: BOX como padrão (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (11 commits à frente antes deste ciclo). Fonte primária
  reverificada: ShadowMountPlus segue em 1.7beta12, issues
  #239/#237/#245 sem correção documentada; kraken-mount segue em
  v0.5.1, #130 sem correção para PPSA38500 01.002.002 FW 13.60.
  Nenhuma evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login: push/PR
  seguem bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (decisão pendente desde o ciclo
  12:53; tabela real das 11.171 peças segue fora deste clone):
  `backend/mip_legibility.py` ganhou a métrica de massa de alfa por
  nível — deriva máxima BOX 0,000458 contra bilinear 0,008363,
  bicubic 0,007872 e lanczos 0,008608 (~17× menor). Somada ao traço
  legível de 16 px em 64×64 (demais: 32 px) e à pior retenção de
  contraste do bilinear (~0,80), a decisão foi registrada: BOX é o
  `DEFAULT_FILTER` de `backend/dds_author.py` e o padrão da interface
  (`src/DdsProduction.tsx`); os demais filtros seguem selecionáveis.
  Documento regenerado em `docs/MIP_LEGIBILITY.md`; controle 674
  intacto. Evidência D (laboratório); confirmação na peça/jogo segue
  pendente de referência fotométrica.
- 2 testes novos; suíte dos ciclos Muse soma 133 aprovados, ruff
  limpo nos arquivos alterados. Frontend sem `node_modules` neste
  clone: build/testes TS não executados (mudança é só o valor padrão
  e o rótulo da opção).
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 17/12/2026 — legibilidade a distância (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (12 commits à frente antes deste ciclo). Fonte primária
  reverificada: HEADs externos idênticos aos commits já registrados
  (ShadowMountPlus `9655b9d`, 1.7beta12, #239 sem correção;
  kraken-mount `b24681e`, v0.5.1, #130 sem correção para
  PPSA38500 01.002.002 FW 13.60). Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`. GitHub CLI
  sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (pendência de qualidade em
  REMAINING_BLOCKERS: ensaio de legibilidade a distância; tabela real
  das 11.171 peças segue fora deste clone): implementado
  `backend/distance_legibility.py` — modelo paramétrico com duas
  lentes: angular (largura de estampa assumida 15–30 cm, largura real
  segue F; limiares convencionais 5′/10′/20′) e tela/mip (estampa de
  S px na tela ⇒ mip ≈log2(1024/S), limiar ≥6 px e confortável ≥10 px
  de tela). Documento gerado em `docs/DISTANCE_LEGIBILITY.md`;
  controle 674 intacto.
- Resultado (evidência D): com estampa assumida de 25 cm, texto
  confortável (10′) pede caractere ≥12/24/36/60/120 px a 1/2/3/5/10 m;
  na lente de tela, estampa a 128 px (mip ≈3) pede ≥80 px e a 64 px
  (mip ≈4) ≥160 px. Nomes grandes leem de longe; texto miúdo só de
  perto, independentemente do filtro de mip. Confirmação na peça/jogo
  segue pendente de referência fotométrica.
- 19 testes novos; suíte dos ciclos Muse soma 152 aprovados, ruff
  limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — sessão conjunta de observação (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (13 commits à frente antes deste ciclo). Fonte primária
  reverificada: HEADs externos idênticos aos registrados
  (ShadowMountPlus `9655b9d`, 1.7beta12, #239/#237/#245 sem correção;
  kraken-mount `b24681e`, v0.5.1, #130 sem correção para
  PPSA38500 01.002.002 FW 13.60). Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`. GitHub CLI
  sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): implementado `backend/observation_session.py` —
  une orientação UV + canais do slot 4 num veredito único
  (`ready_for_review`/`inconclusive`/`incompatible`/
  `blocked_provenance`) com proveniência obrigatória (fonte, variante,
  entrada 1019, controle 674 intacto, arte sintética, quem/quando).
  Ambiguidade de canal restrita à família direta/tint é aceitável para
  revisão (foto RGB preservada a ±14% quase neutro), registrada como
  ambiguidade, nunca como classificação. Documento gerado em
  `docs/OBSERVATION_SESSION.md`; controle 674 intacto.
- Resultado (evidência D): auto-teste sintético identidade+direto ⇒
  orientação `classified` (margem 721,25), canal `ambiguous` só na
  família direta/tint, sessão `ready_for_review`. Nenhum veredito
  eleva evidência sem fonte registrada e revisão humana.
- 13 testes novos; suíte dos ciclos Muse soma 165 aprovados, ruff
  limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — calibração fotométrica dos patches (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (14 commits à frente antes deste ciclo). Fonte primária
  reverificada: HEADs externos idênticos aos registrados
  (ShadowMountPlus `9655b9d`, 1.7beta12, #239 sem correção;
  kraken-mount `b24681e`, v0.5.1, #130 sem correção para
  PPSA38500 01.002.002 FW 13.60). Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`. GitHub CLI
  sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): implementado
  `backend/photometric_calibration.py` — normaliza os 6 patches do
  slot 4 pelas âncoras neutras black/gray128/white (afim por canal),
  com portões que recusam calibrar (`calibration_unreliable`) em faixa
  dinâmica <60, branco clipado, preto esmagado ou resíduo do gray128
  >12 (suspeita de gamma/tone mapping). Integrado à sessão conjunta
  via `calibrate_patches=True` (recusa ⇒ classificação bruta, registrada).
  Documento gerado em `docs/PHOTOMETRIC_CALIBRATION.md`; controle 674
  intacto.
- Resultado (evidência D): sob distorção forte sintética (ganhos
  1,25/1,0/0,70, offset 25, exposição 0,7) a classificação bruta é
  `incompatible` (RMSE ≈29) para todas as famílias; calibrada, o RMSE
  cai a ≈0–2,7 e cinza/máscara R/permutações voltam a `classified`,
  enquanto direto × tint seguem `ambiguous` na família — normalizar
  por canal apaga a assinatura de tinta, limite registrado no
  resultado (`erases_tint_signature=true`).
- 13 testes novos; suíte dos ciclos Muse soma 178 aprovados, ruff
  limpo nos arquivos novos/alterados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — robustez de captura do marcador (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (15 commits à frente antes deste ciclo). Fonte primária:
  HEADs externos idênticos aos registrados (ShadowMountPlus `9655b9d`,
  kraken-mount `b24681e`); API de issues do GitHub com rate limit neste
  ciclo, sem evidência nova de correção para #239/#237/#245/#130.
  Nenhuma evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login: push/PR
  seguem bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): medido que o classificador cru de cantos recusa
  captura perfeita apenas escurecida — exposição 0,55 já é
  `incompatible` nas 8 transformações. Implementado
  `backend/capture_robustness.py`: classificação por cromaticidade
  (invariante a exposição/gamma; portões de canto escuro soma<30 e
  distância/margem) + amostragem por mediana da região do canto +
  arnês de degradação. Integrado à sessão conjunta via
  `chromaticity_fallback=True` (opt-in, só quando o cru recusa;
  veredito cru registrado em `orientation_raw`). Documento gerado em
  `docs/CAPTURE_ROBUSTNESS.md`; controle 674 intacto.
- Resultado (evidência D): exposição 0,5/0,35 — cru recusa 8/8,
  cromaticidade classifica 8/8; ruído σ40, JPEG q30 e blur+64 corretos
  nas duas vias; monocromático recusado nas duas (nunca orientação por
  luminância); zero classificações erradas em todo o arnês.
  Cromaticidade apaga intensidade/tint: só orienta.
- 12 testes novos; subconjunto dos ciclos (13 arquivos) com 171
  aprovados, ruff limpo nos arquivos novos/alterados. Falha
  pré-existente alheia ao ciclo em `tests/test_color.py`
  (recurso ausente neste clone) não foi tocada.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — marcador e classificador do canal alfa (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (16 commits à frente antes deste ciclo). Fonte primária
  reverificada: HEADs externos idênticos aos registrados
  (ShadowMountPlus `9655b9d`, kraken-mount `b24681e`); issues
  #239/#237/#245 e #130 relidas na página, sem correção documentada
  para PPSA38500 01.002.002 FW 13.60 (a análise NSFS/fakelib da #239
  já constava na matriz). Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`. GitHub CLI
  sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone; semântica do alfa da 1019 era F sem ferramenta de
  falsificação): implementado `backend/alpha_observation.py` —
  marcador 6×2 magenta/ciano × alfa 0/51/102/153/204/255 só no slot 4
  em DDS BC7 sRGB 1024×1024, 9 mipmaps, mesmo tamanho do Pack v2
  (1.398.244 bytes), read-back RGBA com erro máximo 1 (mips ≥ 64).
  Classificador dos 12 patches entre 7 hipóteses E (ignorado, blend
  sRGB, blend linear com EOTF exata, pré-multiplicado alfa², cutout
  ≥128, cutout >0, invertido), ajustando sombreamento e cor de base
  por mínimos quadrados, com recusas `ambiguous` (margem < 6) e
  `incompatible` (RMSE > 20). Integrado à sessão conjunta via
  `alpha_patches` opt-in. Documento gerado em
  `docs/ALPHA_OBSERVATION.md`; controle 674 intacto.
- Resultado (evidência D): as 7 hipóteses se classificam corretamente
  com margem mínima de 15,5 RMSE (blend sRGB × linear) — sem família
  inseparável, contra ≈2,4–2,7 da família direta/tint RGB; robusto a
  base/sombreamento variados e ruído σ4. Uma observação autorizada
  decide se a arte precisa de fundo sob transparência, alfa binário
  ou pré-multiplicação; hipóteses seguem E.
- 40 testes novos; subconjunto dos ciclos (16 arquivos) com 230
  aprovados, ruff limpo nos arquivos novos/alterados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — robustez de captura do marcador de alfa (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (17 commits à frente antes deste ciclo). Fonte primária
  reverificada: HEADs externos idênticos aos registrados
  (ShadowMountPlus `9655b9d`, kraken-mount `b24681e`); issues #239 e
  #130 relidas na página, sem correção documentada para PPSA38500
  01.002.002 FW 13.60. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`. GitHub CLI
  sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): medido que o classificador de alfa absorve
  exposição pura, mas ganhos de balanço de branco por canal
  (1,25/1,0/0,70 — caso normal de foto/captura com WB automático)
  fazem as 7 hipóteses serem recusadas. Implementado
  `backend/alpha_capture_robustness.py`: ajuste de ganho+base por
  canal para as 7 hipóteses (blend linear com ganho por canal na
  alternância), mesmos portões (`ambiguous` margem < 6,
  `incompatible` RMSE > 20), integrado à sessão conjunta via
  `alpha_gain_fallback=True` (opt-in, só quando o cru recusa;
  veredito cru registrado em `alpha_raw`). Documento gerado em
  `docs/ALPHA_CAPTURE_ROBUSTNESS.md`; controle 674 intacto.
- Resultado (evidência D): balanço de branco recuperado exatamente
  (RMSE ≈ 0, margem mínima 17,3; com exposição 0,6 combinada, margem
  ≥ 10,4) e nenhuma hipótese errada vence em cenário algum do arnês
  (8 cenários × 7 hipóteses). Gamma/offset não são corrigidos: a
  margem encolhe (gamma 0,7: blend sRGB a 0,14 RMSE do blend linear)
  e o veredito vira `ambiguous` — recusa honesta. Ganho por canal
  apaga a assinatura de tinta/base; via crua segue primária.
- 18 testes novos; subconjunto alfa/sessão/captura com 83 aprovados,
  ruff limpo nos arquivos novos/alterados. Suíte completa (sem
  `test_color.py`): 381 aprovados, 8 pulados; 3 falhas + 7 erros
  pré-existentes alheios ao ciclo (recursos ausentes neste clone em
  `test_runtime.py`, `test_shadowmount.py`, `test_shirt_audit.py`,
  `test_api.py`) não foram tocados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — amostragem em perspectiva dos marcadores (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (18 commits à frente antes deste ciclo). Fonte primária:
  HEADs externos idênticos aos registrados (ShadowMountPlus `9655b9d`,
  kraken-mount `b24681e`); kraken-mount #130 relida na página, sem
  correção documentada para PPSA38500 01.002.002 FW 13.60. Nenhuma
  evidência capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem bloqueados
  até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): os amostradores de cantos/patches pressupunham
  imagem recortada e alinhada; uma observação real tende a ser foto
  com rotação/perspectiva. Implementado
  `backend/perspective_sampling.py`: homografia UV→foto a partir do
  quadrilátero geométrico tl/tr/br/bl (identificar cantos pela cor
  apagaria a transformação UV), amostragem por mediana de região dos
  cantos de orientação e dos 12 patches de alfa, portões de qualidade
  (convexo, aresta mínima 48px, janela dentro da imagem — violação
  recusa com erro). Documento gerado em
  `docs/PERSPECTIVE_SAMPLING.md`; controle 674 intacto. Detecção
  automática do quadrilátero fica fora do escopo.
- Resultado (evidência D): arnês de warp sintético com 4
  quadriláteros (alinhado com margem, rotação 15°, trapézio, lateral)
  recupera 32/32 transformações de orientação (exposição 0,6, ruído
  σ6, via cromaticidade) e 28/28 hipóteses de alfa (exposição 0,75,
  ruído σ4, via ganho por canal); quadrilátero deslocado para o fundo
  recusa como `incompatible`, nunca classifica inventado.
- 66 testes novos; subconjunto perspectiva/captura/alfa/sessão com
  109 aprovados, ruff limpo nos arquivos novos/alterados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — canais em perspectiva + sessão direto da foto (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (19 commits à frente antes deste ciclo). Fonte primária:
  kraken-mount #130 relida na página (FW 11.40, sem correção para
  PPSA38500 01.002.002 FW 13.60); busca não trouxe correção nova de
  ShadowMountPlus #239/#237/#245. Nenhuma evidência capaz de resolver
  a integração nativa; A–F inalterados, `native_ready=false`. GitHub
  CLI sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo. Execução no clone sob a autorização de M2 de
  18/12/2026 06:18.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): a amostragem em perspectiva cobria orientação e
  alfa, mas não os patches R/G/B de canal, e a sessão conjunta só
  aceitava cores pré-amostradas. Implementado
  `sample_channel_patches`/`classify_channel_photo` em
  `backend/perspective_sampling.py` (grade 3×2, mediana, mesmos
  portões) e `evaluate_photo()` em `backend/observation_session.py`
  (imagem + quadrilátero geométrico por marcador, fallbacks de
  captura ligados, quadriláteros registrados em `sampling`).
  Documentos regenerados: `docs/PERSPECTIVE_SAMPLING.md`,
  `docs/OBSERVATION_SESSION.md`, `docs/CHANNEL_OBSERVATION.md`;
  controle 674 intacto.
- Achado do arnês (evidência D): quadrilátero deslocado para fundo
  uniforme escuro cabia como `ambiguous` no classificador de canais
  (RMSE 15,85 com sombreamento livre baixo). Adicionado portão de
  faixa dinâmica mínima 40 em `backend/channel_observation.py`
  (fundo uniforme ⇒ `incompatible`; exposição real 0,2, faixa 51,
  segue classificando).
- Resultado (evidência D): warp sintético de canais 40/40 (4
  quadriláteros × 10 hipóteses; fora da família classifica exato,
  família direta/tint segue `ambiguous` só dentro da família);
  sessão por foto sintética `ready_for_review` (identidade + família
  e rot90_cw + perm_grb + alfa blend sRGB). Hipóteses seguem E.
- 47 casos de teste novos; subconjunto
  perspectiva/sessão/canais/calibração/alfa/captura com 226
  aprovados, ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — marcador unificado orientação+canais+alfa (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (20 commits à frente antes deste ciclo). Fonte primária:
  HEADs externos idênticos aos registrados (ShadowMountPlus `9655b9d`,
  1.7beta12; kraken-mount `b24681e`, v0.5.1); kraken-mount #130 relida
  (FW 11.40, sem correção para PPSA38500 01.002.002 FW 13.60) e busca
  sem correção nova de ShadowMountPlus #239/#237/#245. Nenhuma
  evidência capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem bloqueados
  até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): os três marcadores separados exigiam três trocas
  de textura/observações e cada classificador assumia as outras
  dimensões resolvidas. Implementado `backend/unified_marker.py` —
  layout único sem sobreposição (cantos de orientação + grade 3×2 de
  canais, alfa 255; grade 6×2 de alfa amarelo/azure) em DDS BC7 sRGB
  1024×1024, 9 mipmaps, mesmo tamanho do Pack v2 (1.398.244 bytes),
  read-back dos 22 centros com erro máximo 1; classificador conjunto
  sobre 560 combinações (8 transformações × 10 canais × 7 alfas) com
  pipeline assumido canal → alfa sobre a base → sombreamento,
  amostragem nos centros colocados por cada transformação candidata
  (pontos geométricos fixos cairiam nas bordas das grades rodadas),
  resolução por dimensão e sessão de uma foto só com proveniência
  (`evaluate_photo`). Documento gerado em `docs/UNIFIED_MARKER.md`;
  controle 674 intacto.
- Achados do arnês (evidência D): linhas de alfa magenta/ciano
  deixariam blend sRGB × linear inseparável sob canal monocromático
  (margem ≈3,2) e amarelo/azul seriam exatamente degenerados com
  `perm_grb` sob alfa invertido (RMSE 0 nas duas); amarelo/azure
  (luma 226/48) resolve os dois. Arnês de 128 combinações
  representativas: 96 classificadas por inteiro, 32 ambíguas só na
  família direta/tint, transformação e alfa resolvidos em 128/128.
  Hipóteses seguem E.
- 38 testes novos; subconjunto unificado/sessão/perspectiva/canais/
  alfa/captura com 251 aprovados, ruff limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — robustez de captura do marcador unificado (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (21 commits à frente antes deste ciclo). Fonte primária:
  HEADs externos idênticos aos registrados (ShadowMountPlus `9655b9d`,
  1.7beta12; kraken-mount `b24681e`, v0.5.1); nenhuma correção nova
  documentada de ShadowMountPlus #239/#237/#245 ou kraken-mount #130
  para PPSA38500 01.002.002 FW 13.60. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2 conectar o
  GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): o classificador unificado ajustava sombreamento
  escalar; medido que balanço de branco (1,15; 1,0; 0,82) já faz RGB
  direto ser lido como tint, deixa o alfa sem resolução e leva o RMSE
  a 9–17 (limiar 20), e balanço forte (1,3; 0,9; 0,7) recusa tudo.
  Implementado `backend/unified_capture_robustness.py`: mesmas 560
  combinações com ganho/offset por canal sobre o compósito
  (reparametrização linear exata; blend linear por alternância),
  portões de plausibilidade com penalidade, sessão de foto com
  proveniência. Gamma não é ajustado de propósito (imitaria blend
  sRGB × linear). Documento gerado em
  `docs/UNIFIED_CAPTURE_ROBUSTNESS.md`; controle 674 intacto.
- Achado do arnês (evidência D): sob ganho por canal livre,
  `grayscale_luma` × `red_mask_tinted` são exatamente degenerados
  (ambos posto 1), além da família direto×tint já conhecida — canal
  ambíguo só dentro da família, transformação e alfa resolvidos.
  Arnês 7 casos × 6 cenários: robusto resolve transformação/alfa/
  canal-ou-família em 7/7 em todos (RMSE máx. 4,08); o escalar cai
  para alfa 5/7 sob balanço comum e 0/7 sob balanço forte. Hipóteses
  seguem E.
- 51 testes novos aprovados; ruff limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 18/12/2026 — gamma conjunto + envelope de degradação (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (22 commits à frente antes deste ciclo). Fonte primária:
  HEADs externos idênticos aos registrados (ShadowMountPlus `9655b9d`,
  1.7beta12; kraken-mount `b24681e`, v0.5.1); issue #239 relida na
  página, mesma análise NSFS/fakelib já registrada, sem correção para
  PPSA38500 01.002.002 FW 13.60. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`. GitHub CLI
  sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): medido o envelope de degradação da foto do
  marcador unificado — tamanho até 56 px, blur ≤3, JPEG ≥8 e ruído
  σ≤30 isolados não quebram o classificador robusto, mas gamma sim
  e do pior jeito: gamma 0,5 lê `alpha_blend_srgb` como
  `alpha_blend_linear` com alfa resolvido (errado) e gamma 1,8 lê
  canal direto como `red_mask_tinted`. Implementado
  `backend/unified_gamma.py`: ajuste conjunto gamma (grade
  logarítmica 0,50–1,65 + refinamento, penalidade por |ln gamma|) ×
  560 combinações — o gamma atua nos 22 patches e o afim por canal
  não o absorve, então o mínimo global recupera gamma e hipóteses
  (blend sRGB sob gamma 0,65: RMSE ≈9 como linear sem correção,
  ≈0 como sRGB corrigido). Documento gerado em
  `docs/UNIFIED_GAMMA.md`; controle 674 intacto.
- Resultado (evidência D): envelope 10 cenários × 7 casos (limpa,
  96/64 px, blur3, JPEG15, ruído σ20, gamma 0,65/0,5/1,4, combinada
  96 px) com transformação e alfa `ok` 7/7 em todos, canal `ok` ou
  família, zero `WRONG`, zero não-resolvido e gamma estimado a
  ±0,02 do verdadeiro. Tone mapping local não é gamma puro: captura
  de tela/foto sem HDR segue preferível. Hipóteses seguem E.
- 6 testes novos aprovados (subconjunto deliberado: classificação
  conjunta leva segundos; arnês completo no documento), ruff limpo
  nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 19/12/2026 — sombreamento espacial do marcador unificado (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (23 commits à frente antes deste ciclo). Fonte primária:
  HEADs externos idênticos aos registrados (ShadowMountPlus `9655b9d`,
  1.7beta12; kraken-mount `b24681e`, v0.5.1); nenhuma correção nova
  documentada de ShadowMountPlus #239/#237/#245 ou kraken-mount #130
  para PPSA38500 01.002.002 FW 13.60. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2 conectar o
  GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): os classificadores pressupunham captura
  fotometricamente uniforme, mas sobre um torso curvo o fator de luz
  varia ao longo da estampa. Medido: gradiente moderado (gx=0,4,
  gy=0,2) já deixa o alfa sem resolução em 3 de 7 casos no
  classificador global e gx=0,8/gy=0,4 recusa 6 de 7. Implementado
  `backend/unified_spatial_shading.py`: gradiente espacial
  compartilhado (gx, gy) entre canais ajustado por alternância de
  mínimos quadrados nas 560 combinações (blend linear incluído),
  penalidade por gradiente assumido e portões de plausibilidade.
  Gradiente por canal livre foi medido e rejeitado (7
  parâmetros/canal imitam hipóteses de canal: grayscale × direto
  empatam em RMSE 0 em captura limpa). Documento gerado em
  `docs/UNIFIED_SPATIAL_SHADING.md`; controle 674 intacto.
- Achado/limite (evidência D): gradiente forte satura patches
  claros (recorte em 255) e a gx=1,2 o alfa premultiplicado era
  lido como blend sRGB resolvido-errado; mascarar saturados piora
  (remove patches discriminantes). Portão implementado: saturação
  >10% dos valores amostrados rebaixa para `ambiguous` sem dimensão
  resolvida. Arnês 5 cenários × 7 casos: espacial resolve
  transformação/alfa 7/7 até gradiente 0,8 (global: alfa 0/7),
  parcialmente com balanço de branco + ruído somados, e zero
  `WRONG` em todos os cenários. Hipóteses seguem E.
- 7 testes novos aprovados; ruff limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 19/12/2026 — captura conjunta gamma + gradiente (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (24 commits à frente antes deste ciclo). Fonte primária:
  HEADs externos idênticos aos registrados (ShadowMountPlus `9655b9d`,
  1.7beta12; kraken-mount `b24681e`, v0.5.1); issue #239 relida na
  página, mesma análise NSFS/fakelib já registrada, sem correção para
  PPSA38500 01.002.002 FW 13.60. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`. GitHub CLI
  sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): gamma e gradiente espacial eram ajustados em
  módulos separados, mas uma foto real tem os dois juntos. Medido:
  gamma 0,5 + gradiente 0,4 faz o classificador espacial resolver o
  alfa errado em 3 de 7 casos (e o de gamma em 2 de 7); gamma 0,65 +
  gradiente 0,8 + balanço + ruído, alfa errado em 1 de 7 no de gamma.
  Implementado `backend/unified_joint_capture.py`: grade de gamma com
  penalidade × classificador espacial completo (560 combinações,
  gradiente compartilhado, ganho/offset por canal), margem de gamma
  para o alfa, portão de saturação medido na observação original
  (a correção inversa rebaixaria valores recortados) e sessão de uma
  foto com proveniência. Documento gerado em
  `docs/UNIFIED_JOINT_CAPTURE.md`; controle 674 intacto.
- Resultado (evidência D): arnês 3 cenários × 7 casos — conjunto sem
  nenhum `WRONG`; cenários moderados (gamma 0,5/1,4 + gradiente 0,4)
  resolvem transformação e alfa em 7/7 com erro de gamma ≤0,016; no
  cenário forte o recorte por saturação enviesa gamma (erro até
  0,091) e o alfa resolve só 2/7, sem errado — exposição sem recorte
  segue requisito. Custo ~25 s/foto em Python puro. Hipóteses seguem E.
- 6 testes novos aprovados; ruff limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 19/12/2026 — sombreamento radial do marcador unificado (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (25 commits à frente antes deste ciclo). Fonte primária:
  HEADs externos idênticos aos registrados (ShadowMountPlus `9655b9d`,
  kraken-mount `b24681e`, v0.5.1); nenhuma correção nova documentada
  de ShadowMountPlus #239/#237/#245 ou kraken-mount #130 para
  PPSA38500 01.002.002 FW 13.60. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`. GitHub CLI
  sem login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): o gradiente espacial era só linear, mas vinheta
  da lente e curvatura do torso escurecem as bordas em todas as
  direções. Medido: queda radial k=0,8 (fator 0,6 nos cantos) deixa o
  alfa sem resolução em 3 de 7 casos no modelo linear e k=1,2 em 4 de
  7, sem WRONG. Implementado o termo compartilhado `−k·(x²+y²)` no
  ajuste espacial (`radial=True`, penalidade por k², mesmos portões;
  centro deslocado já é coberto por radial+gradiente+ganho) em
  `backend/unified_radial_shading.py`, integrado também ao conjunto
  gamma (`classify_by_transform_joint(..., radial=True)`). Documento
  gerado em `docs/UNIFIED_RADIAL_SHADING.md`; controle 674 intacto.
- Resultado (evidência D): arnês 5 cenários × 7 casos — com radial,
  transformação e alfa `ok` 7/7 em todos (k até 1,2 e k=0,8 +
  gradiente + balanço + ruído), k estimado a ±0,03, cenário limpo sem
  vinheta inventada (k=0) e zero `WRONG`. Hipóteses seguem E.
- 6 testes novos aprovados; regressão espacial (7) e conjunta (6)
  aprovada; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 19/12/2026 — luz local do marcador unificado (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (26 commits à frente antes deste ciclo). Fonte primária:
  HEADs externos idênticos aos registrados (ShadowMountPlus
  `9655b9d`, 1.7beta12; kraken-mount `b24681e`, v0.5.1); nenhuma
  correção nova documentada de ShadowMountPlus #239/#237/#245 ou
  kraken-mount #130 para PPSA38500 01.002.002 FW 13.60. Nenhuma
  evidência capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): gradiente+radial modelam luz suave, mas a foto
  tem luz localizada — ponto quente do flash e sombra de dobra/mão.
  Medido: brilho gaussiano de amplitude 40 deixa o alfa sem
  resolução em 2 de 7 casos no radial, amplitude 80 fora do centro
  em 5 de 7, sombra local de 70% fora do centro em 5 de 7 (e
  transformação em 2 de 7). Mascarar os patches de maior resíduo
  foi medido e rejeitado (alfa WRONG em até 2 de 7; remove os
  discriminantes). Implementado `backend/unified_local_light.py` +
  termo gaussiano compartilhado no ajuste espacial
  (`local_center`/`local_sigma` em `unified_spatial_shading.py`:
  sombra multiplicativa `−s·w` + brilho aditivo `A·w`, penalidade
  por `s² + (A/60)²`, mesmos portões; `exclude` de regiões também
  entrou, validado, mas não é usado pelo resgate). Centro procurado
  em grade grosseira 3×3 com refino (centroide de resíduos medido e
  rejeitado: falha quando a 1ª passagem escolhe a combinação
  errada); resgate só com RMSE inicial > 5 e aceito só se cair a
  ≤60% com termo local significativo. Documento gerado em
  `docs/UNIFIED_LOCAL_LIGHT.md`; controle 674 intacto.
- Resultado (evidência D): brilho 40 e brilho 60 + ruído recuperam
  transformação/alfa em 7 de 7 (radial: alfa 5/7 e 4/7); brilho 80
  fora do centro, alfa 6/7 (radial: 2/7); sombra 0,7 fora do
  centro, transformação 7/7 e alfa 4/7 (radial: 5/7 e 2/7); limpo
  sem resgate tentado e zero `WRONG` em todos os cenários. Custo do
  resgate ~20 classificações (dezenas de segundos) só quando a
  foto está ilegível. Hipóteses seguem E.
- 5 testes novos; subconjunto luz local/espacial/radial com 18
  aprovados, ruff limpo nos arquivos novos/alterados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 19/12/2026 — gamma + luz local do marcador unificado (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (27 commits à frente antes deste ciclo). Fonte
  primária: ShadowMountPlus segue em `9655b9d` (1.7beta12) e
  #239/#237/#245 abertos sem correção para PPSA38500 01.002.002
  FW 13.60; kraken-mount ganhou commit novo hoje (`5aa0126`,
  sandbox mounts para títulos com fakelib vazio + aviso de update
  retail), ainda sem release (segue v0.5.1) e sem relação com
  redirecionamento de textura do alvo — matriz pontuada inalterada;
  #130 segue fechada sem prova para o alvo. Nenhuma evidência capaz
  de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): gamma e luz local eram ajustados em módulos
  separados, mas a foto real tem os dois. Medido: gamma 0,65 +
  brilho 80 fora do centro deixa o alfa sem resolução em 4 de 7
  casos no conjunto radial (alfa `ok` 3/7, sem WRONG).
  Implementado `backend/unified_joint_local.py` por alternância:
  conjunto radial estima gamma, o resgate local procura o centro
  do blob na observação corrigida por esse gamma e gamma é
  reestimado na grade com o termo local fixo (produto gamma ×
  centros custaria centenas de classificações). Mesmos portões:
  resgate só com RMSE inicial > 5, aceito só com RMSE final ≤60%
  e termo local significativo, saturação na observação original.
  Documento gerado em `docs/UNIFIED_JOINT_LOCAL.md`; controle 674
  intacto.
- Resultado (evidência D): arnês 2 cenários × 3 casos (subconjunto
  deliberado; ~146 s/foto resgatada) — gamma 0,65 + brilho 80:
  resgates 3/3, transformação/alfa `ok` 3/3 (conjunto radial:
  alfa 1/3), canal `ok` 2 + família 1, erro de gamma máx. 0,073;
  gamma 0,5 + sombra local 0,7: nenhum resgate aceito (o centro
  não é encontrado no gamma inicial enviesado) e o veredito fica
  igual ao do conjunto radial, sem WRONG — sombra forte com gamma
  forte segue fora do alcance e pede foto sem sombra ou ordem de
  alternância inversa. Hipóteses seguem E.
- 3 testes novos; ruff limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, alternância inversa
  (local → gamma) para o caso sombra+gamma ou reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 19/12/2026 — candidato retido + refino centro/σ no gamma+local (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (28 commits à frente antes deste ciclo). Fonte
  primária: ShadowMountPlus segue em `9655b9d` (1.7beta12) e
  #239/#237/#245 abertos sem correção para PPSA38500 01.002.002
  FW 13.60; kraken-mount ganhou hoje o commit `19ec2d5`
  "Release v0.6.0" (08:55 America/Sao_Paulo; release ainda não
  publicada no GitHub, última segue v0.5.1) — arquivos em rede,
  NTFS e limpeza de sandbox, sem relação com redirecionamento de
  textura do alvo; #130 segue fechada sem prova para o alvo.
  Matriz pontuada inalterada. Nenhuma evidência capaz de resolver
  a integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2 conectar
  o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): o caso gamma 0,5 + sombra local 0,7 do ciclo
  anterior. Medido: a ordem da alternância não era o problema — o
  centro do blob já é encontrado no gamma enviesado do estágio 1
  (0,654; estimado (-0,3, 0,15) × verdadeiro (-0,25, 0,2)), mas o
  portão intermediário do resgate local (RMSE ≤60% antes de
  reestimar gamma) descartava o candidato (7,46/11,10 = 67%) e o
  estágio 3 nunca rodava. Retendo o candidato significativo que
  já melhora o RMSE (≤85%), a grade de gamma recupera 0,484 e o
  RMSE cai a 6,69 — 60,3% do inicial, ainda acima do portão
  final, porque centro/σ da grade grosseira não casam com o
  blob. Implementado em `backend/unified_joint_local.py`: retenção
  do candidato + refino de centro/σ por descida de coordenadas
  (±0,05; σ ±0,025/±0,05) só quando a aceitação final falha, com
  gamma reestimado uma vez. Portões finais inalterados. Documento
  regenerado em `docs/UNIFIED_JOINT_LOCAL.md`; controle 674
  intacto.
- Resultado (evidência D): arnês 2 cenários × 3 casos — sombra:
  resgates 0→3, erro de gamma máx. 0,5→0,0769, transformação
  `ok` 3/3; alfa `ok` 1 + sem resolução 2 (antes `ok` 2 + 1 sem
  resgate: um caso que resolvia sob gamma enviesado agora recusa
  com gamma correto — margem abaixo do portão), zero `WRONG`.
  Caso de regressão medido em detalhe: centro refinado
  (-0,25, 0,2), σ 0,175, gamma 0,509, RMSE 3,66 (33% do inicial),
  alfa no valor correto com margem 2,41. Brilho inalterado
  (resgates 3/3, alfa `ok` 3/3). Hipóteses seguem E.
- 1 teste novo (4 no módulo, aprovados em 406 s); consistência de
  docs 6 aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, margem do alfa sob
  sombra forte (o resgate já aceita, a margem não) ou reavaliação
  de provedores a cada mudança documentada das issues monitoradas.

## 19/12/2026 — convergência do ajuste local + kraken v0.6.0 (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (29 commits à frente antes deste ciclo). Fonte
  primária: ShadowMountPlus segue em `9655b9d` (1.7beta12) e
  #239/#237/#245 sem correção para PPSA38500 01.002.002 FW 13.60;
  kraken-mount publicou a release v0.6.0 (`19ec2d5`: armazenamento
  em rede SMB/FTP/NFS, NTFS em USB, limpeza de sandbox), sem
  relação com redirecionamento de textura do alvo — referências de
  versão atualizadas na matriz de compatibilidade e na pontuada,
  notas e portão inalterados; #130 segue fechada sem prova para o
  alvo. Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e selecionar
  o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): a margem do alfa sob sombra forte era limitada
  pelo ajuste, não pelo sinal. Medido: no caso gamma 0,5 + sombra
  local 0,7, o modelo exato tem RMSE ~0, mas a alternância simples
  (s e A resolvidos em separado, blocos bilineares) parava em RMSE
  bruto 3,86 após 10 rodadas — margem de alfa 2,41. Implementado em
  `backend/unified_spatial_shading.py`: s e A resolvidos juntos na
  regressão agrupada e sobre-relaxação ω=1,5 do passo espacial
  (só com termo local), com salvaguarda de melhor retrato se uma
  rodada piorar; aplicado aos ajustes afim e blend-linear para não
  inflar margem contra o rival. Controle 674 intacto.
- Resultado (evidência D): mesmo caso, RMSE bruto 3,86→0,65 e
  margem de alfa 2,41→4,62 nas mesmas 10 rodadas; rival
  premultiplicado 8,60 (convergido 8,55), sem inflação. A margem
  segue abaixo do portão 6 — sob sombra 0,7 + gamma 0,5 o alfa
  continua recusa honesta, sem WRONG e sem afrouxar portões.
  Hipóteses seguem E.
- 1 teste novo; subconjunto espacial/radial/local/joint-local com
  23 aprovados (911 s), matriz/consistência 20 aprovados, ruff
  limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, desenho do marcador
  com discriminantes de alfa mais fortes sob sombra ou reavaliação
  de provedores a cada mudança documentada das issues monitoradas.

## 19/12/2026 — linha azure invertida: margem do alfa acima do portão (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec`; branch local sem
  sobrescrita (30 commits à frente antes deste ciclo). Fonte
  primária: ShadowMountPlus segue em 1.7beta12 e #239/#245 sem
  correção para PPSA38500 01.002.002 FW 13.60; kraken-mount segue
  na release v0.6.0 (rede/NTFS/sandbox), #130 fechada sem prova
  para o alvo. Matriz pontuada inalterada. Nenhuma evidência capaz
  de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): a margem do alfa sob sombra forte era limitada
  pelo desenho do marcador, não só pelo ajuste. As duas linhas de
  alfa cresciam em u, correlacionando nível de alfa com posição —
  o ajuste espacial/local absorvia parte do sinal. Invertida a
  linha azure (alfa decrescente em u, `backend/unified_marker.py`),
  sem mudar patches, cores, níveis ou portões. Controle 674 intacto.
- Resultado (evidência D): caso gamma 0,5 + sombra local 0,7
  (gamma corrigido, centro/σ conhecidos): margem do alfa
  4,62→7,94, acima do portão 6 — alfa resolvido; blend_linear no
  mesmo cenário 0,18→9,15. Arnês de 10 casos (limpo, sombra+gamma
  ×4 verdades de alfa, brilho+gamma, gradiente, cinza, rot90,
  flip): margem do alfa sobe em todos, zero WRONG; custo único:
  canal unresolved (nunca errado) sob alfa invertido + sombra +
  gamma. Documento espacial regenerado: gradiente_0.8 alfa ok
  4→7/7, gradiente+balanço+ruído alfa ok 2→6/7. Hipóteses seguem E.
- 2 testes novos (layout + margem sob sombra/gamma); marcador 40
  aprovados, consistência de docs 6, ruff limpo; suíte
  espacial/radial/local: 18 aprovados e 1 expectativa atualizada
  (gx=1,2 já não satura acima do portão com o novo layout —
  fração 0,076 e classificação correta; cenário do portão de
  saturação passa a gx=1,6, recusando sem WRONG).
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, regenerar os
  relatórios dos demais arneses do marcador com o novo layout ou
  reavaliação de provedores a cada mudança documentada das issues
  monitoradas.

## 19/12/2026 — sessão em cascata do marcador unificado (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (PRs #1/#2
  fechados, sem issues novas); branch local sem sobrescrita (31
  commits à frente antes deste ciclo). Fonte primária (API do
  GitHub): ShadowMountPlus segue em `9655b9d` (1.7beta12) e
  #239/#237/#245 abertos sem correção para PPSA38500 01.002.002
  FW 13.60; kraken-mount segue na release v0.6.0 (`19ec2d5`,
  rede/NTFS/sandbox), #130 fechada sem prova para o alvo. Matriz
  pontuada inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2 conectar
  o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): a pilha de classificadores não tinha ponto de
  entrada que decidisse qual estágio vale para uma foto. Medido o
  risco de aceitar o estágio barato só pela margem: gamma 0,5 +
  gradiente 0,4 deixa plain e radial prontos para revisão com o
  alfa errado (RMSE 14,1/10,7, margem acima do portão). Na
  varredura gamma {0,65; 0,75; 0,85; 1,2; 1,4} × gradiente
  {0; 0,4} × 7 casos, nenhum pronto com RMSE ≤5 estava errado
  (máximo aceito 4,69). Implementado `backend/unified_session.py`:
  cascata plain (~0,2 s) → radial (~2 s) → joint_local (minutos),
  estágio barato só aceito pronto + RMSE ≤5 + saturação da
  observação original ≤10%; orçamento `max_stage` sem aceitação
  devolve `escalation_pending`; divergência entre estágio
  pronto-não-aceito e veredito final registrada. Correção de bug
  latente achado no caminho: `uss._judge` quebrava com veredito
  escalar (sem `channel_family`). Documento gerado em
  `docs/UNIFIED_SESSION.md`; controle 674 intacto.
- Resultado (evidência D): arnês limpo plain×3, balanço de branco
  radial×3, gamma+gradiente joint_local×3 (1 divergência de
  estágio registrada — o pronto-errado barrado), gamma+brilho
  joint_local×1; transformação/alfa `ok` em todos, zero `WRONG`.
  Foto ruidosa legível (RMSE 5,6–7,2 no radial) escala para o
  estágio caro por desenho: segurança acima de custo numa sessão
  única. Hipóteses seguem E.
- 6 testes novos; sessão + consistência de docs com 12 aprovados,
  ruff limpo nos arquivos novos/alterados.
- Próxima implementação: correlação real das 11.171 peças quando a
  exportação local estiver acessível; sem ela, regenerar os
  relatórios dos demais arneses do marcador com o novo layout ou
  reavaliação de provedores a cada mudança documentada das issues
  monitoradas.

## 19/12/2026 — relatórios dos arneses regenerados no layout azure invertido (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec` (PRs #1/#2
  fechados, sem issues); branch local sem sobrescrita (32 commits
  à frente antes deste ciclo). Fonte primária (API do GitHub):
  ShadowMountPlus segue em `9655b9d` (1.7beta12) e #239/#237/#245
  abertos sem correção para PPSA38500 01.002.002 FW 13.60;
  kraken-mount segue na release v0.6.0 (`19ec2d5`,
  rede/NTFS/sandbox), #130 fechada sem prova para o alvo. Matriz
  pontuada inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2 conectar
  o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): os seis relatórios de arnês anteriores à
  inversão da linha azure (capture, gamma, radial, joint, local,
  joint-local) ainda publicavam números do layout antigo.
  Regenerados todos com o layout atual e prose dos templates
  corrigida onde citava os números velhos; controle 674 intacto.
- Resultado (evidência D): zero `WRONG` nos classificadores
  completos em todos os cenários. Capture idêntico; gamma mesmos
  vereditos (estimativas levemente melhores); radial mesmos
  vereditos com erro de k menor (só-linear perde alfa ok 4→3 em
  dois cenários); joint forte (gamma 0,65 + gradiente 0,8 +
  balanço + ruído) melhora transformação 5→7 e alfa 2→5 de 7,
  mas o erro de gamma a gamma 1,4 sobe 0,016→0,116 com veredito
  certo; luz local resolve brilho 80 em 7/7/7 (antes T/A 6/7) e
  perde transformação sob sombra 0,7 (7→6, alfa igual 4/7).
  Regressão honesta no caso mais duro: joint-local gamma 0,5 +
  sombra 0,7 piora (transformação 3→2 de 3, resgates 3→2, erro
  de gamma 0,077→0,340; alfa igual 1/3, sem WRONG) — o layout
  que decorrelaciona alfa de posição cobra preço quando a sombra
  localizada domina a linha azure. Hipóteses seguem E.
- Verificação: os próprios arneses regenerados são a evidência
  (capture 25 s, gamma 388 s, radial 117 s, joint 676 s, local
  1.143 s, joint-local 840 s); consistência de docs 6 aprovados,
  ruff limpo nos módulos alterados. Uma queda da VM no meio da
  geração do gamma/radial não perdeu trabalho do repo (só
  saídas temporárias, regeneradas).
- Próxima implementação: correlação real das 11.171 peças quando
  a exportação local estiver acessível; sem ela, investigar a
  regressão gamma 0,5 + sombra 0,7 no joint-local (resgate não
  aceito em 1 de 3) ou reavaliação de provedores a cada mudança
  documentada das issues monitoradas.

## 20/12/2026 — refino centro/σ em toda passagem no joint-local (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (33 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (API do GitHub): ShadowMountPlus segue em
  `9655b9d` (1.7beta12) e #239/#237/#245 abertos sem correção
  para PPSA38500 01.002.002 FW 13.60; kraken-mount segue na
  release v0.6.0 (`19ec2d5`, rede/NTFS/sandbox), #130 fechada
  sem prova para o alvo. Matriz pontuada inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Regressão investigada (gamma 0,5 + sombra 0,7 no joint-local,
  layout azure invertido): a causa não era o layout, era a ordem
  dos portões. O centro da grade grosseira (-0,3, 0,3) já passava
  no portão final (RMSE 9,73 = 56,6% do inicial) com gamma 0,84,
  e o refino centro/σ só rodava quando a aceitação falhava —
  resgate aceito com gamma errado, alfa sem resolução. Oráculo
  no centro verdadeiro: RMSE 1,36, alfa resolvido. Correção em
  `backend/unified_joint_local.py`: refino por descida de
  coordenadas em toda passagem (até 3, para com centro estável),
  sempre seguido de nova grade de gamma; monótono no score,
  portões finais inalterados, controle 674 intacto. Custo extra
  ~37 classificações por passagem de refino.
- Resultado (evidência D, arnês regenerado em
  `docs/UNIFIED_JOINT_LOCAL.md`): sombra 0,7 — alfa ok 1→2/3,
  canal ok 1→2/3 (1 family-ok), transformação igual (2 ok,
  1 unresolved), zero WRONG; caso principal gamma 0,84→0,509,
  RMSE 9,73→1,41, alfa ok. O caso rot90 segue sem resgate
  (centro estimado no quadrante errado a partir do gamma
  enviesado do estágio 1; recusa honesta, gamma do estágio 1
  retido — é ele que mantém o erro gamma máx. em 0,2985).
  Brilho 80: vereditos iguais (T ok 3, C ok 2 + family-ok 1,
  A ok 3, zero WRONG), mas o erro gamma máx. sobe 0,073→0,115
  (caso alpha_ignored, RMSE 1,45 — gamma e centro trocam entre
  si sem mudar o veredito). Hipóteses seguem E.
- Testes: o teste de regressão existente do caso sombra
  (centro fino [-0,25, 0,2], gamma 0,5±0,05) voltou a passar;
  suíte joint-local + consistência de docs e ruff no commit.
  Uma queda da VM no meio da primeira regeneração do arnês não
  perdeu trabalho do repo (só a saída temporária; rerodado com
  salvamento incremental por caso).
- Próxima implementação: correlação real das 11.171 peças quando
  a exportação local estiver acessível; sem ela, multi-start de
  centros no joint-local para o caso rot90 (centro no quadrante
  errado) ou reavaliação de provedores a cada mudança
  documentada das issues monitoradas.

## 20/12/2026 — multi-start de quadrantes no joint-local (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec` (34 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  PRs #1/#2 fechados, sem issues novas). Fonte primária (API do
  GitHub): ShadowMountPlus segue em `9655b9d` (1.7beta12) e
  #239/#237/#245 abertos sem correção para PPSA38500 01.002.002
  FW 13.60; kraken-mount segue na release v0.6.0 (`19ec2d5`,
  rede/NTFS/sandbox), #130 fechada sem prova para o alvo. Matriz
  pontuada inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2 conectar
  o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone): o caso rot90 com gamma 0,5 + sombra 0,7
  seguia sem resgate. Medido: estágio 1 estima gamma 0,80
  (RMSE 20,14) e o estágio 2, nessa observação corrigida, escolhe
  centro (0, -0,3) — mínimo local do polimento (score final
  15,42), embora o centro verdadeiro (-0,25, 0,2) dê RMSE 0,93
  no gamma verdadeiro. Implementado em
  `backend/unified_joint_local.py`: polimento extraído para
  `_polish_seed` e, só se o caminho normal falha no portão
  final, os quatro centros de quadrante (±0,3, ±0,3; σ 0,2) são
  triados na grade de gamma e o melhor é polido (multi-start,
  registrado em `joint_local.multi_start`). Portões finais
  inalterados; foto resgatada no caminho normal não paga a
  triagem. Controle 674 intacto.
- Resultado (evidência D, arnês regenerado em
  `docs/UNIFIED_JOINT_LOCAL.md`): triagem escolhe (-0,3, 0,3)
  (score 14,42 × 18,81/20,62/21,25 dos demais quadrantes) e o
  polimento chega ao centro exato (-0,25, 0,2), gamma 0,497,
  score 2,42 — resgate aceito, T/C/A `ok`. Cenário sombra:
  T ok 2→3, C ok 1→2 (+1 family-ok), A ok 2→3, resgates 2→3/3,
  erro gamma máx. 0,2985→0,022, zero WRONG. Cenário brilho
  inalterado (3/3 resgates, erro gamma máx. 0,1147). Hipóteses
  seguem E.
- Testes: 1 teste novo de regressão rot90 aprovado (426 s);
  consistência de docs + validações 8 aprovados, ruff limpo nos
  arquivos alterados. Uma queda da VM no meio da regeneração do
  arnês não perdeu trabalho (salvamento incremental por caso;
  retomado dos casos restantes).
- Próxima implementação: correlação real das 11.171 peças quando
  a exportação local estiver acessível; sem ela, multi-start
  também quando o candidato do estágio 2 nem é retido, ou
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 20/12/2026 — multi-start sem candidato retido + sementes de canto (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (35 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária: ShadowMountPlus segue em `9655b9d`
  (1.7beta12), #239/#237/#245 sem correção documentada para
  PPSA38500 01.002.002 FW 13.60; kraken-mount segue na release
  v0.6.0 (rede/NTFS/sandbox), #130 fechada sem prova para o
  alvo. Matriz pontuada inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado no ciclo
  anterior): quando o candidato do estágio 2 nem era retido, o
  veredito do estágio 1 era devolvido sem triagem alguma —
  mas centro/termo são estimados no gamma enviesado do
  estágio 1, então a recusa pode ser do gamma, não da
  ausência de blob. Caso medido: sombra estreita no canto
  (centro (0,45, 0,45), σ 0,15, sombra 0,7) com gamma 0,5 —
  estágio 1 estima gamma 0,905 (RMSE 14,32), estágio 2 estima
  centro (0, -0,3) e o candidato não é retido. Só com as
  sementes de quadrante o multi-start também não resgata
  (scores 14,2–14,6 indistinguíveis; polimento da melhor cai
  a RMSE 10,55, acima do portão, recusa honesta sem WRONG):
  a grade de gamma só enxerga blob estreito com centro **e**
  σ próximos dos verdadeiros (oráculo: score 2,31).
  Implementado em `backend/unified_joint_local.py`:
  multi-start extraído para `_multi_start` com gatilho
  registrado (`candidate_not_retained` × `final_gate_failed`)
  e, no gatilho sem candidato, quatro sementes de canto
  (±0,45, ±0,45) com σ 0,15 somadas à triagem. Portões
  finais inalterados; controle 674 intacto.
- Resultado (evidência D): a semente de canto (0,45, 0,45)
  pontua 2,31 contra ≥13,4 das demais; resgate aceito com
  gamma 0,4966, RMSE 0,91, transformação e alfa `ok`, canal
  `family-ok`, zero WRONG. Hipóteses seguem E.
- Testes: 1 teste novo de regressão do caso de canto;
  consistência de docs e ruff nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  sementes de borda/σ na triagem do caminho normal ou
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 20/12/2026 — sementes de borda/canto nos dois gatilhos (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (36 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  PRs #1/#2 fechados, sem issues novas). Fonte primária (API do
  GitHub): ShadowMountPlus segue em `9655b9d` (1.7beta12) e
  #239/#237/#245 abertos sem correção para PPSA38500 01.002.002
  FW 13.60; kraken-mount segue na release v0.6.0 (`19ec2d5`,
  rede/NTFS/sandbox), #130 fechada sem prova para o alvo. Matriz
  pontuada inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2 conectar
  o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone; próximo passo registrado no ciclo anterior):
  blob estreito no meio da borda (centro (0,45, 0), σ 0,15,
  sombra 0,7, gamma 0,5) é resgatado pelo caminho normal
  (estágio 2 acerta o centro; gamma 0,497, T ok, C family-ok,
  A ok), mas a triagem do multi-start não tinha semente capaz de
  enxergá-lo se o caminho normal falhasse: na grade de gamma,
  quadrante (0,3, 0,3) pontua 12,32, canto (0,45, 0,45) 13,46 e
  a borda verdadeira 2,31. Variantes probadas no estágio 2
  (rot90 na borda, σ 0,10 na borda, rot90 no topo) também são
  aceitas pelo caminho normal; canto σ 0,10 pontua 8,63 na
  semente de canto σ 0,15, abaixo do portão final (8,97).
  Implementado em `backend/unified_joint_local.py`: sementes de
  borda (±0,45, 0)/(0, ±0,45) com σ 0,15 e as de canto passam a
  entrar na triagem nos dois gatilhos (`final_gate_failed` e
  `candidate_not_retained`) — 12 sementes, custo só na falha.
  Portões finais inalterados; controle 674 intacto.
- Resultado (evidência D): triagem escolhe a semente de borda
  (0,45, 0), resgate aceito, gamma ≈0,5, T ok, alfa ok/sem
  WRONG. Hipóteses seguem E.
- Testes: 1 teste novo de regressão da triagem de borda +
  validações (3 aprovados, 347 s); consistência de docs 6
  aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas ou envelope de σ largo (0,28) nas sementes
  de periferia para blob difuso de canto/borda.

## 20/12/2026 — sementes largas de periferia no multi-start (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (37 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária: ShadowMountPlus segue em `9655b9d`
  (1.7beta12), #239/#237/#245 sem correção documentada para
  PPSA38500 01.002.002 FW 13.60; kraken-mount segue na release
  v0.6.0 (rede/NTFS/sandbox), #130 sem prova para o alvo.
  Matriz pontuada inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado no ciclo
  anterior): envelope de σ largo. Blob difuso de canto
  (centro (0,45, 0,45), σ 0,28, sombra 0,7, gamma 0,5) era
  resgatado pela semente do canto **errado** (0,45, -0,45;
  score 8,22) e aceito com canal/alfa sem resolução — a
  semente estreita do canto verdadeiro pontua 11,63, pior que
  os quadrantes, porque a grade de gamma só enxerga o blob
  com σ próximo do verdadeiro (semente larga σ 0,28 no canto
  verdadeiro: score 2,36, gamma 0,497, RMSE 0,96). Blob
  difuso de borda (0,45, 0), σ 0,28 já era resgatado pelo
  caminho normal (T ok, canal family-ok, alfa ok, gamma
  0,497). Implementado em `backend/unified_joint_local.py`:
  cantos e bordas com σ largo (0,28) somados à triagem nos
  dois gatilhos (20 sementes, custo só na falha) e
  `chosen_sigma` registrado. Portões finais inalterados;
  controle 674 intacto.
- Resultado (evidência D): triagem escolhe a semente larga do
  canto verdadeiro (0,45, 0,45), σ 0,28, resgate aceito,
  gamma ≈0,5, transformação ok, sem WRONG. Hipóteses seguem E.
- Testes: 1 teste novo de regressão da triagem larga +
  consistência de docs (7 aprovados, 582 s); ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas ou sementes largas de quadrante para
  blob difuso fora da periferia.

## 20/12/2026 — sementes centrais no multi-start (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (38 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (API do GitHub): ShadowMountPlus HEAD novo
  `40fea1c` é só merge de tradução pl_PL, release segue 1.7beta12;
  #239/#237 abertos sem correção para PPSA38500 01.002.002
  FW 13.60; **#245 fechada hoje pelo mantenedor** sugerindo outro
  pacote ou alterar o atributo pub no param.json — sem mudança de
  código, em FW 10.60/01.002.001, não é correção para o alvo
  (matriz de compatibilidade atualizada; matriz pontuada
  inalterada). kraken-mount segue v0.6.0 (`19ec2d5`), #130 fechada
  sem prova para o alvo. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2 conectar
  o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças segue
  fora deste clone; próximo passo registrado era sementes largas
  de quadrante): medido que quadrante difuso (0,3, 0,3), σ 0,28,
  já é enxergado pela semente de quadrante σ 0,2 (score 6,05
  contra 7,14 da larga σ 0,28) — semente larga de quadrante não
  adicionada. O buraco real era o centro: a triagem não tinha
  semente central e blob difuso central (centro (0, 0), σ 0,28,
  sombra 0,7, gamma 0,5; estágio 1 estima gamma 1,0, RMSE 13,04)
  pontuava ~13,1–13,4 em todas as 20 sementes existentes,
  indistinguível do estágio 1, contra 6,31 da semente central
  σ 0,2 (gamma 0,522) e 8,22 da σ 0,28. Implementado em
  `backend/unified_joint_local.py`: centro (0, 0) com
  σ 0,15/0,2/0,28 na triagem dos dois gatilhos (23 sementes,
  custo só na falha). Portões finais inalterados; controle 674
  intacto.
- Resultado (evidência D): triagem escolhe a semente central,
  resgate aceito, gamma ≈0,5, transformação ok, sem WRONG.
  Hipóteses seguem E.
- Testes: 1 teste novo de regressão da triagem central +
  consistência de docs (7 aprovados, 755 s); ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças quando
  a exportação local estiver acessível; sem ela, reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 20/12/2026 — triagem do multi-start em duas fases (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec` (39 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  sem PRs/issues abertos no upstream). Fonte primária (API do
  GitHub): ShadowMountPlus segue em `40fea1c` (merge de tradução
  pl_PL, release 1.7beta12), #239/#237 abertos sem correção para
  PPSA38500 01.002.002 FW 13.60, #245 fechada sem correção para o
  alvo; kraken-mount segue v0.6.0 (`19ec2d5`), #130 sem prova
  para o alvo (API com rate limit neste ciclo). Matriz pontuada
  inalterada. Nenhuma evidência capaz de resolver a integração
  nativa; A–F inalterados, `native_ready=false`. GitHub CLI sem
  login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone): com 23 sementes, a triagem do
  multi-start custava ~391 classificações (~10 min) em grade
  completa de gamma para todas. Medido no blob difuso central
  (centro (0, 0), σ 0,28, sombra 0,7, gamma 0,5): na grade
  grosseira de passo 0,3 em ln gamma a semente verdadeira
  pontua 6,38 contra ~13,0 da melhor errada, e deslocar 0,15
  do ótimo infla o score da verdadeira em <1. Implementado em
  `backend/unified_joint_local.py`: fase grosseira (5 pontos,
  subconjunto da grade completa) nas 23 sementes, grade
  completa só nas finalistas (4 melhores + margem 4,0 do
  melhor score grosseiro), fase e contagem de classificações
  registradas em `multi_start.screening`/`seeds_screened`.
  Escolha, polimento e portões finais inalterados, sobre o
  score completo; controle 674 intacto.
- Resultado (evidência D): caso central escolhe a mesma
  semente (0, 0) σ 0,2, resgate aceito, gamma ≈0,5,
  transformação ok, sem WRONG, com triagem abaixo de ~215
  classificações (típico ~183). A margem de finalista cobre a
  inflação medida da grade grosseira, sem ser prova para todo
  blob — as 4 melhores entram sempre. Hipóteses seguem E.
- Testes: 1 teste novo barato (grade grosseira é subconjunto
  com passo 0,3) + asserções de triagem no teste central
  existente (4 aprovados, 436 s); ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 20/12/2026 — fator local multiplicativo com o espacial (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec` (40 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote`): ShadowMountPlus segue em
  `40fea1c` (release 1.7beta12), kraken-mount segue em
  `19ec2d5` (release v0.6.0); API de issues do GitHub com rate
  limit neste ciclo, sem correção documentada nova para
  PPSA38500 01.002.002 FW 13.60 nas HEADs/releases. Matriz
  pontuada inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone): degradação combinada realista —
  gradiente 0,4/−0,3 + radial 0,5 + sombra local 0,7 em
  (−0,25, 0,2) σ 0,2 + balanço de branco (1,1/1,0/0,9) +
  gamma 0,65 + ruído 2 — era resgatada com gamma 0,705 e alfa
  sem resolução (margem 5,19). Causa: o fator local compunha
  aditivamente com o espacial (espacial − s·w), mas a sombra
  escurece a luz que já varia pelo gradiente/radial; oráculo
  no centro/gamma verdadeiros sem ruído tinha RMSE bruto 2,63
  e margem de alfa 5,80, abaixo do portão 6, com parâmetros
  enviesados (radial 0,34 × 0,5, sombra 0,586 × 0,7).
  Implementado em `backend/unified_spatial_shading.py`: fator
  = espacial × (1 − s·w) e regressão agrupada linearizada em
  torno dos parâmetros atuais da alternância (no ponto atual
  reproduz o fator exato; com parâmetros nulos reduz à
  regressão aditiva original). Portões finais inalterados;
  controle 674 intacto. Sondagens sem implementação: blob
  fora do quadro (0,65, 0) já é enxergado pela semente de
  borda (score 2,54), σ largo 0,45 pela central σ 0,28
  (2,51); σ estreito ≤0,12 no canto afeta essencialmente um
  patch e segue recusado sem WRONG; dois blobs simultâneos
  (sombra + brilho em cantos opostos) seguem sem modelo de um
  termo (oráculo ~19–22), candidato a ciclo futuro.
- Resultado (evidência D): oráculo combinado sem ruído com
  RMSE bruto 0,66 e margem de alfa 7,16 (com ruído 2: 6,21);
  classificação completa com ruído resgata com gamma 0,654,
  transformação ok, canal family-ok, alfa ok (margem 6,17),
  zero WRONG. Hipóteses seguem E.
- Testes: 1 teste novo barato (fator multiplicativo +
  consistência da linearização) e 1 de regressão combinada no
  joint-local; espacial/radial/luz local 20 aprovados,
  joint-local direcionado 4 aprovados (689 s), sessão em
  cascata + consistência de docs 12 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas ou segundo termo local para sombra +
  brilho simultâneos.

## 20/12/2026 — segundo termo local: sombra + brilho simultâneos (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (41 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (API do GitHub + `ls-remote`): ShadowMountPlus
  segue em `40fea1c` (release 1.7beta12), #239/#237 abertos sem
  correção para PPSA38500 01.002.002 FW 13.60, #245 fechada sem
  correção para o alvo; kraken-mount segue v0.6.0 (`19ec2d5`),
  #130 fechada sem prova para o alvo. Matriz pontuada inalterada.
  Nenhuma evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era o
  segundo termo local): sombra 0,7 em (−0,3, 0,3) + brilho 80
  em (0,3, −0,3), σ 0,2, gamma 0,65 — oráculo de um termo em
  qualquer centro verdadeiro fica em RMSE 18,5 (sombra) / 16,4
  (brilho), alfa sem resolução. Implementado: ajuste espacial
  com segundo termo local (`local_center2` em
  `backend/unified_spatial_shading.py`; fatores
  espacial × (1 − s₁w₁) × (1 − s₂w₂), brilhos aditivos somados,
  penalidade por termo, linearização de 7 parâmetros exata no
  ponto atual) e resgate duplo no joint-local — se um termo
  (incl. multi-start) não passa no portão final, o segundo
  centro é triado em duas fases (quadrantes/cantos/bordas/
  centro σ 0,2, grade grosseira de gamma, finalistas na
  completa) com o primeiro fixo no melhor de um termo, polido
  por refino do segundo centro/σ + grade de gamma. Portões
  finais inalterados (≤60% do estágio 1), exigindo também o
  segundo termo significativo; controle 674 intacto.
- Resultado (evidência D): oráculo duplo nos centros
  verdadeiros com RMSE penalizado 4,07 (bruto ~0,6), sombra
  0,700 e brilho 81,0 recuperados, alfa resolvido com margem
  9,1; classificação completa resgata via dual, gamma ≈0,65,
  transformação e alfa ok, zero WRONG. Hipóteses seguem E.
- Testes: 1 teste novo barato (composição dual + consistência
  da linearização de 7 parâmetros) e 1 regressão completa do
  resgate duplo (aprovado, 800 s — caminho completo estágio 1
  + resgate + multi-start + dual); consistência de docs e
  validações 9 aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 20/12/2026 — refino do quadrilátero marcado (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (42 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (API do GitHub + `ls-remote`): ShadowMountPlus
  segue em `40fea1c` (release 1.7beta12), #239/#237 abertos sem
  correção para PPSA38500 01.002.002 FW 13.60, #245 fechada sem
  correção para o alvo; kraken-mount segue v0.6.0 (`19ec2d5`),
  #130 fechada sem prova para o alvo. Matriz pontuada inalterada.
  Nenhuma evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone): todos os classificadores de foto
  pressupunham o quadrilátero geométrico marcado sem erro.
  Medido o penhasco: deslocar a marcação ~30 px (~6% da aresta
  de ~480 px) ainda classifica; 40 px, escala 0,85/1,15 ou um
  canto 40 px fora derrubam para `incompatible` (centros cruzam
  para o patch vizinho). Escores baratos de borda/planicidade
  foram medidos e rejeitados (bacia estreita; aliasing entre
  patches da grade). Implementado
  `backend/unified_quad_refinement.py`: escore rápido do modelo
  conjunto (warp 256×256, mediana 5×5 nos centros, estatísticas
  suficientes pré-computadas por combinação; blend linear
  aproximado por sRGB só no escore, piso ~12 RMSE; ~0,01 s por
  avaliação contra ~0,3 s da classificação completa), partidas
  grosseiras (translações/escalas) + descida multi-escala
  (translação, escala, cantos) com deslocamento de canto
  ≤20% da menor aresta, uso do refinado só se o escore cair a
  ≤60% do inicial e veredito sempre da cascata completa
  (`evaluate_photo` integrado; marcado já pronto não refina).
  Documento gerado em `docs/UNIFIED_QUAD_REFINEMENT.md`;
  controle 674 intacto.
- Resultado (evidência D): arnês 3 verdades × 5 perturbações —
  prontos 0/15 antes, 13/15 depois, zero pronto errado (os 2
  restantes recusam honestamente). Controles negativos: fundo
  uniforme e quadrilátero longe do marcador seguem não prontos
  (sem marcador inventado); gamma 0,65 + deslocamento de 40 px
  tem o quadrilátero recuperado e segue para a cascata.
  Quadrilátero refinado não é geometria verdadeira (platô de
  RMSE baixo, erro de canto de dezenas de px): só alinha os
  centros de amostragem. Hipóteses seguem E.
- 6 testes novos; subconjunto refino + consistência de docs
  com 12 aprovados, ruff limpo nos arquivos novos.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 20/12/2026 — ruído semeado nos arneses + diagonais no refino (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec` (43 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (API do GitHub + `ls-remote`): ShadowMountPlus
  segue 1.7beta12, #239/#237 abertos sem correção para PPSA38500
  01.002.002 FW 13.60, #245 fechada sem correção para o alvo;
  kraken-mount segue v0.6.0, #130 fechada sem prova para o alvo.
  Matriz pontuada inalterada. Nenhuma evidência capaz de resolver
  a integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2 conectar
  o GitHub e selecionar o repo.
- Achado de reprodutibilidade: `perspective_sampling._degrade`
  ignorava o parâmetro `seed` (`Image.effect_noise` não aceita
  semente), então os arneses de foto variavam entre execuções —
  os 2 casos não prontos do refino de quadrilátero (13/15)
  classificavam numa reexecução isolada. Implementado ruído
  semeado reproduzível (média de 4 uniformes de `randbytes`,
  Irwin–Hall reescalado por LUT para o σ pedido; caudas truncadas
  em ±3,46σ, registrado; σ medido 3,04 para σ=3). Mesma semente
  => bytes idênticos (teste novo).
- Com ruído reproduzível, varredura de sementes nos casos antes
  falhos: `scale0.85` pronto nas seeds 1/2/3/7; `corner60`
  falhava na seed 2 (mínimo local da descida só em eixos para
  erro diagonal +60,+60). Adicionados movimentos diagonais de
  canto à descida do refino (avaliações ~156→~330, segundos):
  `corner60` pronto nas 4 seeds, zero pronto errado; teste de
  regressão seed 2. Relatório regenerado: prontos 0/15 antes,
  15/15 depois (determinístico). Controle 674 intacto.
- Testes: perspectiva + refino 116 aprovados; marcador unificado
  + sessão em cascata + sessão de observação 62 aprovados; ruff
  limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 21/12/2026 — dobra de tecido: sombreamento periódico (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (44 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + API de issues): ShadowMountPlus
  segue em `40fea1c` (1.7beta12), #239/#237 abertos sem correção
  para PPSA38500 01.002.002 FW 13.60, #245 fechada sem correção
  para o alvo; kraken-mount segue em `19ec2d5` (v0.6.0), #130
  fechada sem prova para o alvo. Matriz pontuada inalterada.
  Nenhuma evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone): degradações realistas de foto ainda
  não modeladas. Blur (raio ≤5), JPEG (qualidade ≥20) e
  downscale (0,25×) medidos sem efeito (mediana nos centros).
  Dobra de tecido — sombreamento periódico no espaço físico do
  quadrilátero — derruba: amplitude 0,15 a 6 ciclos/peça já
  deixa o espacial+radial em RMSE ~9–12 sem pronto; 0,2–0,3 em
  12–20. Implementado termo de dobra no ajuste espacial
  (`1 + a·sen(2πf·d) + b·cos(2πf·d)` compondo
  multiplicativamente; vetor de parâmetros 7→9, linearização
  geral exata no ponto atual, penalidade por a²+b²) e resgate
  em `backend/unified_wrinkle_shading.py`: a bacia em (f, θ) é
  estreita (errar f por 0,5 ou θ por 15° devolve RMSE ~10–15),
  então triagem fina (f 1–7 passo 0,25; θ passo 15°; refino
  local) só na melhor combinação sem dobra — expandindo para
  todas as hipóteses de alfa quando a triagem não acha bacia
  (medido: f6 lia alfa premultiplied) — e classificação
  completa nos finalistas, com portões (pronto com RMSE ≤5,
  ≤60% do sem dobra, amplitude ≥0,05). Documento gerado em
  `docs/UNIFIED_WRINKLE.md`; controle 674 intacto.
- Resultado (evidência D): arnês 3 verdades × 5 casos prontos
  3/15 sem resgate, 15/15 com resgate, zero WRONG, f/θ e
  amplitude recuperados (ex.: 5,0/30° amp 0,200). Limite: se a
  transformação sem dobra já vier errada, a triagem não resgata;
  integração à cascata `unified_session` fica para ciclo
  futuro. Hipóteses seguem E.
- Testes: 5 novos; dobra + espacial + radial + consistência de
  docs 26 aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  integração do resgate de dobra à cascata ou reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 21/12/2026 — resgate de dobra integrado à cascata (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec` (45 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  PRs abertos no repo principal). Fonte primária (`ls-remote` +
  API de issues/releases): ShadowMountPlus segue em `40fea1c`
  (1.7beta12), #239/#237 abertos sem correção para PPSA38500
  01.002.002 FW 13.60, #245 fechada sem correção para o alvo;
  kraken-mount segue em `19ec2d5` (v0.6.0), #130 fechada sem
  prova para o alvo. Matriz pontuada inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era integrar
  o resgate de dobra à cascata): estágio `wrinkle` entre
  `radial` e `joint_local` em `backend/unified_session.py`,
  reaproveitando o veredito radial já calculado (parâmetro
  `plain` novo em `classify_by_transform_wrinkle`). Aceitação
  exige resgate aceito nos portões próprios (pronto, RMSE ≤60%
  do radial, amplitude ≥0,05) além dos da cascata (RMSE ≤5,
  saturação ≤10%); pronto sem resgate aceito escala com motivo
  `wrinkle_rescue_not_accepted`. Orçamento `max_stage="wrinkle"`
  disponível; `evaluate_photo`/refino de quadrilátero herdam.
- Medições (evidência D): foto com dobra 0,2 f5/30° resolve no
  estágio `wrinkle` em ~12 s (RMSE 2,25, alfa ok); o
  `joint_local` sobre a mesma foto não concluiu em >6 min
  (sondagem interrompida, sem veredito). Segurança: gamma
  0,5+gradiente e dobra+gamma 0,5/0,65/0,8/1,3 recusam no
  resgate sem pronto-errado (RMSE 10,7–23,9) e escalam.
  Relatório regenerado (`docs/UNIFIED_SESSION.md`): limpo
  plain×3, balanço radial×3, gamma05 joint_local×3, dobra
  wrinkle×3, brilho joint_local×1, zero WRONG. Custo: foto que
  escala ao conjunto paga ~12–25 s a mais de triagem de dobra.
  Limite registrado: dobra+gamma simultâneos seguem sem modelo
  (recusam honestamente); candidato a ciclo futuro. Hipóteses
  seguem E; controle 674 intacto.
- Testes: 2 novos (dobra aceita no estágio; gamma recusa com
  `escalation_pending` em `max_stage="wrinkle"`); sessão +
  dobra + consistência de docs 19 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  modelo conjunto dobra+gamma ou reavaliação de provedores a
  cada mudança documentada das issues monitoradas.

## 21/12/2026 — resgate conjunto dobra+gamma (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (46 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  PRs abertos no repo principal). Fonte primária (`ls-remote` +
  API de issues/releases): ShadowMountPlus segue em `40fea1c`
  (1.7beta12), #239/#237 abertos sem correção para PPSA38500
  01.002.002 FW 13.60, #245 fechada sem correção para o alvo;
  kraken-mount segue em `19ec2d5` (v0.6.0), #130 fechada sem
  prova para o alvo. Matriz pontuada inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era o modelo
  conjunto dobra+gamma): medido que o RMSE radial em função do
  gamma é plano sob dobra (mínimo no gamma errado, alfa trocado
  compensando), então gamma e dobra são triados juntos.
  Implementado em `backend/unified_wrinkle_shading.py`:
  `screen_wrinkle_gamma` (ln(gamma) ±0,2–0,6 passo 0,2 × grade
  fina (f, θ) nos alfas plausíveis — o da melhor combinação
  radial + par blend sRGB/linear — com penalidade de gamma,
  refino de gamma/(f, θ); ~41–48 s) e
  `classify_by_transform_wrinkle_gamma`, que só roda após o
  resgate sem gamma recusar e aceita com pronto, RMSE ≤60% do
  radial, amplitude ≥0,05, score penalizado ≤5 e saturação da
  observação original ≤10%.
- Resultado (evidência D): arnês 3 verdades × gamma 0,65/1,3
  com dobra 0,2 f5/30° prontos 6/6, WRONG 0, gamma estimado a
  ≤0,02 do verdadeiro, RMSE ~2,1–2,4 (relatório regenerado em
  `docs/UNIFIED_WRINKLE.md`). Controle negativo: gamma 0,65 +
  gradiente sem dobra não é aceito pelo resgate conjunto e não
  produz pronto-errado. Integração à cascata fica para ciclo
  futuro, após medir o custo em fotos sem dobra. Hipóteses
  seguem E; controle 674 intacto.
- Testes: 2 novos; dobra + consistência de docs 13 aprovados;
  ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  integração do resgate conjunto à cascata ou reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 21/12/2026 — resgate conjunto dobra+gamma integrado à cascata (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (47 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  PRs abertos no repo principal). Fonte primária (`ls-remote` +
  API de issues/releases): ShadowMountPlus segue em `40fea1c`
  (1.7beta12), #239/#237 abertos sem correção para PPSA38500
  01.002.002 FW 13.60, #245 fechada sem correção para o alvo;
  kraken-mount segue em `19ec2d5` (v0.6.0), #130 fechada sem
  prova para o alvo. Matriz pontuada inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era integrar
  o resgate conjunto à cascata após medir o custo sem dobra):
  medido antes de integrar — dobra+gamma 0,65 aceito pelo
  resgate conjunto (RMSE 2,23, gamma estimado 0,654, sem WRONG);
  gamma 0,5+gradiente e gamma 0,65+brilho local recusam sem
  aceitação indevida, pagando ~50 s de triagem (gamma, f, θ)
  além do estágio de dobra. Custo aceito: quem escala ao
  `joint_local` já paga dezenas de segundos a minutos, e a
  classe dobra+gamma não tinha outro caminho (o conjunto não
  modela a dobra). Implementado estágio `wrinkle_gamma` entre
  `wrinkle` e `joint_local` em `backend/unified_session.py`,
  reaproveitando o veredito de dobra (parâmetro
  `wrinkle_verdict` novo em
  `classify_by_transform_wrinkle_gamma`); aceitação exige
  resgate aceito nos portões próprios além dos da cascata, com
  saturação da observação original; `gamma_estimate` propagado;
  orçamento `max_stage="wrinkle_gamma"` disponível;
  `evaluate_photo`/refino de quadrilátero herdam.
- Relatório regenerado (`docs/UNIFIED_SESSION.md`): limpo
  plain×3, balanço radial×3, gamma05 joint_local×3, dobra
  wrinkle×3, dobra+gamma065 wrinkle×1 + wrinkle_gamma×2 (uma
  verdade já dentro dos portões no estágio sem gamma, julgada
  ok), brilho joint_local×1, zero WRONG. Hipóteses seguem E;
  controle 674 intacto.
- Testes: 2 novos (dobra+gamma aceita no estágio; gamma+
  gradiente recusa com `escalation_pending` em
  `max_stage="wrinkle_gamma"`); sessão + dobra + consistência
  de docs 23 aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas ou nova degradação realista não modelada.

## 21/12/2026 — borda de sombra: degrau de iluminação (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (48 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  PRs abertos no repo principal). Fonte primária (`ls-remote` +
  API de issues): ShadowMountPlus segue em `40fea1c`
  (1.7beta12), #239/#237 abertos sem correção para PPSA38500
  01.002.002 FW 13.60, #245 fechada sem correção para o alvo;
  kraken-mount segue em `19ec2d5` (v0.6.0), #130 fechada sem
  prova para o alvo. Matriz pontuada inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo. Alvo confirmado por M2 hoje: ciclos em
  PPSA38500 01.002.002, 01.003.001 só monitorado no radar.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era nova
  degradação realista não modelada): distorção de lente barril
  medida em foto sintética e descartada (só derruba em
  k = −0,3, extremo e já corrigido pelo celular). Borda de
  sombra — metade da peça na sombra, degrau de iluminação ao
  longo de uma reta — derruba: profundidade 0,3 já deixa o
  espacial+radial em RMSE ~10 ambíguo, 0,5 em ~15–20, 0,7
  incompatível. Implementado termo sigmoide no ajuste espacial
  (`1 + a·σ((d − offset)/softness)` compondo
  multiplicativamente; vetor de parâmetros 9→10, linearização
  geral exata, penalidade por a², sobre-relaxação também com
  dobra/borda e mais rodadas com borda — oráculo suave parava
  em a = −0,18 contra −0,5 real) e resgate em
  `backend/unified_shadow_edge.py`: triagem (θ passo 15°,
  offset −0,3–0,3 passo 0,1, suavidade 0,01/0,03/0,08) na
  melhor combinação, expansão de alfa se não achar bacia,
  refino em duas passagens com o alfa que achou a bacia (o
  refino no alfa do plain escolhia suavidade nítida demais,
  margem de alfa 5,93 contra portão 6) e finalista suave de
  diversidade perto do melhor; classificação completa nos
  finalistas com portões (pronto, RMSE ≤60% do sem sombra,
  |a| ≥0,1). Documento gerado em `docs/UNIFIED_SHADOW_EDGE.md`;
  controle 674 intacto.
- Resultado (evidência D): arnês 3 verdades × 5 casos prontos
  3/15 sem resgate, 14/15 com resgate, zero WRONG. Limite:
  borda suave identity (0,5, 90°, offset −0,15, suavidade
  0,05) segue sem pronto por margem de alfa — quase
  degenerada com o gradiente; recusa honesta, sem WRONG.
  Controles negativos: gamma+gradiente e dobra não são
  aceitos pelo resgate. Integração à cascata fica para ciclo
  futuro, após medir o custo em fotos sem sombra (~9–43 s
  quando a triagem expande de alfa). Hipóteses seguem E.
- Testes: 5 novos; borda + espacial + consistência de docs +
  base da dobra 12 aprovados na rodada final (espacial 15 com
  consistência antes); ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  integração do resgate de borda à cascata ou reavaliação de
  provedores a cada mudança documentada das issues monitoradas.

## 21/12/2026 — resgate de borda de sombra integrado à cascata (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (49 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  PRs/issues abertos no repo principal). Fonte primária
  (`ls-remote` + API de issues): ShadowMountPlus segue em
  `40fea1c` (1.7beta12), #239/#237 abertos sem correção para
  PPSA38500 01.002.002 FW 13.60, #245 fechada sem correção para
  o alvo; kraken-mount segue em `19ec2d5` (v0.6.0), #130
  fechada sem prova para o alvo. Matriz pontuada inalterada.
  Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era integrar
  o resgate de borda à cascata após medir o custo sem sombra):
  medido antes de integrar — foto com sombra 0,5/45° aceita no
  resgate em ~14 s (RMSE 2,85, alfa ok) e recusada pelo resgate
  de dobra após ~22 s; controles negativos sem sombra recusam
  sem pronto-errado pagando a triagem: dobra ~36 s,
  dobra+gamma 0,65 ~41 s, gamma 0,5+gradiente ~42 s,
  gamma 0,65+brilho ~34 s. Sombra+gamma 0,65 recusa no resgate
  simples (~40 s) — resgate conjunto sombra+gamma fica como
  frente futura, como foi dobra+gamma. Sombra suave 0,15–0,25
  deixa o radial não-pronto (RMSE 5,6–9,5), então o resgate
  sempre tenta quando a cascata escala. Implementado estágio
  `shadow` logo após o radial em `backend/unified_session.py`
  (antes da dobra, para a foto com sombra não pagar os
  resgates de dobra), reaproveitando o veredito radial;
  aceitação exige resgate aceito nos portões próprios além dos
  da cascata; orçamento `max_stage="shadow"` disponível;
  `evaluate_photo`/refino de quadrilátero herdam.
- Relatório regenerado (`docs/UNIFIED_SESSION.md`): limpo
  plain×3, balanço radial×3, gamma05 wrinkle×1 + joint_local×2,
  dobra wrinkle×3, dobra+gamma wrinkle×1 + wrinkle_gamma×2,
  sombra shadow×3, brilho joint_local×1, zero WRONG.
  Hipóteses seguem E; controle 674 intacto.
- Testes: 2 novos (sombra aceita no estágio; gamma+gradiente
  recusa com `escalation_pending` em `max_stage="shadow"`);
  sessão + borda + consistência de docs 23 aprovados; ruff
  limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  resgate conjunto sombra+gamma, reavaliação de provedores a
  cada mudança documentada das issues monitoradas ou nova
  degradação realista não modelada.

## 21/12/2026 — resgate conjunto sombra+gamma (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec` (50 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  PRs/issues abertos no repo principal). Fonte primária
  (`ls-remote` + API de issues): ShadowMountPlus segue em
  `40fea1c` (1.7beta12), #239/#237 abertos sem correção para
  PPSA38500 01.002.002 FW 13.60, #245 fechada sem correção para
  o alvo; kraken-mount segue em `19ec2d5` (v0.6.0), #130
  fechada sem prova para o alvo. Matriz pontuada inalterada.
  Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era o
  resgate conjunto sombra+gamma): medido antes — sombra
  0,5/45° + gamma 0,65/1,3 recusava no resgate simples nas 3
  verdades (RMSE 17–23, ~33–45 s, zero WRONG). Implementado
  `classify_by_transform_shadow_gamma` em
  `backend/unified_shadow_edge.py`, no desenho de dobra+gamma:
  triagem conjunta (gamma, θ, offset, suavidade) — grade
  grosseira de ln(gamma) ±0,2–0,6 passo 0,2 × grade da borda
  nos alfas plausíveis (o da melhor combinação radial + par
  blend sRGB/linear), refino de gamma e da borda, classificação
  completa na observação corrigida; aceitação exige pronto,
  RMSE ≤60% do radial, |a| ≥0,1, score penalizado por
  |ln gamma| ≤5 e saturação da observação original ≤10%;
  `gamma_estimate` propagado; `shadow_verdict` reaproveita o
  estágio de sombra sem repetir a triagem. Documento
  `docs/UNIFIED_SHADOW_EDGE.md` ganhou a seção do resgate
  conjunto; controle 674 intacto.
- Resultado (evidência D): arnês 3 verdades × gamma 0,65/1,3
  prontos 6/6 com o resgate conjunto, zero WRONG, gamma
  estimado 0,6538/1,284, RMSE 2,85–3,20. Controle negativo:
  gamma+gradiente sem sombra não é aceito. Custo por caso
  ~2 min (triagem simples que recusa + triagem conjunta);
  integração à cascata fica para ciclo futuro, após medir o
  custo em fotos sem sombra+gamma, como foi com a borda.
  Hipóteses seguem E.
- Testes: 2 novos (sombra+gamma aceita no resgate conjunto;
  gamma+gradiente sem sombra recusa sem WRONG); ruff limpo
  nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  integração do resgate sombra+gamma à cascata (medir custo
  nos controles negativos), reavaliação de provedores a cada
  mudança documentada das issues monitoradas ou nova
  degradação realista não modelada.

## 21/12/2026 — resgate sombra+gamma integrado à cascata (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec` (51 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  PRs/issues abertos no repo principal). Fonte primária
  (`ls-remote` + API de issues): ShadowMountPlus segue em
  `40fea1c` (1.7beta12), #239/#237 abertos sem correção para
  PPSA38500 01.002.002 FW 13.60, #245 fechada sem correção para
  o alvo; kraken-mount segue em `19ec2d5` (v0.6.0), #130
  fechada sem prova para o alvo. Matriz pontuada inalterada.
  Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era integrar
  o resgate sombra+gamma à cascata após medir o custo nos
  controles negativos): medido antes de integrar — sombra
  0,5/45° + gamma 0,65 aceita no resgate conjunto reaproveitando
  o veredito de sombra em ~110 s (RMSE 2,85, gamma estimado
  0,6538); controles negativos recusam sem pronto-errado
  pagando a triagem: dobra ~121 s, gamma 0,5+gradiente ~107 s
  (finalista pronto com |a|≈0, barrado pelo portão de
  profundidade). Por esse custo, o estágio `shadow_gamma`
  entra depois de `wrinkle_gamma` e antes do `joint_local` em
  `backend/unified_session.py`, não logo após a sombra: foto de
  dobra/dobra+gamma resolve nos estágios de dobra sem pagar a
  triagem; quem paga é quem já escalaria ao conjunto e a foto
  sombra+gamma (que em troca paga as triagens de dobra
  recusando). Aceitação exige resgate aceito nos portões
  próprios além dos da cascata; orçamento
  `max_stage="shadow_gamma"` disponível; `gamma_estimate`
  propagado; `evaluate_photo`/refino de quadrilátero herdam.
- Relatório regenerado (`docs/UNIFIED_SESSION.md`, com cenário
  novo `sombra_gamma065`): limpo plain×3, balanço radial×3,
  gamma05 wrinkle×1 + joint_local×2, dobra wrinkle×3,
  dobra+gamma wrinkle×1 + wrinkle_gamma×2, sombra shadow×3,
  sombra+gamma shadow_gamma×1, brilho joint_local×1, zero
  WRONG. Hipóteses seguem E; controle 674 intacto. Nota: a
  máquina reiniciou durante a primeira regeneração do
  relatório (saída em `/tmp` perdida); a segunda rodou com
  checkpoint por cenário fora do repo.
- Testes: 2 novos (sombra+gamma aceita no estágio; gamma+
  gradiente recusa com `escalation_pending` em
  `max_stage="shadow_gamma"`); subconjunto da sessão 6
  aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas ou nova degradação realista não modelada
  (ex.: sombra+dobra combinadas, ainda sem modelo).

## 21/12/2026 — resgate conjunto sombra+dobra + estágio na cascata (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (52 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  PRs/issues abertos no repo principal). Fonte primária
  (`ls-remote` + API de issues): ShadowMountPlus segue em
  `40fea1c` (1.7beta12), #239/#237 abertos sem correção para
  PPSA38500 01.002.002 FW 13.60, #245 fechada sem correção para
  o alvo; kraken-mount segue em `19ec2d5` (v0.6.0), #130
  fechada sem prova para o alvo. Matriz pontuada inalterada.
  Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era nova
  degradação combinada sem modelo — sombra+dobra): medido
  antes — sombra 0,5/45° + dobra 0,2 f=5/30° deixa o radial
  em RMSE 22–26 sem leitura nas 3 verdades, cada resgate
  isolado recusa (~23–39 s), e o oráculo com os dois termos
  lê pronto (RMSE 3,6–3,8). Implementado
  `backend/unified_shadow_wrinkle.py`: triagem alternada
  sombra→dobra→sombra→dobra (a semente do topo da grade de
  sombra já é a borda verdadeira mesmo com a dobra presente;
  até 4 candidatos separados da grade de dobra refinados —
  fora da grade a bacia é estreita e candidato espúrio vence
  a grade, medido f=4,7/θ=52°), parada antecipada na bacia,
  expansão de alfa com sonda barata e portão de evidência
  dos dois termos (grades isoladas melhoram o radial sem
  explicar sozinhas; gamma 0,65+gradiente barra em ~15 s em
  vez de 312 s de triagem recusando, medido). Aceitação com
  os dois portões de termo ao mesmo tempo (|a| ≥0,1 e
  amplitude ≥0,05); integrado à cascata como estágio
  `shadow_wrinkle` após `shadow_gamma`, com orçamento
  `max_stage="shadow_wrinkle"`; `evaluate_photo`/refino de
  quadrilátero herdam. Documento gerado em
  `docs/UNIFIED_SHADOW_WRINKLE.md`; relatório da cascata
  regenerado com cenário novo `sombra_dobra`
  (shadow_wrinkle×1, zero WRONG nos demais cenários);
  controle 674 intacto.
- Resultado (evidência D): arnês 3 verdades × 2 casos (na
  grade e fora da grade) 0/6 prontos sem resgate, 6/6 com o
  resgate conjunto, zero WRONG. Controles negativos: só
  dobra, só sombra e gamma+gradiente barram no portão de
  evidência sem pronto-errado. Hipóteses seguem E.
- Testes: 6 novos no módulo (combinado, fora da grade, três
  controles negativos, limpo pula) + 1 novo na sessão
  (aceita no estágio `shadow_wrinkle`); consistência de
  docs 6 aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas ou nova degradação realista não
  modelada (ex.: sombra+dobra+gamma combinados).

## 21/12/2026 — resgate conjunto sombra+dobra+gamma (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec` (53 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  PRs/issues abertos no repo principal). Fonte primária
  (`ls-remote` + API de issues/releases): ShadowMountPlus segue
  em `40fea1c` (1.7beta12), #239/#237 abertos sem correção para
  PPSA38500 01.002.002 FW 13.60, #245 fechada sem correção para
  o alvo; kraken-mount segue em `19ec2d5` (v0.6.0), #130
  fechada sem prova para o alvo. Matriz pontuada inalterada.
  Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente independente executada (tabela real das 11.171 peças
  segue fora deste clone; próximo passo registrado era
  sombra+dobra+gamma): medido antes — sombra 0,5/45° + dobra
  0,2 f=5/30° + gamma 0,65 deixa o radial em RMSE 21,76, o
  resgate sombra+dobra sem gamma recusa (finalista RMSE de
  triagem 9,43, ~144 s com expansão de alfa) e com a correção
  exata aceita (RMSE 3,629). Implementado em
  `backend/unified_shadow_wrinkle.py`:
  `classify_by_transform_shadow_wrinkle_gamma` varre ln(gamma)
  (grade −0,6–0,6 + refinos ±0,05/±0,025, score penalizado)
  sobre os finalistas recusados (~2,5 s; melhor score 4,47 em
  gamma≈0,67), só classifica a observação corrigida se o
  score promete bacia (≤6,5) e aceita só com o resgate aceito
  na corrigida + pronto + RMSE ≤60% do radial original +
  score ≤5 + saturação da observação original ≤10%. Só roda
  se a triagem alternada tentou e recusou: gamma+gradiente
  barra no portão de evidência dos dois termos e não paga a
  varredura. Integrado à cascata como estágio
  `shadow_wrinkle_gamma` após `shadow_wrinkle`, reaproveitando
  o veredito dele, com orçamento
  `max_stage="shadow_wrinkle_gamma"`; `gamma_estimate`
  propagado. Arnês do módulo ganhou
  `shadow_wrinkle_gamma_report` e seção no
  `docs/UNIFIED_SHADOW_WRINKLE.md`; relatório da cascata
  ganhou cenário `sombra_dobra_gamma065`
  (shadow_wrinkle_gamma×1, zero WRONG); controle 674 intacto.
- Resultado (evidência D): sombra+dobra+gamma 0,65 aceita com
  gamma estimado 0,6703, RMSE 3,637, score 4,437, zero WRONG;
  controle negativo gamma+gradiente pula a varredura sem
  pronto-errado. Hipóteses seguem E.
- Testes: 2 novos no módulo (recupera via varredura de
  finalistas; gamma+gradiente pula) + 1 novo na sessão (aceita
  no estágio `shadow_wrinkle_gamma`), 3 aprovados em 525,71 s;
  ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas ou nova degradação realista não modelada
  (ex.: sombra+dobra+brilho local, ou ampliar o arnês
  sombra+dobra+gamma para gamma 1,3/outras verdades).

## 21/12/2026 — sombra+dobra+gamma 1,3: varredura também no alfa (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec` (54 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária: ShadowMountPlus segue em `40fea1c`
  (1.7beta12), #239/#237 abertos sem correção para PPSA38500
  01.002.002 FW 13.60; kraken-mount segue em `19ec2d5`
  (v0.6.0), #130 fechada sem prova para o alvo. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente independente executada (próximo passo registrado:
  ampliar o arnês sombra+dobra+gamma para gamma 1,3): medido
  antes — gamma 1,3 recusava sem leitura (radial RMSE 27,602,
  score de varredura 12,288 acima do portão de bacia 6,5,
  zero WRONG). Causa: com gamma >1 o radial escolhe alfa
  errado (`alpha_premultiplied` vs. verdade
  `alpha_blend_srgb`) e a varredura de gamma estava presa ao
  alfa do plain — oráculo com correção exata: RMSE 3,683 no
  alfa certo, 12,452 no do plain. Correção em
  `backend/unified_shadow_wrinkle.py`:
  `screen_shadow_wrinkle_gamma` varre também as 7 hipóteses
  de alfa (refinos mantêm o alfa vencedor; `alpha_screen`
  registrado; relatório expõe `screen_score`/`gamma_screen`/
  `alpha_screen`). Aceitação inalterada — quem decide é a
  classificação completa da observação corrigida, mesmos
  portões. `docs/UNIFIED_SHADOW_WRINKLE.md` atualizado
  (arnês gamma 2/2).
- Resultado (evidência D): sombra+dobra+gamma 1,3 aceita com
  gamma estimado 1,3165, RMSE 3,599, score 4,149,
  `alpha_screen=alpha_blend_srgb`, zero WRONG; controle 674
  intacto. Hipóteses seguem E.
- Testes: 1 novo (gamma 1,3 recupera via varredura com alfa),
  aprovado em 143,18 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas ou nova degradação realista não modelada
  (ex.: sombra+dobra+brilho local, ou gamma 1,3 em outras
  verdades do arnês).

## 22/12/2026 — gamma 1,3 nas três verdades + medição sombra+dobra+brilho (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (55 commits à
  frente na branch local antes deste ciclo, sem sobrescrita; sem
  issues/PRs abertos no repo principal). Fonte primária
  (`ls-remote` + API de issues): ShadowMountPlus segue em
  `40fea1c` (1.7beta12), #239/#237 abertos sem correção para
  PPSA38500 01.002.002 FW 13.60; kraken-mount
  (`quer3q/kraken-mount`) segue em `19ec2d5` (v0.6.0), #130
  fechada sem prova para o alvo. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (próximo passo registrado: gamma 1,3 em
  outras verdades): sombra+dobra+gamma 1,3 aceita também em
  rot90/perm_grb/alpha_blend_linear (gamma estimado 1,284,
  RMSE 3,696, score 4,196, `alpha_screen=alpha_blend_linear`,
  382 s) e flip_top_bottom/grayscale_luma/alpha_ignored
  (gamma 1,284, RMSE 3,884, score 4,384,
  `alpha_screen=alpha_ignored`, 151 s), zero WRONG nas duas.
  Arnês gamma em `docs/UNIFIED_SHADOW_WRINKLE.md` vai a 4/4;
  a verdade flip vira teste (custo comparável ao existente),
  a rot90 fica só no arnês pelo custo de 382 s. Controle 674
  intacto; hipóteses seguem E.
- Medição negativa (outro próximo passo registrado:
  sombra+dobra+brilho local, amp 80, centro (0,2;−0,1),
  σ 0,25): radial RMSE 29,555 sem leitura e o resgate
  sombra+dobra barra no portão de evidência de dois termos
  (razões sombra 0,949 / dobra 0,89 — o blob infla as duas
  grades isoladas); o classificador de luz local isolado
  também recusa sem WRONG. Oráculo com os três termos nos
  parâmetros verdadeiros: RMSE bruto 4,58 (amp 80) / 3,197
  (amp 40), mas o score penalizado fica 9,44 / 6,179, acima
  do portão de pronto (≤5), com canal/alfa sem margem — um
  resgate triplo exige redesenhar o portão (ex.: RMSE bruto +
  margens), não afrouxar o atual; registrado como desenho
  pendente, sem código neste ciclo.
- Testes: 1 novo (gamma 1,3 na verdade flip) + consistência
  de docs, 7 aprovados em 155,58 s; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  desenho do resgate sombra+dobra+brilho com portão próprio
  validado contra controles negativos, ou reavaliação de
  provedores a cada mudança documentada das issues
  monitoradas.

## 22/12/2026 — resgate triplo sombra+dobra+brilho local (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec` (56 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote`): ShadowMountPlus segue em
  `40fea1c` (1.7beta12) e kraken-mount em `19ec2d5` (v0.6.0);
  a página da issue ShadowMountPlus #239 (PPSA38500 FW 13.60)
  segue sem correção — a análise registrada atribui o crash à
  camada NSFS do sistema, sem mecanismo alternativo para PKG
  instalado. Matriz inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (próximo passo registrado: desenho do
  resgate sombra+dobra+brilho com portão próprio):
  `backend/unified_shadow_wrinkle_local.py` — busca alternada
  sementes de sombra → grade de dobra → grade de centro/σ do
  blob → refinos finos (centro/σ, suavidade, dobra), parada na
  bacia (score ≤6,5), expansão de alfa sem bacia e sonda que
  pula refinos quando a grade local não promete bacia
  (>13). Portão próprio de três termos: RMSE bruto ≤4,
  score ≤60% do radial, transformação resolvida, margem de
  alfa ≥4,5, canal resolvido ou da mesma família, três
  termos significativos (|shadow_a| ≥0,1, amplitude ≥0,05,
  amp local ≥15 ou |s| ≥0,15) e saturação ≤10%; o alfa não
  é marcado resolvido. `docs/UNIFIED_SHADOW_WRINKLE_LOCAL.md`
  gerado do arnês.
- Resultado (evidência D): amp 40 aceita em 38 s (RMSE bruto
  2,756, score 5,492, margem de alfa 5,776, zero WRONG);
  amp 80 recusa sem WRONG (melhor finalista score 14,899);
  controles negativos recusam — sombra+dobra sem brilho no
  termo local espúrio (amp 2,41) e gamma 0,65+gradiente no
  RMSE bruto. Controle 674 intacto; hipóteses seguem E.
- Testes: 3 novos (aceita amp 40; recusa sem brilho; recusa
  gamma+gradiente), aprovados em 173,39 s; ruff limpo nos
  arquivos alterados.
- Próxima implementação: integração do resgate triplo à
  cascata `unified_session` (estágio após
  `shadow_wrinkle_gamma`, medindo custo nos negativos) ou
  correlação real das 11.171 peças quando a exportação local
  estiver acessível; reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 22/12/2026 — resgate triplo integrado à cascata (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (57 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + API de issues): ShadowMountPlus
  segue em `40fea1c` (1.7beta12), #239/#237 abertos sem correção
  para PPSA38500 01.002.002 FW 13.60, #245 fechada sem correção
  para o alvo; kraken-mount segue em `19ec2d5` (v0.6.0), #130
  fechada sem prova para o alvo. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (próximo passo registrado: integração do
  resgate triplo à cascata, medindo custo nos negativos):
  medido antes no módulo — amp 40 aceita em 39,1 s (score
  penalizado 5,492, margem de alfa 5,776, alfa não resolvido);
  gamma+gradiente recusa em 104,6 s e gamma+brilho 80 em
  112,9 s, sem pronto-errado (custo comparável ao
  `shadow_gamma`, pago só por quem já escalaria ao conjunto).
  Integrado em `backend/unified_session.py` como estágio
  `shadow_wrinkle_local` após `shadow_wrinkle_gamma` e antes
  de `joint_local`, reaproveitando o radial; aceitação só pelo
  portão próprio de três termos (o genérico rejeitaria score
  5,492 > 5 e margem 5,776 < 6), histórico marca pronto só
  nesse sentido e `evaluate_photo` trata aceito no triplo como
  pronto para revisão sem marcar o alfa resolvido. Arnês da
  cascata ganhou cenário `sombra_dobra_brilho40`
  (shadow_wrinkle_local×1, transformação ok, alfa unresolved,
  zero WRONG); `docs/UNIFIED_SESSION.md` e backlog atualizados.
- Resultado (evidência D): foto sombra+dobra+brilho amp 40
  escala por todos os estágios anteriores sem aceitação e
  aceita no triplo, melhor alfa correto mas não resolvido,
  controle 674 intacto. Hipóteses seguem E.
- Testes: 1 novo (aceita no estágio triplo) + consistência de
  docs, 7 aprovados em 325,09 s; ruff limpo nos arquivos
  alterados. O teste gamma+gradiente da cascata passa a
  incluir o estágio triplo na história esperada.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  sombra+dobra+brilho+gamma (varredura de gamma sobre
  finalistas do triplo, como no sombra+dobra+gamma) ou
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 22/12/2026 — resgate quádruplo sombra+dobra+brilho+gamma (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (58 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + clone raso): ShadowMountPlus
  segue em `40fea1c` (1.7beta12), #239/#237 abertos e #245
  fechada sem correção para PPSA38500 01.002.002 FW 13.60;
  kraken-mount avançou para `eae1678` em 22/12 (bundle
  ampr-emu-ng v0.5.4 + recusa de PKG PS4 com param.sfo
  malformado), ainda sem release nova (v0.6.0) e sem correção
  documentada para o alvo; #130 segue fechada sem prova.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (próximo passo registrado:
  sombra+dobra+brilho+gamma): medido antes — triplo+gamma
  0,65 (amp 40) recusava sem WRONG (RMSE bruto 5,459, margem
  de alfa 2,702, radial 72,351). Implementado em
  `backend/unified_shadow_wrinkle_local.py`:
  `screen_shadow_wrinkle_local_gamma` varre ln(gamma) e as 7
  hipóteses de alfa sobre os finalistas recusados do triplo
  (refinos ±0,05/±0,025) e
  `classify_by_transform_shadow_wrinkle_local_gamma` só
  classifica a corrigida se a varredura promete bacia, com
  aceitação só pelo portão triplo na corrigida + RMSE ≤60%
  do radial original + saturação original ≤10%. Bacia
  própria 7,5: o triplo aceito pontua 5,492 e a penalidade
  de gamma soma ~0,86 (piso ~6,4), então o portão 6,5 do
  sombra+dobra+gamma barraria o caso real (score medido
  7,021, gamma estimado 0,7408, alfa certo).
- Resultado (evidência D): aceita na corrigida com RMSE
  bruto 3,511, score 6,736, margem de alfa 4,622 (alfa não
  marcado resolvido), saturação original 0,015, zero WRONG,
  controle 674 intacto. Hipóteses seguem E.
- Testes: 1 novo (quádruplo gamma 0,65 aceita), aprovado em
  233,90 s; ruff limpo nos arquivos alterados.
- Próxima implementação: integração do quádruplo à cascata
  `unified_session` (estágio após `shadow_wrinkle_local`,
  reaproveitando o veredito do triplo e medindo custo nos
  negativos) ou correlação real das 11.171 peças quando a
  exportação local estiver acessível; reavaliação de
  provedores a cada mudança documentada das issues
  monitoradas (incl. release do kraken-mount com o bundle
  ampr-emu-ng v0.5.4).

## 22/12/2026 — resgate quádruplo integrado à cascata (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (59 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + páginas das issues):
  ShadowMountPlus segue em `40fea1c` (1.7beta12), #239/#237
  abertos sem correção para PPSA38500 01.002.002 FW 13.60
  (#239 com análise de que o redirect NSFS é do sistema e sem
  mecanismo alternativo p/ PKG instalado), #245 fechada sem
  correção para o alvo; kraken-mount segue em `eae1678`
  (v0.6.0, sem release nova), #130 sem prova para o alvo.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (próximo passo registrado: integração do
  quádruplo à cascata): estágio `shadow_wrinkle_local_gamma`
  em `backend/unified_session.py`, após `shadow_wrinkle_local`
  e antes de `joint_local`, reaproveitando o veredito triplo
  (`triple_verdict`); aceitação só pelo portão quádruplo
  (triplo na corrigida + RMSE ≤60% do radial original +
  saturação original ≤10%), histórico marca pronto só nesse
  sentido e `evaluate_photo` trata aceito como pronto para
  revisão sem marcar o alfa resolvido. Arnês ganhou cenário
  `sombra_dobra_brilho40_gamma065`; `docs/UNIFIED_SESSION.md`
  e backlog atualizados (linha da tabela na próxima
  regeneração completa do relatório).
- Resultado (evidência D): foto sombra+dobra+brilho amp 40 +
  gamma 0,65 escala por todos os estágios anteriores sem
  aceitação e aceita no quádruplo, melhor alfa correto mas
  não resolvido, gamma estimado dentro de 0,15 do verdadeiro,
  zero WRONG, controle 674 intacto. Hipóteses seguem E.
- Testes: 1 novo (aceita no estágio quádruplo) + validação de
  entrada + foto limpa, 3 aprovados em 418,36 s; ruff limpo
  nos arquivos alterados. O teste gamma+gradiente da cascata
  passa a incluir o estágio quádruplo na história esperada
  (não reexecutado neste ciclo).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  negativos do quádruplo na cascata (gamma+gradiente e
  gamma+brilho 80 pagando a varredura sem pronto-errado) ou
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas (incl. release do kraken-mount com o
  bundle ampr-emu-ng v0.5.4).

## 22/12/2026 — negativos do quádruplo na cascata (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (60 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + páginas das issues):
  ShadowMountPlus segue em `40fea1c` (1.7beta12), #239/#237
  sem correção para PPSA38500 01.002.002 FW 13.60 (#239 segue
  atribuindo o SIGBUS à camada NSFS do sistema, sem mecanismo
  alternativo p/ PKG instalado), #245 sem correção para o
  alvo; kraken-mount segue em `eae1678` (v0.6.0, sem release
  nova), #130 sem prova para o alvo. Matriz inalterada.
  Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem
  login: push/PR seguem bloqueados até M2 conectar o GitHub
  e selecionar o repo.
- Frente executada (próximo passo registrado: negativos do
  quádruplo na cascata): dois testes novos em
  `tests/test_unified_session.py` com orçamento até
  `shadow_wrinkle_local_gamma` — gamma 0,5 + gradiente
  (0,4/0,2) e gamma 0,65 + brilho local amp 80 (centro
  0,3/−0,2, σ 0,18), ambos sem sombra/dobra. Nos dois, nenhum
  estágio aceita, o portão quádruplo recusa
  (`shadow_wrinkle_local_gamma_rescue.accepted=false`) e a
  escalação fica pendente para o `joint_local`: a varredura
  de gamma sobre os finalistas do triplo não inventa
  sombra+dobra. `docs/UNIFIED_SESSION.md` e backlog
  atualizados.
- Resultado (evidência D): zero pronto-errado nos dois
  negativos; controle 674 intacto; hipóteses seguem E. A
  classificação final recusada do caso gamma+gradiente pode
  estar errada (é o motivo da escalação) — o assert cobre o
  portão, não a classificação recusada.
- Testes: 2 novos aprovados (gamma+brilho 80 na primeira
  execução conjunta de 932,87 s; gamma+gradiente recusou
  certo mas o assert final tinha bug — `ready` inexistente
  na classificação recusada — corrigido p/ o portão e
  reexecutado: 1 aprovado em 585,78 s); ruff limpo no
  arquivo alterado. Custo alto registrado: o negativo
  gamma+gradiente paga ~9,8 min de triagens recusando.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  custo da cascata nos negativos (triagem antecipada/
  orçamento por estágio) ou reavaliação de provedores a
  cada mudança documentada das issues monitoradas (incl.
  release do kraken-mount com o bundle ampr-emu-ng v0.5.4).

## 22/12/2026 — orçamento de tempo da cascata (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec` (61 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + páginas/feed): ShadowMountPlus
  segue em `40fea1c` (1.7beta12), #239/#237 sem correção para
  PPSA38500 01.002.002 FW 13.60, #245 sem correção para o alvo;
  kraken-mount avançou `eae1678` → `1a3478c` e publicou a
  **v0.6.1** (22/12: PS4 param.sfo, homebrew /app0, MkPFS,
  ampr-emu-ng 0.5.4) — sem correção do streaming de PPSA38500,
  #130 sem prova para o alvo. Matriz atualizada (v0.6.1) sem
  mudança de notas/portão. Nenhuma evidência capaz de resolver
  a integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (próximo passo registrado: custo da cascata
  nos negativos): `time_budget_s` em
  `backend/unified_session.py` — nenhum estágio novo começa
  após o orçamento estourar (o primeiro sempre roda, para
  nunca devolver vazio); resultado marca `budget_exceeded`,
  `skipped_stages`, `elapsed_s` total e por estágio no
  histórico, com `escalation_pending` em vez de pronto fingido.
  Propagado a `classify_photo`/`evaluate_photo`. Relógio
  injetável (`_clock`) para teste determinístico.
- Resultado (evidência D): relógio falso estourando após o
  `plain` para a cascata antes do `radial`, lista os pulados
  até `joint_local`, zero pronto-errado, controle 674 intacto.
  Hipóteses seguem E.
- Testes: 2 novos + validação de entrada + foto limpa, 4
  aprovados em 0,95 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  orçamento padrão sugerido por classe de foto ou reavaliação
  de provedores a cada mudança documentada das issues
  monitoradas.

## 22/12/2026 — orçamento sugerido por classe de foto (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec` (62 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + clone raso + páginas das
  issues): ShadowMountPlus avançou `40fea1c` → `0de93f6`
  (22/12: só suporte ShellCore p/ FW retail 14.00–14.42),
  #239/#237 abertos sem correção para PPSA38500 01.002.002
  FW 13.60 (#239 segue atribuindo o SIGBUS à camada NSFS do
  sistema, sem mecanismo alternativo p/ PKG instalado), #245
  sem correção para o alvo; kraken-mount segue em `1a3478c`
  (v0.6.1), #130 sem prova para o alvo. Matriz atualizada
  (HEAD novo) sem mudança de notas/portão. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (próximo passo registrado: orçamento
  padrão sugerido por classe de foto): `PHOTO_CLASS_BUDGETS_S`
  + `suggested_time_budget_s` em `backend/unified_session.py`
  — `limpa` 15 s, `termo_unico` 90 s, `gamma_composto` 300 s,
  `combinada` 600 s, `desconhecida` 1200 s, derivados dos
  custos medidos (plain ~0,2 s … negativo gamma+gradiente
  ~586 s até o quádruplo). `time_budget_s` aceita o nome da
  classe, registra `photo_class` no resultado (propagado a
  `evaluate_photo`) e rejeita classe inválida e bool.
- Resultado (evidência D): orçamento por classe sem pronto
  fingido — estourar segue devolvendo `escalation_pending`;
  controle 674 intacto. Hipóteses seguem E.
- Testes: 1 novo + 2 de orçamento de tempo, 3 aprovados em
  1,13 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  aplicar a classe sugerida no arnês da cascata (medir se
  algum cenário estoura a própria classe) ou reavaliação de
  provedores a cada mudança documentada das issues
  monitoradas.

## 22/12/2026 — auditoria de orçamento por classe (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (63 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + página da issue #239):
  ShadowMountPlus segue em `0de93f6` (1.7beta12), #239 sem
  mudança (SIGBUS atribuído à camada NSFS do sistema, sem
  mecanismo alternativo p/ PKG instalado), #237/#245 sem
  correção para PPSA38500 01.002.002 FW 13.60; kraken-mount
  segue em `1a3478c` (v0.6.1), #130 sem prova para o alvo.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (próximo passo registrado: aplicar a classe
  sugerida no arnês): `audit_photo_class_budgets` em
  `backend/unified_session.py` — recebe cenários
  `(nome, classe, resultado)`, valida que o resultado rodou com
  a classe declarada e separa `over_budget` (elapsed passou do
  orçamento porque o estágio em curso é caro; o orçamento só
  barra começar estágio novo) de `budget_exceeded` (estágios
  pulados), com folga por cenário, violações e cenário mais
  apertado p/ recalibrar `PHOTO_CLASS_BUDGETS_S` com medição.
- Resultado (evidência D): limpo e balanço de branco rodados
  com `time_budget_s="limpa"` cabem nos 15 s da classe,
  aceitando em plain/radial sem pular estágio; estouro
  sintético de 700 s na classe `combinada` (600 s) é marcado
  como violação com folga −100 s sem confundir com
  `budget_exceeded`. Controle 674 intacto; hipóteses seguem E.
- Testes: 2 novos + 3 de orçamento/classe, 5 aprovados em
  3,49 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  auditar as classes caras (`termo_unico`/`gamma_composto`)
  com cenários reais do arnês ou reavaliação de provedores a
  cada mudança documentada das issues monitoradas.

## 22/12/2026 — auditoria das classes caras (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (64 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote`): ShadowMountPlus segue em
  `0de93f6` (1.7beta12), #239/#237/#245 sem correção para
  PPSA38500 01.002.002 FW 13.60; kraken-mount segue em
  `1a3478c` (v0.6.1), #130 sem prova para o alvo. Matriz
  inalterada. Nenhuma evidência capaz de resolver a integração
  nativa; A–F inalterados, `native_ready=false`. GitHub CLI sem
  login: push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (próximo passo registrado: auditar as classes
  caras com cenários reais): novo teste
  `test_photo_class_budget_audit_expensive_classes` roda sombra
  0,5 e dobra com `time_budget_s="termo_unico"` (90 s) e
  dobra+gamma 0,65 com `"gamma_composto"` (300 s), auditando os
  três com `audit_photo_class_budgets`.
- Resultado (evidência D): os três cabem na própria classe
  (`all_within_class`, folga > 0, sem estágio pulado), aceitando
  em `shadow`/`wrinkle`/`wrinkle_gamma` sem WRONG; controle 674
  intacto. Hipóteses seguem E. Custo da auditoria completa
  (3 testes `budget_audit`): 172,5 s — caro p/ suíte rápida,
  registrado como medição, não como gate leve.
- Testes: 3 aprovados (`-k budget_audit`) em 172,51 s.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela, marcar
  os testes caros de auditoria p/ execução seletiva ou
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 22/12/2026 — teste caro de auditoria marcado slow (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec` (65 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + páginas das issues):
  ShadowMountPlus segue em `0de93f6` (1.7beta12), #239/#237
  sem correção para PPSA38500 01.002.002 FW 13.60 (#239 segue
  atribuindo o SIGBUS à camada NSFS do sistema, sem mecanismo
  alternativo p/ PKG instalado), #245 sem correção para o alvo;
  kraken-mount segue em `1a3478c` (v0.6.1), #130 sem prova para
  o alvo. Matriz inalterada. Nenhuma evidência capaz de resolver
  a integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (próximo passo registrado: marcar os testes
  caros de auditoria p/ execução seletiva): novo `pytest.ini`
  registra o marcador `slow` com `--strict-markers` (typo de
  marcador vira erro de coleta) e
  `test_photo_class_budget_audit_expensive_classes` ganha
  `@pytest.mark.slow`. Sem filtro o teste segue na suíte
  completa; suíte rápida usa `-m "not slow"` e só a auditoria
  cara roda com `-m slow`. Teste rápido novo protege a marca.
  `docs/UNIFIED_SESSION.md` e backlog atualizados.
- Resultado (evidência D): coleta seletiva conferida — `-m slow`
  coleta 1 teste do arquivo (26 deselecionados), `-m "not slow"`
  coleta 26 (1 deselecionado) e a coleta completa (713 testes)
  passa com `--strict-markers`. Controle 674 intacto;
  hipóteses seguem E.
- Testes: 5 rápidos aprovados em 2,71 s (auditoria limpa,
  overrun, marca slow, validação, foto limpa); ruff limpo no
  arquivo alterado. O teste `slow` em si não foi reexecutado
  (medição de 18:53 segue válida; código de auditoria intacto).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 22/12/2026 — guarda de elapsed na auditoria (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec` (66 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote` + log público): ShadowMountPlus
  segue em `0de93f6`, que é a tag `1.7beta13` (merge de hoje;
  desde a beta12 só ShellCore FW 14.00–14.42, perfis DevKit/
  TestKit e traduções — nada para PPSA38500 01.002.002 FW
  13.60); branch `1.8` parada em novembro. #239/#237/#245 sem
  correção para o alvo. kraken-mount segue em `1a3478c`
  (v0.6.1), #130 sem prova para o alvo. Matriz inalterada.
  Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (endurecimento da auditoria de orçamento):
  `audit_photo_class_budgets` aceitava `elapsed_s` negativo ou
  NaN e devolvia `all_within_class=True` — medição inválida
  passava como dentro da classe. Guarda nova exige elapsed
  finito e ≥ 0 (`math.isfinite`), com teste cobrindo
  negativo/NaN/infinito.
- Resultado (evidência D): auditoria recusa medição inválida
  em vez de aprovar; cenários reais seguem cabendo na classe.
  Controle 674 intacto; hipóteses seguem E.
- Testes: 3 aprovados em 2,75 s (auditoria limpa, overrun com
  os novos casos inválidos, marca slow); ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — proveniência do orçamento na auditoria (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (67 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote`): ShadowMountPlus segue em
  `0de93f6` (1.7beta13), kraken-mount em `1a3478c` (v0.6.1);
  #239/#237/#245 e #130 sem correção para PPSA38500 01.002.002
  FW 13.60. Matriz inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (endurecimento da auditoria de orçamento):
  `audit_photo_class_budgets` só conferia o rótulo
  `photo_class` — um resultado rodado com orçamento maior (ou
  sem orçamento registrado) era auditado como medição da
  classe, embora nenhum estágio tenha sido pulado como a
  classe pularia. Agora exige `time_budget_s` finito e igual
  ao orçamento da classe e flags `budget_exceeded`/
  `escalation_pending` bool. Na cascata, `time_budget_s=inf`
  passava no `>= 0` e virava limite infinito registrado;
  agora exige finito (sem limite é `None`).
- Resultado (evidência D): auditoria recusa resultado forjado/
  sem proveniência e orçamento infinito/NaN; cenários reais
  seguem cabendo na classe. Controle 674 intacto; hipóteses
  seguem E.
- Testes: 7 aprovados (`-k "budget or photo_class"`, sem
  `slow`) em 7,31 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — cobertura de classes na auditoria (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec` (68 commits à
  frente na branch local antes deste ciclo, sem sobrescrita).
  Fonte primária (`ls-remote`): ShadowMountPlus segue em
  `0de93f6` (1.7beta13), kraken-mount em `1a3478c` (v0.6.1);
  #239/#237/#245 e #130 sem correção para PPSA38500 01.002.002
  FW 13.60. Matriz inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (honestidade da auditoria de orçamento):
  `all_within_class` só fala das classes medidas, mas o
  resultado não dizia quais eram — auditar só `limpa` podia
  ser lido como validação dos cinco orçamentos. A auditoria
  agora devolve `classes_covered`/`classes_missing` na ordem
  de `PHOTO_CLASS_BUDGETS_S` (vazia: nenhuma coberta, cinco
  faltando).
- Resultado (evidência D): cobertura explícita sem mudar
  vereditos; cenários reais seguem cabendo na classe.
  Controle 674 intacto; hipóteses seguem E.
- Testes: 7 aprovados (`-k "budget or photo_class"`, sem
  `slow`) em 5,61 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — consistência interna na auditoria (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (69 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `0de93f6`
  (1.7beta13), kraken-mount em `1a3478c` (v0.6.1);
  #239/#237/#245 e #130 sem correção para PPSA38500 01.002.002
  FW 13.60. Matriz inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (honestidade da auditoria de orçamento):
  proveniência (classe + orçamento) não bastava — resultado
  contraditório com `budget_exceeded` em 1 s, aceito em
  `joint_local`, sem escalação e sem estágio pulado passava
  como medição dentro da classe, embora a cascata nunca
  produza essa combinação. `_check_audit_consistency` agora
  exige: estouro ⇒ elapsed ≥ orçamento, estágio pulado
  contíguo, nenhum aceito e escalação pendente; aceito ⇒ sem
  escalação; `accepted_stage` dentro da cascata; histórico
  presente é prefixo dos estágios, soma ≤ elapsed total e
  termina aceitando sse há `accepted_stage`; nome de cenário
  duplicado é recusado (contaria a medição duas vezes).
  Campos ausentes seguem aceitos (medição mínima).
- Resultado (evidência D): medição impossível não aprova mais
  orçamento; combinações reais (limpa, estouro com pulados)
  seguem auditáveis. Controle 674 intacto; hipóteses seguem E.
- Testes: 8 aprovados (`-k "budget or photo_class"`, sem
  `slow`) em 5,91 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — proveniência de max_stage na auditoria (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (70 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + clone raso): ShadowMountPlus segue em
  `0de93f6` (1.7beta13); kraken-mount publicou hoje a v0.6.2
  (`1c8b045`: SDK com offsets FW 14.23/14.40/14.42, traduções,
  UI web, self-update) — nada para PPSA38500 01.002.002 FW
  13.60; #239/#237/#245 e #130 sem correção para o alvo.
  Matriz atualizada só na nota de revisão; notas inalteradas.
  Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (honestidade da auditoria de orçamento):
  resultado rodado com `max_stage` truncado (ex.: só
  plain+radial recusando em poucos segundos) passava como
  medição dentro da classe sem nunca tentar os estágios
  caros, e o resultado nem registrava o truncamento. A
  cascata e `evaluate_photo` agora registram `max_stage`; a
  auditoria recusa truncado sem aceitar e sem estourar
  (aceitando, o custo é completo; estourando, já é violação),
  escalação pendente sem estouro na cascata completa, aceite
  antes do último registro do histórico e estágios pulados
  desalinhados do histórico.
- Resultado (evidência D): medição truncada não aprova mais
  orçamento de classe; cenários reais seguem cabendo na
  classe. Controle 674 intacto; hipóteses seguem E.
- Testes: 8 aprovados (`-k "budget or photo_class"`, sem
  `slow`) em 7,95 s + 7 do refino de quadrilátero em 24,47 s;
  ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — sufixo de pulados na auditoria (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (71 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + issues): ShadowMountPlus segue em `0de93f6`
  (1.7beta13), kraken-mount em `1c8b045` (v0.6.2);
  #239/#237/#245 e #130 sem correção para PPSA38500 01.002.002
  FW 13.60. Matriz inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (honestidade da auditoria de orçamento):
  `skipped_stages` só precisava ser trecho contíguo — pulado
  parcial (ex.: radial+shadow) deixava estágios nem rodados
  nem pulados e passava como medição; aceite e histórico
  podiam passar do `max_stage`; histórico curto ou vazio sem
  aceite nem estouro media só parte da cascata. A auditoria
  agora exige pulado como sufixo final dos estágios
  permitidos (sem incluir o plain, que sempre roda), aceite
  e histórico dentro do `max_stage`, histórico completo sem
  aceite/estouro e incompleto estourando.
- Resultado (evidência D): medição parcial/fora dos permitidos
  não aprova mais orçamento; cenários reais seguem cabendo na
  classe. Controle 674 intacto; hipóteses seguem E.
- Testes: 8 aprovados (`-k "budget or photo_class"`, sem
  `slow`) em 7,87 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — escalação e campos do histórico na auditoria (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (72 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + issues): ShadowMountPlus segue em `0de93f6`
  (1.7beta13), kraken-mount em `1c8b045` (v0.6.2);
  #239/#237/#245 e #130 sem correção para PPSA38500 01.002.002
  FW 13.60. Matriz inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (honestidade da auditoria de orçamento):
  escalação pendente sem estouro e sem `max_stage` passava
  (impossível na cascata completa ou truncamento sem aceite
  que não mediu a classe); histórico presente aceitava
  registro sem `elapsed_s`/`accepted` (a cascata sempre grava
  os dois) e estágio começando já no orçamento, que teria
  sido pulado; linha de cenário estourado sem
  `escalation_pending` registrado reportava False. A
  auditoria agora recusa os três e deriva a escalação do
  estouro quando ausente.
- Resultado (evidência D): medição contraditória/incompleta
  não aprova mais orçamento; cenários reais seguem cabendo na
  classe. Controle 674 intacto; hipóteses seguem E.
- Testes: 9 aprovados (`-k "budget or photo_class"`, sem
  `slow`) em 8,02 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — portão estatístico MaskFlags (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec` (73 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `0de93f6`
  (1.7beta13), kraken-mount em `1c8b045` (v0.6.2);
  #239/#237/#245 e #130 sem correção para PPSA38500 01.002.002
  FW 13.60. Matriz inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): slot auxiliar raro inflava a acurácia bruta do
  mapeamento bit→slot — fixture sintética com 96% de linhas sem
  auxiliar e flags constantes (0xC0) dava acurácia 0,99 e
  veredito `mapping_consistent_candidate_for_d` sem sinal
  nenhum. A seleção do mapeamento agora maximiza a acurácia
  balanceada (sensibilidade/especificidade por slot), o
  baseline trivial (classe majoritária) é reportado e
  candidato exige balanceada ≥0,95 e ≥10 linhas de cada
  classe em cada slot; sem isso, `insufficient_slot_support`.
- Resultado (evidência D): falso candidato eliminado;
  mapeamento verdadeiro desbalanceado com suporte segue
  candidato (balanceada 1,0). Controle 674 intacto; hipótese
  segue E, sem elevação automática.
- Testes: 13 aprovados (`tests/test_mask_flags.py`) em 4,31 s;
  ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — identificabilidade MaskFlags (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (74 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + issues): ShadowMountPlus branch 1.7 avançou
  p/ `ce9a851` e #239/#237 constam fechadas — o comentário de
  análise na #239 atribui o SIGBUS à camada NSFS do sistema
  (redirect de arquivo comum fora do PFS), sem correção de
  código nem prova p/ PPSA38500 01.002.002 FW 13.60;
  kraken-mount segue em `1c8b045` (v0.6.2), #245/#130 fechadas
  sem correção p/ o alvo. Matriz atualizada só no registro;
  notas inalteradas. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): bits perfeitamente correlacionados empatavam
  no topo — fixture flags só 0xF0/0x00 (50+50) tinha 24
  permutações perfeitas e veredito `candidate_for_d` com
  `bit_for_slot` arbitrário ([4,5,6,7]). O motor agora conta
  `equivalent_mappings`, reporta `ambiguous_bits_for_slot` e
  empate no topo gera `mapping_consistent_ambiguous`, sem
  candidato.
- Resultado (evidência D): mapeamento não identificável não
  vira mais candidato; mapeamento único verdadeiro segue
  candidato. Controle 674 intacto; hipótese segue E, sem
  elevação automática.
- Testes: 14 aprovados (`tests/test_mask_flags.py`) em 5,33 s;
  ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — pior slot MaskFlags + agregados (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (75 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto; PRs #1/#2 fechados, sem
  issues novas). Fonte primária (`ls-remote` + API): ShadowMountPlus
  avançou 1 commit p/ `34206a5` (só navegação L1/R1 na UI web);
  kraken-mount segue em `1c8b045` (v0.6.2); #239/#237/#245/#130
  fechadas sem correção p/ PPSA38500 01.002.002 FW 13.60.
  Matriz atualizada só no registro; notas inalteradas. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): a média balanceada escondia slot fraco —
  fixture com slots 0–2 perfeitos e slot 3 com balanceada 0,80
  (erra 20% das duas classes) dava bruta e balanceada 0,95 e
  veredito `candidate_for_d`. O motor agora reporta
  `slot_balanced_accuracy`/`min_slot_balanced_accuracy` e
  candidato exige pior slot ≥0,95, senão
  `mapping_consistent_weak_slot`. Contraexemplos deixaram de
  expor chaves das peças (`counterexample_keys` →
  `counterexample_count`), cumprindo a regra de só agregados.
- Resultado (evidência D): mapeamento com slot fraco não vira
  mais candidato; mapeamento único verdadeiro segue candidato.
  Controle 674 intacto; hipótese segue E, sem elevação.
- Testes: 15 aprovados (`tests/test_mask_flags.py`) em 7,37 s;
  ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — rival aprovado MaskFlags (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec` (76 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2); #239/#237/#245/#130
  fechadas sem correção p/ PPSA38500 01.002.002 FW 13.60.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): empate exato não era o único caso não
  identificável — fixture com bits 1/4 discordando em só 4 de
  200 linhas tinha mapeamento verdadeiro perfeito e único no
  topo, mas a troca 1↔4 também passava em todos os portões
  (balanceada 0,99, pior slot 0,98) e o veredito era
  `candidate_for_d`, com a identificação repousando em 4
  linhas. O motor agora conta `passing_mappings` (aprovados
  em bruta/balanceada/pior slot), `ambiguous_bits_for_slot`
  é a união dos aprovados e mais de um aprovado gera
  `mapping_consistent_ambiguous`, sem candidato.
- Resultado (evidência D): rival aprovado não vira mais
  candidato; mapeamento único verdadeiro segue candidato.
  Controle 674 intacto; hipótese segue E, sem elevação.
- Testes: 16 aprovados (`tests/test_mask_flags.py`) em
  9,41 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 23/12/2026 — sentinela zero MaskFlags (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec` (77 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária (`ls-remote`):
  ShadowMountPlus segue em `34206a5`, kraken-mount em `1c8b045`
  (v0.6.2); #239/#237/#245/#130 fechadas sem correção p/
  PPSA38500 01.002.002 FW 13.60. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): campo de hash de 64 bits exportado como 16
  dígitos traz a ausência como `0000000000000000` (ou
  `0x...0`, ou `null` no JSON), mas `_is_zero` só reconhecia
  `0`/vazio/`none`/`null` em texto — o sentinela contava como
  textura presente nos 4 slots auxiliares de toda linha,
  `aux_count` ficava constante e o veredito caía em
  `insufficient_data` mesmo com mapeamento perfeito nos
  dados. `_is_zero` agora aceita qualquer forma só de zeros
  (com/sem `0x`), `None`/`False`/número zero; hash
  `0000000000000001` segue presente.
- Resultado (evidência D): fixture com as cinco formas de
  ausência misturadas e mapeamento verdadeiro perfeito volta
  a `mapping_consistent_candidate_for_d`; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 17 aprovados (`tests/test_mask_flags.py`) em
  22,09 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — chave duplicada sem caixa MaskFlags (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (78 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária (`ls-remote`):
  ShadowMountPlus segue em `34206a5`, kraken-mount em `1c8b045`
  (v0.6.2); #239/#237/#245/#130 fechadas sem correção p/
  PPSA38500 01.002.002 FW 13.60. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): a chave é hash hex, mas a detecção de
  duplicadas era sensível a caixa — a mesma peça exportada
  como `780E8D12` e `780e8d12` (merge de exportações) contava
  como peça nova. Fixture com 15 peças de mapeamento perfeito
  duplicadas em minúsculas inflava linhas (30) e suporte por
  slot (14/16) e gerava `candidate_for_d`; as 15 sozinhas são
  `insufficient_data`. Duplicada agora é detectada com
  `casefold`, sem expor chaves.
- Resultado (evidência D): peça duplicada com caixa diferente
  não vira mais candidato; mapeamento único verdadeiro segue
  candidato. Controle 674 intacto; hipótese segue E, sem
  elevação.
- Testes: 18 aprovados (`tests/test_mask_flags.py`) em
  22,09 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — chave duplicada com 0x MaskFlags (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec` (79 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2); #239/#237/#245/#130
  fechadas sem correção p/ PPSA38500 01.002.002 FW 13.60.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): a detecção de duplicadas sem caixa ainda
  tratava prefixo `0x` e zeros à esquerda como peça nova —
  a mesma peça como `AB00CD`, `0xAB00CD` e `00ab00cd` (merge
  de exportações em formas diferentes) contava 2–3 vezes.
  Fixture com 15 peças de mapeamento perfeito duplicadas com
  `0x` inflava linhas (30) e gerava `candidate_for_d`; as 15
  sozinhas são `insufficient_data`. Duplicada agora é
  detectada pela forma canônica do hash (sem caixa, sem
  `0x`, sem zeros à esquerda), sem colapsar chave não-hex
  (`K01` ≠ `K001`) e sem expor chaves.
- Resultado (evidência D): peça duplicada com `0x`/zeros não
  vira mais candidato; mapeamento único verdadeiro segue
  candidato. Controle 674 intacto; hipótese segue E, sem
  elevação.
- Testes: 19 aprovados (`tests/test_mask_flags.py`) em
  23,05 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — hash agrupado MaskFlags (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (80 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2); #239/#237/#245/#130
  fechadas sem correção p/ PPSA38500 01.002.002 FW 13.60.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): hash agrupado com separadores ainda era
  forma nova — a mesma peça como `AB00CD`, `AB00-CD` e
  `0xAB00_CD` contava 2–3 vezes, e a sentinela zero agrupada
  `0000-0000` contava como presente. Fixture com 15 peças de
  mapeamento perfeito duplicadas hifenizadas inflava linhas
  (30) e gerava `candidate_for_d`; as 15 sozinhas são
  `insufficient_data`. Normalização única `_hex_digits`
  (caixa, `0x`, separadores `-`/`_`/espaço) agora alimenta a
  chave canônica e a sentinela zero, sem colapsar chave
  não-hex (`K-001` ≠ `K001`) e sem expor chaves.
- Resultado (evidência D): peça duplicada agrupada não vira
  mais candidato; zero agrupado é ausência e hash agrupado
  não-zero segue presente. Controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 20 aprovados (`tests/test_mask_flags.py`) em
  39,44 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — hash GUID MaskFlags (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (81 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2); #239/#237/#245 fechadas
  sem correção p/ PPSA38500 01.002.002 FW 13.60 (#130 sem
  mudança no HEAD; API com rate limit nesta checagem).
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): hash com invólucro GUID ainda era forma nova
  — a mesma peça como `AB00CD`, `{AB00-CD}` e `(ab00-cd)`
  contava 2–3 vezes, e a sentinela zero GUID
  `{00000000-0000-...}` contava como presente nos 4 slots.
  Fixture com 15 peças de mapeamento perfeito duplicadas em
  forma GUID inflava linhas (30) e gerava `candidate_for_d`;
  as 15 sozinhas são `insufficient_data`. A normalização
  única `_hex_digits` agora desembrulha `{}`/`()` antes de
  caixa/`0x`/separadores, sem colapsar chave não-hex
  (`{K-001}` ≠ `K001`) e sem expor chaves.
- Resultado (evidência D): peça duplicada em forma GUID não
  vira mais candidato; zero GUID é ausência e hash GUID
  não-zero segue presente. Controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 21 aprovados (`tests/test_mask_flags.py`) em
  39,56 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — hash entre aspas MaskFlags (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (82 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2); #239/#237/#245/#130
  fechadas sem correção p/ PPSA38500 01.002.002 FW 13.60.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): hash entre aspas de exportação ainda era
  forma nova — a mesma peça como `AB00CD`, `"AB00CD"` e
  `'ab00cd'` contava 2–3 vezes, e a sentinela zero entre
  aspas `"00000000"` contava como presente. Fixture com 15
  peças de mapeamento perfeito duplicadas entre aspas
  inflava linhas (30) e gerava `candidate_for_d`; as 15
  sozinhas são `insufficient_data`. A normalização única
  `_hex_digits` agora desembrulha aspas simples/duplas em
  laço (inclusive sobre o invólucro GUID), sem colapsar
  chave não-hex (`"K-001"` ≠ `K001`) e sem expor chaves.
- Resultado (evidência D): peça duplicada entre aspas não
  vira mais candidato; zero entre aspas é ausência e hash
  entre aspas não-zero segue presente. Controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 22 aprovados (`tests/test_mask_flags.py`) em
  57,12 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff além da quebra de linha final, revertida).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — hash em forma de log MaskFlags (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (83 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2); #239/#237/#245/#130
  fechadas sem correção p/ PPSA38500 01.002.002 FW 13.60.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): hash em forma de log/hex-dump ainda era forma
  nova — a mesma peça como `AB00CD`, `[AB00CD]`, `<ab00cd>`,
  `AB:00:CD`, `AB00.CD00` e entre aspas curvas contava várias
  vezes, e a sentinela zero `[00000000]`/`00:00:00:00` contava
  como presente. Fixture com 15 peças de mapeamento perfeito
  duplicadas nessas formas inflava linhas (30) e gerava
  `candidate_for_d`; as 15 sozinhas são `insufficient_data`.
  A normalização única `_hex_digits` agora desembrulha
  `[]`/`<>`/aspas curvas e remove separadores `:`/`.`, sem
  colapsar chave não-hex (`[K:001]` ≠ `K001`) e sem expor
  chaves.
- Resultado (evidência D): peça duplicada em forma de log não
  vira mais candidato; zero em forma de log é ausência e hash
  não-zero segue presente. Controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 23 aprovados (`tests/test_mask_flags.py`) em
  50,36 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — hash com tabulação/fullwidth MaskFlags (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec` (84 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2); API do GitHub com rate
  limit nesta checagem, issues #239/#237/#245/#130 sem
  reverificação por API — HEADs inalterados, nenhuma correção
  documentada nova. Matriz inalterada. Nenhuma evidência capaz
  de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): hash copiado de planilha/documento ainda era
  forma nova — a mesma peça como `AB00CD`, `AB<TAB>00CD`,
  com espaço não separável e em dígitos fullwidth
  (`ＡＢ００ＣＤ`) contava várias vezes, e a sentinela zero com
  tabulação contava como presente. Fixture com 15 peças de
  mapeamento perfeito duplicadas nessas formas inflava linhas
  (30) e gerava `candidate_for_d`; as 15 sozinhas são
  `insufficient_data`. A normalização única `_hex_digits`
  agora aplica NFKC e remove qualquer whitespace interno, sem
  colapsar chave não-hex (`K<TAB>001` ≠ `K001`) e sem expor
  chaves.
- Resultado (evidência D): peça duplicada com
  tabulação/NBSP/fullwidth não vira mais candidato; zero
  nessas formas é ausência e hash não-zero segue presente.
  Controle 674 intacto; hipótese segue E, sem elevação.
- Testes: 24 aprovados (`tests/test_mask_flags.py`) em
  58,88 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — hash com caracteres invisíveis MaskFlags (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec` (85 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2); #239/#237/#245/#130
  fechadas sem correção p/ PPSA38500 01.002.002 FW 13.60.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): hash copiado com caracteres invisíveis ainda
  era forma nova — a mesma peça com BOM, zero-width ou hífen
  suave contava várias vezes, e a sentinela zero invisível
  contava como presente. Fixture com 15 peças de mapeamento
  perfeito duplicadas nessas formas inflava linhas (30) e
  gerava `candidate_for_d`; as 15 sozinhas são
  `insufficient_data`. A normalização única `_hex_digits`
  agora remove invisíveis, sem colapsar chave não-hex e sem
  expor chaves.
- Resultado (evidência D): peça duplicada com invisíveis não
  vira mais candidato; zero invisível é ausência e hash
  não-zero segue presente. Controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 25 aprovados (`tests/test_mask_flags.py`) em
  65,53 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — coluna MaskFlags hex com valores só de dígitos (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (86 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2); #239/#237/#245/#130
  fechadas sem correção p/ PPSA38500 01.002.002 FW 13.60.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): coluna MaskFlags exportada em hex era lida
  célula a célula — `"F2"`/`"A0"` como hex, mas `"10"`/`"42"`
  (só dígitos) como decimal, deslocando os bits. Fixture de
  48 linhas com mapeamento perfeito bits 4–7 → slots 0–3
  saía `simple_bit_slot_mapping_falsified` (acurácia 0,78).
  A base agora é da coluna: se algum valor veio em forma hex
  (letra ou `0x`), os só com dígitos da mesma exportação são
  hex; coluna só decimal e valor isolado seguem decimais
  (`"192"` = 0xC0). `parse_flags` também recusa bool.
- Resultado (evidência D): a fixture perfeita volta a
  `mapping_consistent_candidate_for_d` com bits [4,5,6,7];
  controle 674 intacto; hipótese segue E, sem elevação.
- Testes: 26 aprovados (`tests/test_mask_flags.py`) em
  67,94 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — ingestão da exportação real MaskFlags (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec` (87 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2) — HEADs inalterados,
  nenhuma correção documentada nova para #239/#237/#245/#130.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): a ingestão só aceitava o formato canônico
  inventado aqui. Medido: CSV com BOM do Windows, CSV do
  Excel pt-BR (delimitador `;`) e cabeçalhos
  `Key,MaskFlags,MaskTextures` morriam com `KeyError`, e
  JSON com BOM devolvia **zero linhas em silêncio** — a
  exportação real do titular nem rodaria. `load_rows` agora
  remove BOM, normaliza colunas por alias
  (`key`/`id`, `maskflags`, `masktextures`), detecta o
  delimitador (`;`/tab/`,`) pelo cabeçalho, aceita texturas
  separadas por `;`/`|`/`,` e JSON com invólucro
  `rows`/`data`/`items`; coluna ausente/duplicada e linha
  com colunas a mais/a menos viram `MaskFlagsError`
  nomeado, sem expor dados.
- Resultado (evidência D): as quatro formas de exportação da
  mesma fixture sintética de mapeamento perfeito carregam
  idênticas e geram `candidate_for_d`; entradas inválidas
  recusam com erro nomeado. Controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 27 aprovados (`tests/test_mask_flags.py`) em
  74,17 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 24/12/2026 — escala da tabela real MaskFlags (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec` (88 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2) — HEADs inalterados,
  nenhuma correção documentada nova para #239/#237/#245/#130.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): medido que `correlate` sobre 11.171 linhas
  sintéticas (o tamanho da tabela do titular) **estourava
  120 s** — as fixtures dos testes têm dezenas de linhas e
  nunca expuseram isso; o motor não rodaria a exportação real
  em tempo útil. Causas: varredura das linhas dentro das
  1.680 permutações bit→slot e `aux_present`/`_is_zero`
  recalculados a cada acesso (perfil: 165 mil acessos em
  3.000 linhas). Correção sem mudar semântica: tabela de
  contingência bit×slot numa passagem (mesmos inteiros →
  mesmas acurácias, empates e veredito), presença cacheada
  por linha e caminho rápido p/ hash hex puro em `_is_zero`.
- Resultado (evidência D): as mesmas 11.171 linhas correlacionam
  em **1,13 s** com veredito e bits idênticos
  (`candidate_for_d` na fixture perfeita, bits [4,5,6,7],
  0 contraexemplos); nenhum portão afrouxado. Controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 28 aprovados (`tests/test_mask_flags.py`, novo teste
  de escala com orçamento de 10 s) em 1,58 s — a suíte inteira
  caiu de 74 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível — agora roda em
  ~1 s; sem ela, reavaliação de provedores a cada mudança
  documentada das issues monitoradas.

## 25/12/2026 — colunas por slot + flags binárias/float MaskFlags (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (89 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `1c8b045` (v0.6.2) — HEADs inalterados,
  nenhuma correção documentada nova para #239/#237/#245/#130.
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): três formas plausíveis da exportação ainda
  quebravam a ingestão — uma coluna por slot
  (`MaskTexture0`…`MaskTexture4`) morria como
  "`mask_textures` ausente", flags em binário
  (`0b11110010`) caíam no caminho hex (têm "b") e viravam
  número gigante fora de 0–255, e float de planilha
  (`242.0`, JSON ou CSV) era recusado. Agora as três
  carregam a mesma tabela (JSON com `mask_textures` por
  slot `{"0":…,"4":…}` também); slot faltando, as duas
  formas juntas e float não-inteiro recusam com
  `MaskFlagsError` nomeado, sem afrouxar portões.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 29 aprovados (`tests/test_mask_flags.py`) em
  0,88 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 25/12/2026 — NDJSON, JSON indexado e vírgula decimal MaskFlags (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec` (90 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount (quer3q) em `1c8b045` (v0.6.2) — HEADs
  inalterados, nenhuma correção documentada nova para
  #239/#237/#245/#130. Matriz inalterada. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): três formas plausíveis da exportação ainda
  quebravam — NDJSON (um objeto por linha, dump em streaming)
  morria com `JSONDecodeError` cru, JSON indexado pela chave
  (`{"780E8D12": {...}}`) e objeto único eram recusados, e o
  float pt-BR com vírgula decimal (`242,0` no CSV `;`) era
  flag inválida. Agora as três carregam a mesma tabela;
  chave interna divergente do índice, linha NDJSON quebrada
  (erro nomeado com nº da linha, sem expor conteúdo) e
  vírgula não-inteira recusam com `MaskFlagsError`.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 30 aprovados (`tests/test_mask_flags.py`) em
  0,73 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 25/12/2026 — codificação e cabeçalhos pt-BR MaskFlags (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (91 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount (quer3q) em `1c8b045` (v0.6.2) — HEADs
  inalterados, nenhuma correção documentada nova para
  #239/#237/#245/#130. Matriz inalterada. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): a exportação do Excel pt-BR ainda quebrava
  antes da validação — UTF-16 ("texto Unicode") e cp1252 com
  cabeçalho acentuado morriam com `UnicodeDecodeError` cru
  (CLI abria UTF-8), `Peça;MaskFlagsHex;Máscaras` e aliases
  `hash`/`flags_hex`/`texturas` eram "colunas ausentes",
  JSON `{"records": [...]}` com slots `slot0`…`slot4` era
  recusado e célula de texturas separada por espaço ou `/`
  virava 1 textura só. Agora `decode_export` (UTF-16/BOM,
  UTF-8, fallback cp1252) + aliases sem acento + slots
  nomeados + separador espaço/`/` (só com exatamente 5)
  carregam a mesma tabela; slot duplicado/desconhecido e
  célula sem 5 hashes recusam com `MaskFlagsError`.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 31 aprovados (`tests/test_mask_flags.py`) em
  0,77 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 25/12/2026 — pandas orient columns/split MaskFlags (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (92 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + página do commit/issue): ShadowMountPlus
  segue em `34206a5`; kraken-mount avançou p/ `fdebfd8`
  (25/12, sem release nova — v0.6.2 segue a última): merge de
  fakelibs de backport, bits de execução e erro de instalação
  offline, sem correção do streaming de texturas da #130 nem
  p/ PPSA38500 01.002.002 FW 13.60. Matriz atualizada só com
  essa revisão; notas inalteradas. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): pandas `to_json(orient="columns")` (coluna
  por fora, índice por dentro) era lido como dump indexado
  pela chave — "key" virava peça — e `orient="split"`
  (`columns`/`index`/`data`) morria no erro genérico. Agora
  as duas carregam a mesma tabela, inclusive com colunas por
  slot no orient columns; índices divergentes entre colunas,
  coluna duplicada no split e linha de largura diferente das
  colunas recusam com `MaskFlagsError` nomeado, sem afrouxar
  portões.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 32 aprovados (`tests/test_mask_flags.py`) em
  0,79 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 25/12/2026 — pandas orient index MaskFlags (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (93 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `fdebfd8` (v0.6.2 segue a última) — HEADs
  inalterados desde o ciclo 06:53, nenhuma correção
  documentada nova para #239/#237/#245/#130. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): pandas `to_json(orient="index")`
  (`{"0": {key, ...}, ...}`) era recusado como dump indexado
  pela chave com divergência — o índice de fora é o número
  da linha, não a peça. Agora índice inteiro com campo de
  chave interno carrega a mesma tabela, ordenado pela linha
  (inclusive índice filtrado/fora de ordem); índice não
  inteiro divergindo do campo interno segue recusado como
  ambíguo, sem afrouxar portões.
- Resultado (evidência D): a forma nova da fixture sintética
  de mapeamento perfeito carrega idêntica e gera
  `candidate_for_d`; controle 674 intacto; hipótese segue E,
  sem elevação.
- Testes: 33 aprovados (`tests/test_mask_flags.py`) em
  0,78 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 25/12/2026 — célula-lista e CSV pipe MaskFlags (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (94 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + log): ShadowMountPlus segue em `34206a5`;
  kraken-mount publicou v0.6.3 (`6e3fac2`, 25/12) — só bump
  de versão sobre o `fdebfd8` já avaliado no ciclo 06:53,
  sem correção do streaming de texturas da #130 nem p/
  PPSA38500 01.002.002 FW 13.60. Matriz atualizada só com
  essa revisão; notas inalteradas. Nenhuma evidência capaz
  de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): célula de texturas como lista — pandas
  `to_csv` de coluna-lista grava `['0', ..., 'PRINT']` e
  JSON aninhado grava `["0", ..., "PRINT"]` — carregava
  hashes corrompidos (`["0"`, `"PRINT"]`) em silêncio:
  presença certa, identidade errada, pior que recusar. CSV
  delimitado por `|` era recusado como linha de largura
  errada. Agora a célula-lista é parseada (JSON ou literal
  Python, 5 valores simples; ilegível/aninhada recusa com
  `MaskFlagsError` nomeado) e `|` entra nos delimitadores
  candidatos, sem afrouxar portões.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 34 aprovados (`tests/test_mask_flags.py`) em
  0,80 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 25/12/2026 — exportação posicional MaskFlags (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec` (95 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 10:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): exportação posicional sem nomes de coluna —
  pandas `header=False` no CSV e `orient="values"` no JSON
  — era recusada ("colunas ausentes" / "lista de objetos
  esperada"). Agora as duas carregam a mesma tabela na
  ordem documentada (key, mask_flags, mask_textures ou os
  5 slots separados = 7 valores); o delimitador do CSV sem
  cabeçalho é o que produz largura uniforme 3/7 com flags
  e 5 texturas válidas (contar separadores escolheria o
  ";" das texturas), e largura ambígua/inconsistente ou
  flags inválidas recusam com `MaskFlagsError` nomeado,
  sem afrouxar portões.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 35 aprovados (`tests/test_mask_flags.py`) em
  0,82 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 25/12/2026 — sentinelas de valor faltante MaskFlags (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (96 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 14:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): ausência como valor faltante da ferramenta
  — NaN do pandas `to_json`, `<NA>`/`NaT`, `#N/A`/`N/A` do
  Excel, `undefined` — contava como textura presente nos
  4 slots (`aux_count` constante 4) e derrubava um
  mapeamento perfeito p/ `insufficient_data`, em silêncio.
  Agora são ausência (nenhuma é hash hex, sem colisão com
  textura real) e chave faltante recusa com erro nomeado
  em vez de virar a peça fantasma "nan", sem afrouxar
  portões.
- Resultado (evidência D): a forma nova da fixture
  sintética de mapeamento perfeito carrega idêntica e gera
  `candidate_for_d`; controle 674 intacto; hipótese segue
  E, sem elevação.
- Testes: 36 aprovados (`tests/test_mask_flags.py`) em
  0,76 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 25/12/2026 — preâmbulo/cabeçalho repetido/índice MaskFlags (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (97 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API de issues): ShadowMountPlus segue em
  `34206a5`, kraken-mount em `6e3fac2` (v0.6.3) — HEADs
  inalterados desde o ciclo 16:53; #239/#237/#245/#130 seguem
  fechadas sem correção documentada p/ PPSA38500 01.002.002
  FW 13.60. Matriz inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): preâmbulo de ferramenta antes do cabeçalho
  (comentários `#`/`//` e a diretiva `sep=;` do Excel)
  derrubava a exportação inteira como "sem cabeçalho
  reconhecido"; cabeçalho repetido de exportações
  concatenadas era lido como dado e saía no erro enganoso
  "fora de 0-255: 578" (`mask_flags` como hex); posicional
  com coluna de índice do pandas (`header=False`,
  `index=True`, 4/8 colunas) era recusado. Agora os três
  carregam a mesma tabela: comentário só é preâmbulo se há
  cabeçalho depois (linha `#` posicional não some calada),
  cabeçalho repetido idêntico é pulado e índice só é
  descartado se for sequência exata 0..n-1 ou 1..n, sem
  afrouxar portões.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 37 aprovados (`tests/test_mask_flags.py`) em
  0,86 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 25/12/2026 — exportação .xlsx MaskFlags (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec` (98 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 18:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): exportação nativa do Excel/LibreOffice em
  `.xlsx` — o caminho mais provável do titular — caía no
  decode cp1252 do ZIP binário e morria com erro obscuro.
  Agora `load_rows` detecta o ZIP e lê a 1ª planilha só com
  stdlib (`zipfile` + XML: sharedStrings, inlineStr, célula
  número, valor em cache de fórmula; guarda de 64 MB
  descompactados), convertendo p/ CSV e reusando o caminho
  validado (cabeçalho ou posicional), sem afrouxar portões.
  `.xls` antigo e ZIP que não é planilha recusam com erro
  nomeado.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 38 aprovados (`tests/test_mask_flags.py`) em
  1,22 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — exportação .ods MaskFlags (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (99 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 22:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. Push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): exportação nativa do LibreOffice Calc em
  `.ods` — o formato padrão dele — caía no erro "não é um
  .xlsx", mesmo com o `.xlsx` do mesmo programa carregando
  desde o ciclo 22:53. Agora `load_rows` despacha o ZIP pelo
  conteúdo e lê a 1ª tabela com dados só com stdlib
  (`content.xml`: célula float pelo valor canônico, não pelo
  texto formatado pt-BR "242,00"; repetições vazias enormes
  do Calc ignoradas; guarda de 64 MB), convertendo p/ CSV e
  reusando o caminho validado, sem afrouxar portões. `.odt`
  e ZIP que não é planilha recusam com erro nomeado.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 39 aprovados (`tests/test_mask_flags.py`) em
  1,14 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — aba de capa antes dos dados MaskFlags (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec` (100 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 00:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): pasta `.xlsx`/`.ods` com aba/tabela de capa
  ("Leia-me") antes dos dados — arranjo comum de pasta real
  — derrubava a exportação inteira como "sem cabeçalho
  reconhecido", porque só a 1ª aba/tabela era lida. Agora
  todas as abas/tabelas de topo viram candidatas e a que
  contém a tabela MaskFlags é escolhida pelo caminho
  validado (cabeçalho reconhecido antes de posicional);
  duas tabelas válidas diferentes recusam como ambíguas em
  vez de escolher uma calada, sem afrouxar portões.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito (capa de texto/vazia +
  dados com cabeçalho ou posicional, nos dois formatos)
  carregam idênticas e geram `candidate_for_d`; controle
  674 intacto; hipótese segue E, sem elevação.
- Testes: 40 aprovados (`tests/test_mask_flags.py`) em
  0,96 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — aba oculta com rascunho MaskFlags (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (101 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 02:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): rascunho/auxiliar em aba oculta — arranjo
  comum de pasta real — com outra tabela válida derrubava a
  exportação inteira como ambígua, mesmo com os dados na aba
  visível. Agora aba `hidden`/`veryHidden` (.xlsx) e tabela
  `table:display="false"` (.ods) não competem com a visível
  e só entram se nenhuma visível carregar; duas visíveis
  válidas seguem recusando como ambíguas, sem afrouxar
  portões.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito (rascunho válido oculto +
  dados visíveis nos dois formatos, e só a oculta carregável)
  carregam idênticas e geram `candidate_for_d`; controle
  674 intacto; hipótese segue E, sem elevação.
- Testes: 41 aprovados (`tests/test_mask_flags.py`) em
  1,19 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — título antes do cabeçalho MaskFlags (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (102 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 04:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): título/banner antes do cabeçalho na mesma
  aba ou no CSV ("Tabela MaskFlags — exportado em...",
  linha de fonte, linha em branco) — arranjo comum de
  pasta real — derrubava a exportação inteira, porque só a
  1ª linha era tentada como cabeçalho. Agora o cabeçalho
  (≥2 colunas reconhecidas; após preâmbulo precisa incluir
  `mask_flags`, p/ linha posicional nunca ser confundida
  com ele) é localizado nos três formatos, sem afrouxar
  portões; cabeçalho incompleto após título segue
  recusando nomeado.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito (banner+título no CSV,
  título/fonte/branco em `.xlsx` e `.ods`) carregam
  idênticas e geram `candidate_for_d`; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 42 aprovados (`tests/test_mask_flags.py`) em
  1,11 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — rodapé total/nota após os dados MaskFlags (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (103 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 06:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): rodapé após os dados — linha de total da
  Tabela do Excel ("Total geral" + contagem) e nota/fonte
  numa célula só — arranjo comum de pasta real — derrubava
  a exportação inteira. Agora só o bloco final inequívoco
  é descartado (rótulo de total sem as 5 texturas, ou
  célula única de nota com espaço/dois-pontos; hash
  sozinho não é nota), nos três formatos; linha igual no
  meio segue recusando e peça chamada "Total" com as 5
  texturas segue dado, sem afrouxar portões.
- Resultado (evidência D): as formas novas da fixture
  sintética de mapeamento perfeito (total + nota no CSV,
  `.xlsx` e `.ods`) carregam idênticas e geram
  `candidate_for_d`; controle 674 intacto; hipótese segue
  E, sem elevação.
- Testes: 43 aprovados (`tests/test_mask_flags.py`) em
  1,29 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — hash com marcador de texto do Excel (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (104 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 08:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): hash preservado como texto pelo Excel
  (`'AB00CD`, `="AB00CD"` — formas de segurar zero à
  esquerda/forma científica no CSV) carregava com
  identidade corrompida em silêncio: a mesma peça contava
  como nova (15 duplicadas viravam `candidate_for_d`) e a
  sentinela `="00000000"` contava como presente nos 4
  slots. Agora o marcador é desembrulhado só em hash hex,
  sem colapsar chave não-hex (`'K-001` ≠ `K001`), sem
  afrouxar portões.
- Resultado (evidência D): as formas novas da fixture
  sintética são detectadas como duplicadas e a sentinela
  com marcador é ausência; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 44 aprovados (`tests/test_mask_flags.py`) em
  1,14 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — campo duplicado com o mesmo nome (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec` (105 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 10:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): campo duplicado com o mesmo nome carregava
  com o último valor em silêncio — o `DictReader` colapsava
  `key,key`/`mask_flags` repetido/`mask_texture_0` repetido
  e o `json.loads` fazia o mesmo com chave repetida no
  objeto (inclusive a mesma peça duas vezes no dump
  indexado, apagando a primeira), trocando identidade/
  flags/textura sem aviso, enquanto a coluna alias
  duplicada (`key,chave`) já recusava. Agora a forma
  ambígua recusa nomeada nos dois formatos (CSV/.xlsx/.ods
  pelo caminho CSV; JSON/NDJSON por `object_pairs_hook`,
  sem expor o nome da chave); coluna desconhecida repetida
  (`obs,obs`) segue tolerada, sem afrouxar portões.
- Resultado (evidência D): as 7 formas ambíguas da fixture
  sintética recusam e a tolerada carrega idêntica; controle
  674 intacto; hipótese segue E, sem elevação.
- Testes: 45 aprovados (`tests/test_mask_flags.py`) em
  1,43 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — slots numerados de 1 a 5 (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec` (106 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 12:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): slots numerados de 1 a 5 — forma de
  ferramenta/UI que não usa a numeração 0-4 do arquivo —
  recusavam a exportação inteira ("MaskTexture1"…
  "MaskTexture5" como incompleto, dict `{"1": …, "5": …}`/
  `slot1`…`slot5` como chave desconhecida). Agora o conjunto
  completo 1-5 desloca p/ 0-4 nos dois formatos; parcial
  1-4 e misto 0-5 seguem recusando nomeados, sem afrouxar
  portões.
- Resultado (evidência D): as três formas 1-based da fixture
  sintética de mapeamento perfeito carregam idênticas e
  geram `candidate_for_d`; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 46 aprovados (`tests/test_mask_flags.py`) em
  1,19 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — hash com prefixo de cor/log (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (107 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 14:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): hash com prefixo de cor/log (`#AB00CD`,
  inclusive entre aspas) contava como peça nova — 15 peças
  duplicadas viravam `candidate_for_d` — e a sentinela
  `#00000000` contava como presente nos 4 slots. Agora o
  prefixo é removido só em hash hex, sem colapsar chave
  não-hex (`#K-001` ≠ `K001`), sem afrouxar portões.
- Resultado (evidência D): as duas formas da fixture
  sintética são detectadas como duplicadas e a sentinela
  com prefixo é ausência; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 47 aprovados (`tests/test_mask_flags.py`) em
  1,18 s; ruff limpo nos arquivos alterados;
  `docs/MASK_FLAGS_CORRELATION.md` regenerado pelo módulo
  (sem diff).
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — hash com marcação Markdown (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (108 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 16:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): hash copiado de documento/issue em Markdown
  (`` `AB00CD` ``, `**AB00CD**`, `~~AB00CD~~`) contava como
  peça nova — 15 peças duplicadas viravam
  `candidate_for_d` — e a sentinela `` `00000000` `` contava
  como presente nos 4 slots. Agora a marcação pareada é
  desembrulhada só em hash hex, sem colapsar chave não-hex
  (`` `K-001` `` ≠ `K001`), sem afrouxar portões.
- Resultado (evidência D): as quatro formas da fixture
  sintética são detectadas como duplicadas e a sentinela
  com marcação é ausência; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 48 aprovados (`tests/test_mask_flags.py`) em
  1,21 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — notação hex de ferramenta/assembly (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec` (109 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 18:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): notação hex de ferramenta/assembly
  (`$AB00CD`, `&HAB00CD`, `AB00CDh`) contava como peça
  nova — 15 peças duplicadas viravam `candidate_for_d` —,
  a sentinela `$00000000` contava como presente nos 4
  slots e flags na mesma notação (`$F2`/`&HF2`/`F2h`)
  recusavam a exportação inteira. Agora as três formas
  normalizam só em hash hex, sem colapsar chave não-hex
  (`$K-001`/`K001h` ≠ `K001`), sem afrouxar portões.
- Resultado (evidência D): as três formas da fixture
  sintética são detectadas como duplicadas, a sentinela
  na notação é ausência e as flags leem hex; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 49 aprovados (`tests/test_mask_flags.py`) em
  1,20 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 26/12/2026 — travessão tipográfico no hash (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec` (110 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 20:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): travessão tipográfico de documento
  (`AB00–CD`, `AB00—CD`, `AB00−CD` — o autocorretor troca o
  hífen de agrupamento ao copiar de documento/issue)
  contava como peça nova — 15 peças duplicadas viravam
  `candidate_for_d` — e a sentinela `0000–0000` contava
  como presente nos 4 slots. Agora os travessões Unicode
  (U+2010–U+2015, U+2212, U+FE58, U+FE63) são separador de
  agrupamento só em hash hex, sem colapsar chave não-hex
  (`K–001` ≠ `K001`), sem afrouxar portões.
- Resultado (evidência D): as quatro formas da fixture
  sintética são detectadas como duplicadas e a sentinela
  com travessão é ausência; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 50 aprovados (`tests/test_mask_flags.py`) em
  1,53 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 27/12/2026 — tabela Markdown na ingestão MaskFlags (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (111 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 22:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): tabela Markdown copiada de documento/issue
  caía no caminho CSV por `|` e a exportação inteira morria
  com `MaskFlags inválido: '---'` (a separadora virava linha
  de dados). Agora cabeçalho reconhecido (≥2 colunas,
  incluindo mask_flags) + separadora da mesma largura
  converte p/ o caminho CSV validado: alinhamento
  `:---:`/`---:`, `\|` escapado como conteúdo da célula de
  texturas, título antes da tabela, colunas por slot sem
  pipes externos e tabelas concatenadas (cabeçalho +
  separadora repetidos). Separadora de largura diferente
  não é Markdown e segue recusando; linha de dados com
  largura errada e texto fora da tabela recusam nomeados,
  sem descartar conteúdo calado e sem afrouxar portões.
- Resultado (evidência D): a fixture Markdown carrega as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 51 aprovados (`tests/test_mask_flags.py`) em
  1,51 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 27/12/2026 — tabela HTML na ingestão MaskFlags (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec` (112 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 00:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): tabela HTML (cópia de ferramenta web,
  `pandas.to_html`, Excel "salvar como página") caía no
  caminho CSV e a exportação inteira morria como "sem
  cabeçalho reconhecido". Agora cada `<table>` vira CSV só
  com o texto das células (entidades decodificadas, `<br>`
  como separador `;` das texturas, script/style ignorados)
  e passa pelo caminho validado: coluna de índice do
  pandas e thead/tbody carregam, tabela oculta
  (`display:none`/`hidden`) é rascunho e só entra se
  nenhuma visível carregar, duas visíveis válidas
  diferentes recusam como ambíguas e sem cabeçalho
  reconhecido recusa nomeado, sem afrouxar portões.
- Resultado (evidência D): a fixture HTML carrega as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 52 aprovados (`tests/test_mask_flags.py`) em
  1,11 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 27/12/2026 — exportação XML na ingestão MaskFlags (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (113 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + API pública): ShadowMountPlus segue em
  `34206a5`, kraken-mount em `6e3fac2` (v0.6.3) — HEADs
  inalterados desde o ciclo 02:53; issues #239/#237/#245 e
  kraken-mount #130 seguem fechadas, sem atualização desde
  23/12, 23/12, 20/12 e 29/11, nenhuma correção documentada
  nova. Matriz inalterada. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): exportação XML (`pandas.to_xml`,
  `<records><record>` de ferramenta, Excel "salvar como
  XML"/SpreadsheetML) caía no caminho CSV e a exportação
  inteira morria como "sem cabeçalho reconhecido". Agora
  registro XML vira dict p/ o caminho validado: campo como
  elemento ou atributo, `mask_textures` como lista de itens
  ou dict de slots, colunas por slot e índice do pandas
  tolerado; SpreadsheetML vira CSV por aba (capa "Leia-me"
  pulada pela escolha de aba validada, `ss:Index` respeitado)
  — o `<Table>` da planilha não é mais confundido com tabela
  HTML. Campo repetido, `DOCTYPE` com entidade, XML quebrado
  e XML sem registros recusam nomeados; hash posicional
  entre `<>` segue CSV, sem afrouxar portões.
- Resultado (evidência D): as formas XML carregam as mesmas
  linhas da forma CSV equivalente; controle 674 intacto;
  hipótese segue E, sem elevação.
- Testes: 53 aprovados (`tests/test_mask_flags.py`) em
  1,31 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 27/12/2026 — exportação YAML na ingestão MaskFlags (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (114 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `6e3fac2` (v0.6.3) — HEADs inalterados
  desde o ciclo 04:53, nenhuma correção documentada nova
  para #239/#237/#245/#130. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): exportação YAML (dump de ferramenta/config)
  caía no caminho CSV e a exportação inteira morria como
  "sem cabeçalho reconhecido". Agora subconjunto estrito
  (lista/mapa em bloco e flow, comentários, `---`, aspas)
  vira a mesma estrutura do JSON e passa pelo caminho
  validado: embrulho `records:`, dump indexado pela chave,
  slots por nome e sequência no nível da chave carregam;
  detecção só com nome de coluna conhecido na posição de
  campo (CSV nunca vira YAML). Campo duplicado, âncora/
  alias/tag/bloco literal, tabulação e flow não fechado
  recusam nomeados, sem afrouxar portões.
- Resultado (evidência D): as formas YAML carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 54 aprovados (`tests/test_mask_flags.py`) em
  1,32 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 27/12/2026 — exportação TOML na ingestão MaskFlags (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (115 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + páginas das issues): ShadowMountPlus segue em
  `34206a5`, kraken-mount em `6e3fac2` (v0.6.3) — HEADs
  inalterados desde o ciclo 06:53; issues #239/#237/#245 e
  kraken-mount #130 sem correção documentada nova. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): exportação TOML (dump de ferramenta/config)
  caía no caminho JSON (`[[records]]` começa com `[`) e a
  exportação inteira morria como "JSON/NDJSON inválido na
  linha 1". Agora `tomllib` (stdlib) vira a mesma estrutura
  do JSON e passa pelo caminho validado: `[[records]]`,
  dump indexado pela chave (`[AB00CD]`), embrulho com inline
  tables, `[records.chave]` com slots por nome e registro
  único no topo carregam; detecção só com nome de coluna
  conhecido em posição de campo TOML (CSV/YAML/INI sem aspas
  nunca viram TOML). Campo duplicado, array não fechado e
  valor sem aspas recusam nomeados, sem afrouxar portões.
- Resultado (evidência D): as formas TOML carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 55 aprovados (`tests/test_mask_flags.py`) em
  1,25 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 27/12/2026 — exportação INI na ingestão MaskFlags (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (116 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + feed de commits + páginas das issues):
  ShadowMountPlus segue em `34206a5`; kraken-mount avançou p/
  v0.6.4 (`4552ff0`, 27/12) — limites de tempo nas chamadas ao
  instalador, portas web fechadas em rest mode, IDs de título
  PS4 e tradução polonesa da UI, sem correção do streaming de
  texturas da #130 nem p/ PPSA38500 01.002.002 FW 13.60;
  issues #239/#237/#245 e kraken-mount #130 fechadas, sem
  correção documentada nova. Matriz atualizada só com a nota de
  revisão; notas/evidências inalteradas. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): exportação INI (dump de ferramenta/config, uma
  seção `[chave]` por peça, valores sem aspas) caía no caminho
  JSON e a exportação inteira morria como "JSON/NDJSON inválido
  na linha 1". Agora `configparser` (stdlib, sem interpolação,
  estrito) vira a mesma estrutura do JSON indexado e passa pelo
  caminho validado: seção por peça, flags numéricas com
  texturas sem aspas (denunciava TOML pelo dígito), seções
  numeradas `[record_N]` com a chave dentro, slots por nome,
  registro único `[record]` e valores entre aspas carregam;
  detecção só com seção simples seguida de campo conhecido
  (`[[records]]` e posicional nunca viram INI). Seção/campo
  duplicado, `[DEFAULT]`, chave interna divergente e campo sem
  valor recusam nomeados, sem vazar a chave na mensagem e sem
  afrouxar portões.
- Resultado (evidência D): as formas INI carregam as mesmas
  linhas da forma CSV equivalente; controle 674 intacto;
  hipótese segue E, sem elevação.
- Testes: 56 aprovados (`tests/test_mask_flags.py`) em 1,88 s;
  ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 27/12/2026 — exportação SQL na ingestão MaskFlags (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec` (117 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + páginas das issues): ShadowMountPlus segue em
  `34206a5`, kraken-mount em `4552ff0` (v0.6.4) — HEADs
  inalterados desde o ciclo 10:53; issues #239/#237/#245 e
  kraken-mount #130 sem correção documentada nova. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump SQL (sqlite `.dump`, mysqldump,
  exportação de ferramenta) caía no caminho CSV e morria
  como "Sem linhas na exportação". Agora INSERT/REPLACE
  vira dict p/ o caminho validado: lista de colunas,
  ordem do CREATE TABLE (coluna chamada `key` não é
  constraint), posicional 3/7, `SET` do MySQL, slots por
  nome e moldura de dump (PRAGMA/transação/LOCK/comentários
  condicionais) carregam; só valores literais. Coluna
  duplicada, largura errada, INSERT…SELECT, valor não
  literal, instrução estranha e cláusula que mudaria o
  valor gravado (ON DUPLICATE KEY UPDATE / DO UPDATE)
  recusam nomeados, sem vazar a chave e sem afrouxar
  portões.
- Resultado (evidência D): as formas SQL carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 57 aprovados (`tests/test_mask_flags.py`) em
  1,79 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; sem ela,
  reavaliação de provedores a cada mudança documentada das
  issues monitoradas.

## 27/12/2026 — engenharia semanal (consolidação)
- Regressão completa da suíte rápida (`-m "not slow"`): 736
  aprovados, 7 falhas, 8 ignorados, 7 erros em 3h11 nesta VM.
  Triagem: falhas/erros de ambiente pré-existentes da main
  (fonte ausente, sem `dist/`, fixture de caminho absoluto em
  test_api/test_shadowmount); deriva de fixture do portão de
  saturação (0,091 × 0,10 após a inversão da linha azure)
  recalibrada e aprovada; 2 testes do multi-start joint-local
  pendentes de diagnóstico isolado (minutos por classificação).
- Consolidação: 14 ISC004 do ruff corrigidos por parentesização
  (sem mudança de semântica), ruff limpo em backend/tests/scripts;
  nenhum módulo órfão e nenhuma dependência nova na semana;
  STATUS/CHANGELOG/NEXT_STEPS atualizados e relatório em
  `docs/MUSE_WEEKLY_REPORT.md`. Gargalo de desempenho é a própria
  suíte (varreduras de minutos) — marcar como `slow` é o próximo
  passo de higiene.
- Hipótese segue E, evidência D, `native_ready=false`; GitHub sem
  login, push/PR seguem bloqueados. Próxima implementação:
  correlação real das 11.171 peças quando a exportação local
  estiver acessível; diagnóstico dos 2 testes joint-local.

- Diagnóstico dos 2 testes joint-local (reexecução isolada,
  40min44): semente larga de periferia correta e aceita, mas
  gamma estimado 0,607 contra 0,5 ± 0,1; semente de canto
  correta, mas `chosen_accepted` False. Deriva determinística
  pós-inversão da linha azure; correção no próximo ciclo sem
  afrouxar portões/tolerância.

## 27/12/2026 — banco SQLite binário na ingestão MaskFlags (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec` (120 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária (`ls-remote`):
  ShadowMountPlus segue em `34206a5`, kraken-mount em `4552ff0`
  (v0.6.4) — HEADs inalterados desde o ciclo 12:53; issues
  #239/#237/#245 e kraken-mount #130 sem correção documentada
  nova. Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): banco SQLite binário (.db/.sqlite da
  ferramenta) caía no decode cp1252 e morria com
  UnicodeDecodeError cru. Agora é desserializado em memória
  (nada gravado) e só tabelas reais são lidas — view
  executaria a consulta gravada, tabela virtual invocaria o
  módulo dela. Colunas reconhecidas vencem posicional 3/7,
  slots por nome e BLOB de texto carregam; duas tabelas
  válidas diferentes recusam ambíguas, sem tabela MaskFlags
  e banco corrompido recusam nomeados sem vazar a chave.
- Resultado (evidência D): as formas SQLite carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 58 aprovados (`tests/test_mask_flags.py`) em
  3,01 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 27/12/2026 — arquivo dBase .dbf na ingestão MaskFlags (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (121 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus segue em `34206a5`,
  kraken-mount em `4552ff0` (v0.6.4) — HEADs inalterados
  desde o ciclo 14:53; issues #239/#237/#245 e kraken-mount
  #130 sem correção documentada nova. Matriz inalterada.
  Nenhuma evidência capaz de resolver a integração nativa;
  A–F inalterados, `native_ready=false`. GitHub CLI sem
  login: push/PR seguem bloqueados até M2 conectar o GitHub
  e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): arquivo dBase (.dbf de ferramenta antiga/GIS)
  caía no decode cp1252 e morria sem carregar. Agora a
  estrutura é validada (versão, cabeçalho, largura de
  registro) e os campos viram dict p/ o caminho validado:
  nome truncado em 10 (`MASK_TEXTU`), flags em texto,
  numéricas (N) e binárias (I), slots por nome e posicional
  3/7 carregam; registro excluído logicamente (`*`) é
  pulado, memo/binário (M/G/P) vira vazio e recusa na
  validação se for coluna necessária. Sem colunas
  reconhecidas, truncado e largura divergente recusam
  nomeados, sem vazar a chave e sem afrouxar portões.
- Resultado (evidência D): as formas .dbf carregam as mesmas
  linhas da forma CSV equivalente; controle 674 intacto;
  hipótese segue E, sem elevação.
- Testes: 59 aprovados (`tests/test_mask_flags.py`) em
  2,96 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 27/12/2026 — literal Python na ingestão MaskFlags (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (122 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote` + página de commits): ShadowMountPlus avançou
  de `34206a5` p/ `98c5248` (fakelib por jogo/modo padrão,
  aliases de sandbox em hotplug USB, fontes do sistema
  read-only, ícones externos, diagnóstico de crash — nada
  p/ streaming de textura nem PPSA38500 01.002.002 FW 13.60);
  kraken-mount segue em `4552ff0` (v0.6.4); issues
  #239/#237/#245 e kraken-mount #130 sem correção documentada
  nova. Matriz atualizada só com a nota de revisão, sem
  mudança de nota. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump `repr()` de console/ferramenta Python
  (`[{'key': 'AB00CD', 'mask_flags': 'F2', ...}]`) caía no
  caminho JSON e morria como "JSON/NDJSON inválido na
  linha 1". Agora um parser literal estrito (AST, nada é
  executado) converte p/ a mesma estrutura do JSON — lista
  de dicts, indexado pela chave, `{"records": [...]}`, slots
  por nome, tuplas posicionais 3/7 e tupla única — e passa
  pelo caminho validado. Campo duplicado (o `literal_eval`
  ficaria com o último em silêncio), nome solto, chamada/
  operação e largura errada recusam nomeados, sem vazar a
  chave e sem afrouxar portões.
- Resultado (evidência D): as formas de literal Python
  carregam as mesmas linhas da forma CSV equivalente;
  controle 674 intacto; hipótese segue E, sem elevação.
- Testes: 60 aprovados (`tests/test_mask_flags.py`) em
  1,33 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 27/12/2026 — tabela Lua na ingestão MaskFlags (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec` (123 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus (fork PS5-Exploits) segue em
  `98c5248`, kraken-mount em `4552ff0` (v0.6.4) — HEADs
  inalterados desde o ciclo 18:53; issues #239/#237/#245 e
  kraken-mount #130 sem correção documentada nova. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): tabela Lua de ferramenta de jogo/mod
  (`return { {key = 'AB00CD', mask_flags = 'F2', ...} }`)
  caía no caminho CSV e morria como "sem cabeçalho
  reconhecido". Agora um parser estrito (nada é executado)
  converte p/ a mesma estrutura do JSON — lista de tabelas,
  indexado pela chave, `records = {...}`, slots por nome,
  tabela única e posicionais 3/7 — e passa pelo caminho
  validado. Campo duplicado (Lua ficaria com o último em
  silêncio), nome solto, chamada, concatenação `..` e
  largura errada recusam nomeados, sem vazar a chave e sem
  afrouxar portões.
- Resultado (evidência D): as formas Lua carregam as mesmas
  linhas da forma CSV equivalente; controle 674 intacto;
  hipótese segue E, sem elevação.
- Testes: 61 aprovados (`tests/test_mask_flags.py`) em
  1,32 s; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 27/12/2026 — objeto JS/JSON5 na ingestão MaskFlags (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec` (124 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus (fork PS5-Exploits) segue em
  `98c5248`, kraken-mount em `4552ff0` (v0.6.4) — HEADs
  inalterados desde o ciclo 20:53; issues #239/#237/#245 e
  kraken-mount #130 sem correção documentada nova. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): objeto JS/JSON5 de ferramenta web/console
  (`[{key: 'AB00CD', mask_flags: 'F2', ...},]`, `const
  records = [...]`) caía no caminho JSON e morria como
  "JSON/NDJSON inválido na linha 1". Agora um parser estrito
  (nada é executado) converte p/ a mesma estrutura do JSON —
  lista de objetos, indexado pela chave, `{records: [...]}`,
  slots por nome, objeto único e posicionais 3/7, com
  comentários, vírgula final e atribuição
  (`const`/`export default`/`module.exports`) — e passa pelo
  caminho validado. Campo duplicado (JS ficaria com o último
  em silêncio), nome solto, chamada, spread, template
  interpolado e largura errada recusam nomeados, sem vazar a
  chave e sem afrouxar portões.
- Resultado (evidência D): as formas JS/JSON5 carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 62 aprovados (`tests/test_mask_flags.py`) em
  1,36 s; subconjunto relacionado (mask/docs/matrix/variant/
  preset) com 117 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — array PHP na ingestão MaskFlags (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (125 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus (fork PS5-Exploits) segue em
  `98c5248`, kraken-mount em `4552ff0` (v0.6.4) — HEADs
  inalterados desde o ciclo 22:53; issues #239/#237/#245 e
  kraken-mount #130 sem correção documentada nova. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump PHP de ferramenta web — var_export
  (`array ('key' => 'AB00CD', ...)`), `<?php return [...]`,
  `$records = [...]` e print_r (`Array ( [key] => AB00CD
  ... )`) — caía no caminho CSV e morria como "sem cabeçalho
  reconhecido". Agora parsers estritos (nada é executado)
  convertem p/ a mesma estrutura do JSON — lista de arrays,
  indexado pela chave, `['records' => [...]]`, slots por
  nome, array único e posicionais 3/7 — e passam pelo
  caminho validado. Campo duplicado (PHP ficaria com o
  último em silêncio, inclusive após coerção de chave
  numérica em string p/ int), variável, chamada,
  interpolação em aspas duplas, concatenação `.` e largura
  errada recusam nomeados, sem vazar a chave e sem afrouxar
  portões.
- Resultado (evidência D): as formas PHP carregam as mesmas
  linhas da forma CSV equivalente; controle 674 intacto;
  hipótese segue E, sem elevação.
- Testes: 63 aprovados (`tests/test_mask_flags.py`) em
  1,41 s; subconjunto relacionado (mask/docs/matrix/variant/
  preset) com 118 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — hash Ruby na ingestão MaskFlags (ciclo 02:53)
- Sincronização: `origin/main` segue em `ffa5eec` (126 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus (fork PS5-Exploits) segue em
  `98c5248`, kraken-mount em `4552ff0` (v0.6.4) — HEADs
  inalterados desde o ciclo 00:53; issues #239/#237/#245 e
  kraken-mount #130 sem correção documentada nova. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Ruby de ferramenta — inspect
  (`[{:key => 'AB00CD', ...}]`), rocket com chave string,
  sintaxe nova com `%w[...]`/`%i[...]`/`nil` e atribuição —
  caía no caminho PHP/JS e morria nomeado ("Array PHP
  inválido"/"Objeto JS/JSON5 inválido"). Agora um parser
  estrito (nada é executado) converte p/ a mesma estrutura
  do JSON — lista de hashes, indexado pela chave,
  `{records: [...]}`, slots por nome, hash único e
  posicionais 3/7 — e passa pelo caminho validado; rocket
  em lista de hashes só chega ao Ruby como fallback quando
  o PHP recusa. Campo duplicado (Ruby ficaria com o último
  em silêncio, inclusive símbolo vs string da mesma
  coluna), interpolação `#{}`, chamada, constante e
  largura errada recusam nomeados, sem vazar a chave e sem
  afrouxar portões.
- Resultado (evidência D): as formas Ruby carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 64 aprovados (`tests/test_mask_flags.py`) em
  1,40 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 119 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — dump Perl na ingestão MaskFlags (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (127 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus (fork PS5-Exploits) segue em
  `98c5248`, kraken-mount em `4552ff0` (v0.6.4) — HEADs
  inalterados desde o ciclo 02:53; issues #239/#237/#245 e
  kraken-mount #130 sem correção documentada nova. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Perl de ferramenta — Data::Dumper
  (`$VAR1 = [{ 'key' => 'AB00CD', ... }];`), `my $records`,
  chave bareword, `qw(...)` achatado em `[...]`, `undef` e
  `bless({...}, 'Classe')` desembrulhado — caía no caminho
  Ruby e morria como "nome/expressão não suportada". Agora
  um parser estrito (nada é executado) converte p/ a mesma
  estrutura do JSON — lista de hashes, indexado pela chave,
  `{records => [...]}`, slots por nome, hash único e
  posicionais 3/7 — e passa pelo caminho validado, sem
  roubar o `$records = [['key' => ...]]` do PHP. Campo
  duplicado (Perl ficaria com o último em silêncio),
  variável como valor, chamada, interpolação em aspas
  duplas, concatenação `.` e largura errada recusam
  nomeados, sem vazar a chave e sem afrouxar portões.
- Resultado (evidência D): as formas Perl carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 65 aprovados (`tests/test_mask_flags.py`) em
  1,39 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 110 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — hashtable PowerShell na ingestão MaskFlags (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (128 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus (fork PS5-Exploits) segue em
  `98c5248`, kraken-mount em `4552ff0` (v0.6.4) — HEADs
  inalterados desde o ciclo 04:53; issues #239/#237/#245 e
  kraken-mount #130 sem correção documentada nova. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump PowerShell de ferramenta Windows —
  `@(@{key='AB00CD'; ...})`, `$records = @(...)`,
  `[PSCustomObject]@{...}` com quebra de linha e `$null`,
  `[ordered]@{...}` indexado, `@{records=@(...)}` com slots
  e posicional `@(@('AB00CD','F2',@(...)))` — caía no TOML/
  Ruby e morria nomeado. Agora um parser estrito (nada é
  executado) converte p/ a mesma estrutura do JSON e passa
  pelo caminho validado, sem roubar `$records = [[...]]` do
  PHP nem `$VAR1 =` do Perl. Campo duplicado inclusive
  mudando a caixa (hashtable do PowerShell é
  case-insensitive e perderia um campo), variável, comando,
  método, interpolação `$` em aspas duplas, concatenação
  `+` e largura errada recusam nomeados, sem vazar a chave
  e sem afrouxar portões.
- Resultado (evidência D): as formas PowerShell carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 66 aprovados (`tests/test_mask_flags.py`) em
  1,55 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 111 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — initializer C# na ingestão MaskFlags (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (129 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto). Fonte primária
  (`ls-remote`): ShadowMountPlus (fork PS5-Exploits) segue em
  `98c5248`, kraken-mount em `4552ff0` (v0.6.4) — HEADs
  inalterados desde o ciclo 06:53; issues #239/#237/#245 e
  kraken-mount #130 sem correção documentada nova. Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump C# de ferramenta .NET —
  `new[] { new { key = "AB00CD", ... } }`,
  `var records = new List<...> { new Record { ... } }`,
  Dictionary indexado (`["chave"] =` e `{ chave, valor }`),
  `new { records = ... }` com slots e posicional
  `new object[] {...}` — caía no TOML e morria nomeado.
  Agora um parser estrito (nada é executado) converte p/ a
  mesma estrutura do JSON e passa pelo caminho validado,
  com string verbatim `@"..."`, char, sufixo numérico e
  comentários. Campo duplicado, variável, interpolação
  `$"..."`, concatenação `+`, construtor com argumento e
  largura errada recusam nomeados, sem vazar a chave e sem
  afrouxar portões.
- Resultado (evidência D): as formas C# carregam as mesmas
  linhas da forma CSV equivalente; controle 674 intacto;
  hipótese segue E, sem elevação.
- Testes: 67 aprovados (`tests/test_mask_flags.py`) em
  3,03 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 122 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — dump Java na ingestão MaskFlags (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec` (130 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária: ShadowMountPlus (fork PS5-Exploits) segue em
  `98c5248`, drakmor em `34206a5` (23/12) e kraken-mount em
  `4552ff0` (v0.6.4) — HEADs inalterados; issues
  #239/#237/#245 e kraken-mount #130 fechadas sem correção
  documentada nova (updated_at de 20–23/12 e 29/11). Matriz
  inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Java de ferramenta JVM —
  `List.of(Map.of(...))`, `new ArrayList<>(...)` tipado,
  `Map.ofEntries(Map.entry(...))` indexado com slots,
  `Map.of("records", ...)`, `new String[][]{{...}}` e
  record posicional — caía no CSV ("sem linhas") ou no C#
  (construtor recusado). Agora um parser estrito (nada é
  executado) converte p/ a mesma estrutura do JSON e passa
  pelo caminho validado, sem roubar o initializer C#
  (`new Record { ... }` segue C#). Campo duplicado,
  variável, método, concatenação `+`, `Map.of` ímpar e
  largura errada recusam nomeados, sem vazar a chave e sem
  afrouxar portões.
- Resultado (evidência D): as formas Java carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 68 aprovados (`tests/test_mask_flags.py`) em
  1,48 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 113 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — dump Go na ingestão MaskFlags (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (131 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + clone raso): ShadowMountPlus segue
  em `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits);
  kraken-mount avançou 2 commits desde a v0.6.4
  (`4552ff0` → `eb07d39`, sem release nova) — serialização
  de chamadas ao SDK/kernel entre threads e registradores
  r8–r10 marcados como destruídos pelo nanosleep do lock;
  correções internas de concorrência, sem correção
  documentada do streaming da #130 nem p/ o alvo.
  Issues #239/#237/#245 e kraken-mount #130 sem correção
  documentada nova. Matriz ganhou a nota da revisão;
  notas/evidências inalteradas. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR
  seguem bloqueados até M2 conectar o GitHub e selecionar
  o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Go de ferramenta (`fmt %#v`) —
  `[]main.Record{{Key: ...}}`, `map[string]Record{...}`
  indexado com slots, `records := []map[string]any{...}`,
  `{"records": ...}`, struct único e `[][]string`
  posicional — caía no JS/CSV/JSON e morria nomeado.
  Agora um parser estrito (nada é executado) converte p/ a
  mesma estrutura do JSON e passa pelo caminho validado,
  com string raw, rune, comentários e ponteiro `&Tipo{...}`.
  Campo duplicado, variável, chamada, concatenação,
  mistura com/sem chave e largura errada recusam nomeados,
  sem vazar a chave e sem afrouxar portões.
- Resultado (evidência D): as formas Go carregam as mesmas
  linhas da forma CSV equivalente; controle 674 intacto;
  hipótese segue E, sem elevação.
- Testes: 69 aprovados (`tests/test_mask_flags.py`) em
  3,24 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 114 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — dump Rust na ingestão MaskFlags (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (132 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote`): ShadowMountPlus segue em
  `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `eb07d39` (sem release nova desde a
  v0.6.4) — HEADs inalterados desde o ciclo 16:53; issues
  #239/#237/#245 e kraken-mount #130 sem correção
  documentada nova. Matriz inalterada. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR
  seguem bloqueados até M2 conectar o GitHub e selecionar
  o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Rust de ferramenta (Debug `{:#?}`) —
  `vec![Record { ... }]`, `[Record { ... }]`,
  `{"chave": Record { ... }}` indexado com slots,
  `HashMap::from([...])` com `Some(...)`, struct embrulho
  `Export { records: vec![...] }`, `const` com raw string e
  tupla/tuple struct posicional — caía no CSV/JS e morria
  nomeado. Agora um parser estrito (nada é executado)
  converte p/ a mesma estrutura do JSON e passa pelo
  caminho validado, com sufixo numérico (`0xC0u8`), repetição
  `vec![valor; N]` e comentários aninhados. Campo duplicado,
  shorthand/variável, concatenação, método, struct update
  `..` e largura errada recusam nomeados, sem vazar a chave
  e sem afrouxar portões.
- Resultado (evidência D): as formas Rust carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 70 aprovados (`tests/test_mask_flags.py`) em
  1,59 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 115 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — initializer list C++ na ingestão MaskFlags (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec` (133 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote`): ShadowMountPlus segue em
  `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `eb07d39` (sem release nova desde a
  v0.6.4) — HEADs inalterados desde o ciclo 18:53; issues
  #239/#237/#245 e kraken-mount #130 sem correção
  documentada nova. Matriz inalterada. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR
  seguem bloqueados até M2 conectar o GitHub e selecionar
  o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump C++ de ferramenta nativa —
  `std::vector<Record> records = {{...}}` não só morria:
  caía no CSV posicional e **carregava com identidade
  trocada em silêncio** (a chave virava o texto da
  declaração). Agora um parser estrito (nada é executado)
  converte p/ a mesma estrutura do JSON e passa pelo
  caminho validado — designated initializer, array C,
  mapa indexado (designated e posicional sem chave),
  `#include`/`using namespace`, octal/binário/sufixo,
  raw string, `nullptr`/`std::nullopt`, `std::array` com
  literal adjacente e cast, struct embrulho. Campo
  duplicado, variável, concatenação com `+`, chamada,
  designated misturado com posicional e largura errada
  recusam nomeados, sem vazar a chave e sem afrouxar
  portões. Detecção posicionada depois de Lua/C#/Java/Go/
  Rust (formas vizinhas seguem nos parsers próprios;
  `{{.key =` designated não é mais reivindicado pelo Lua).
- Resultado (evidência D): as formas C++ carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 71 aprovados (`tests/test_mask_flags.py`);
  subconjunto relacionado (mask/docs/matrix/variant/
  preset) com 116 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 28/12/2026 — dump Kotlin na ingestão MaskFlags (ciclo 22:53)
- Sincronização: `origin/main` segue em `ffa5eec` (134 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote`): ShadowMountPlus segue em
  `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `eb07d39` (sem release nova desde a
  v0.6.4) — HEADs inalterados desde o ciclo 20:53; issues
  #239/#237/#245 e kraken-mount #130 sem correção
  documentada nova. Matriz inalterada. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR
  seguem bloqueados até M2 conectar o GitHub e selecionar
  o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Kotlin de ferramenta JVM —
  `listOf(mapOf("key" to ...))`, data class nomeada
  `Record(key = ..., maskFlags = ...)`, mapa indexado com
  slots, `arrayOf` posicional, embrulho `records` com
  `Pair`, string raw, binário e comentários aninhados —
  caía no CSV e morria nomeado. Agora um parser estrito
  (nada é executado) converte p/ a mesma estrutura do
  JSON e passa pelo caminho validado. Campo duplicado,
  variável, template `${...}`, concatenação, nomeado
  misturado com posicional e largura errada recusam
  nomeados, sem vazar a chave e sem afrouxar portões.
- Resultado (evidência D): as formas Kotlin carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 72 aprovados (`tests/test_mask_flags.py`);
  subconjunto relacionado (mask/docs/matrix/variant/
  preset) com 117 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — dump Swift na ingestão MaskFlags (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (135 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote`): ShadowMountPlus segue em
  `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `eb07d39` (sem release nova desde a
  v0.6.4) — HEADs inalterados desde o ciclo 22:53; issues
  #239/#237/#245 e kraken-mount #130 sem correção
  documentada nova. Matriz inalterada. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR
  seguem bloqueados até M2 conectar o GitHub e selecionar
  o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Swift de ferramenta macOS/iOS —
  dicionário `["key": ...]`, struct rotulada
  `Record(key: ..., maskFlags: ...)`, mapa indexado com
  slots, tupla posicional sob `let`, embrulho `records`,
  tupla rotulada, `Dictionary(uniqueKeysWithValues:)`,
  string raw `#"..."#`, octal e slots por índice inteiro —
  caía no JSON/JS e morria nomeado. Agora um parser estrito
  (nada é executado) converte p/ a mesma estrutura do
  JSON e passa pelo caminho validado; vizinhos JS
  (`let records = [{key: ...}]`), Python e Kotlin seguem
  nos parsers próprios. Campo duplicado, variável,
  interpolação `\(...)`, concatenação, rotulado misturado
  com posicional e largura errada recusam nomeados, sem
  vazar a chave e sem afrouxar portões.
- Resultado (evidência D): as formas Swift carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 73 aprovados (`tests/test_mask_flags.py`) em
  1,51 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 128 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — dump Dart na ingestão MaskFlags (ciclo 04:53)
- Sincronização: `origin/main` segue em `ffa5eec` (136 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + issues): ShadowMountPlus segue em
  `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `eb07d39` (sem release nova desde a
  v0.6.4) — HEADs inalterados desde o ciclo 00:53; issues
  #239/#237/#245 e kraken-mount #130 sem correção
  documentada nova. Matriz inalterada. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR
  seguem bloqueados até M2 conectar o GitHub e selecionar
  o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Dart de ferramenta Flutter/Dart —
  `const records = <Map<String, Object?>>[...]`, record
  nomeado `(key: '...', maskFlags: ...)`, construtor com
  tipo declarado, indexado com slots, `records`,
  `Map.fromEntries`/`MapEntry`, string raw+adjacente,
  chave símbolo `#key`, conjunto de texturas e record
  posicional sob `final` — caía no JS/Swift/C++ e morria
  nomeado. Agora um parser estrito (nada é executado)
  converte p/ a mesma estrutura do JSON e passa pelo
  caminho validado; vizinhos JS (chave sem aspas), Swift
  (aspas duplas), Python e Kotlin seguem nos parsers
  próprios. Campo duplicado, variável, interpolação
  `$x`/`${...}`, spread, collection if/for, concatenação,
  nomeado misturado com posicional e largura errada
  recusam nomeados, sem vazar a chave e sem afrouxar
  portões.
- Resultado (evidência D): as formas Dart carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 74 aprovados (`tests/test_mask_flags.py`) em
  1,84 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 119 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — dump Scala na ingestão MaskFlags (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (137 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + API de issues): ShadowMountPlus segue
  em `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `eb07d39` (sem release nova desde a
  v0.6.4) — HEADs inalterados desde o ciclo 04:53; issues
  #239/#237/#245 e kraken-mount #130 seguem fechadas, sem
  correção documentada nova (últimas atualizações em
  23/12, 23/12, 20/12 e 29/11). Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Scala de ferramenta JVM/Scala —
  `val records = List(Map("key" -> ...))`, case class
  nomeada em `Vector(Record(...))`, indexado com slots
  sob tipo anotado, `Tuple3` posicional, embrulho
  `records`, chave símbolo `'key`, cons `:: Nil` e
  `Some`/binário — caía no CSV/TOML e morria nomeado.
  Agora um parser estrito (nada é executado) converte
  p/ a mesma estrutura do JSON e passa pelo caminho
  validado; vizinhos Kotlin (`listOf`) e Java
  (`List.of/Map.of`, inclusive `var records = Map.of`)
  seguem nos parsers próprios — o detector Scala
  inicialmente roubava esse último e foi corrigido
  exigindo `(`/`[` após a coleção. Campo duplicado,
  variável, interpolação `s"...${...}"`, concatenação,
  spread `_*`, nomeado misturado com posicional e
  largura errada recusam nomeados, sem vazar a chave
  e sem afrouxar portões.
- Resultado (evidência D): as formas Scala carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 75 aprovados (`tests/test_mask_flags.py`) em
  1,69 s; subconjunto relacionado (mask/docs/matrix/
  variant/preset) com 120 aprovados; ruff limpo nos
  arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — dump Elixir na ingestão MaskFlags (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (138 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + API de issues): ShadowMountPlus segue
  em `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `eb07d39` (sem release nova desde a
  v0.6.4) — HEADs inalterados desde o ciclo 06:53; issues
  #239/#237/#245 e kraken-mount #130 seguem fechadas, sem
  correção documentada nova (últimas atualizações em
  23/12, 23/12, 20/12 e 29/11). Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): dump Elixir de ferramenta BEAM/Elixir —
  `records = [%{key: ...}]`, par `"key" => valor`, struct
  `%Record{...}`, keyword list, tupla posicional, embrulho
  `records` com sigil `~w`, indexado com slots sob binário
  e chave átomo — caía no JS/Ruby e morria nomeado. Agora
  um parser estrito (nada é executado) converte p/ a mesma
  estrutura do JSON e passa pelo caminho validado; vizinhos
  Ruby (hash sem `%{}`) e JS seguem nos parsers próprios.
  Campo duplicado, variável, update de mapa, interpolação,
  concatenação, keyword misturado com posicional e largura
  errada recusam nomeados, sem vazar a chave e sem afrouxar
  portões.
- Resultado (evidência D): as formas Elixir carregam as
  mesmas linhas da forma CSV equivalente; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 76 aprovados (`tests/test_mask_flags.py`) em
  3,00 s; subconjunto relacionado (mask/docs/matrix/preset)
  com 109 aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — fuzz de truncamento/mutação na ingestão MaskFlags (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (139 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + API de issues): ShadowMountPlus segue
  em `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `eb07d39` (sem release nova desde a
  v0.6.4) — HEADs inalterados desde o ciclo 08:53; issues
  #239/#237/#245 e kraken-mount #130 seguem fechadas, sem
  correção documentada nova. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): em vez de outro formato, auditoria por fuzz
  da ingestão existente — truncamento em toda posição de
  amostras de 23 formatos e ~138 mil mutações semeadas.
  Achados reais: dump truncado vazava `IndexError` cru em
  Lua/JS/PHP/Ruby/Perl/PowerShell/C#/Java/Go/Rust/C++/Swift/
  Elixir (o `_peek` devolve `""` no EOF e `"" in "\"'"` é
  True em Python, caindo no parser de string sem caractere;
  C# `_braces` indexava sem guarda); octal legado Go
  `0362` e `08` vazavam `ValueError` cru do `int(, 0)`;
  separador Rust `24_` idem, e `042` (decimal válido em
  Rust) também. Correções na raiz: dispatch por tupla nos
  10 sites, guardas de EOF no `_braces`, octal Go pelo
  valor com recusa nomeada de 8/9, separador Rust validado
  e zero à esquerda Rust como decimal.
- Resultado (evidência D): truncamento de qualquer formato
  recusa nomeado (`MaskFlagsError`), nunca crash; fuzz de
  mutação pós-correção com 0 crashes; controle 674 intacto;
  hipótese segue E, sem elevação.
- Testes: 77 aprovados (`tests/test_mask_flags.py`) em
  1,85 s, incluindo regressão de truncamento em 12 formatos;
  subconjunto relacionado (mask/docs/matrix/preset) com 110
  aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — limites de profundidade/tamanho na ingestão MaskFlags (ciclo 12:53)
- Sincronização: `origin/main` segue em `ffa5eec` (140 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote`): ShadowMountPlus segue em `34206a5`
  (drakmor) / `98c5248` (fork PS5-Exploits) e kraken-mount em
  `eb07d39` (sem release nova desde a v0.6.4) — HEADs
  inalterados desde o ciclo 10:53; API de issues com rate
  limit neste ciclo, sem HEAD novo que indique correção das
  #239/#237/#245/#130. Matriz inalterada. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): auditoria de limites após o fuzz de
  truncamento — aninhamento com milhares de `[`/`{` vazava
  `RecursionError` cru nos parsers Lua/JS/Python/TOML e
  inteiro com 6000 dígitos vazava o `ValueError` do limite
  de conversão do Python (JSON) e da formatação do erro de
  faixa em `parse_flags` (`0xFFF...` gigante). Correção na
  raiz: `load_rows` vira wrapper que converte
  `RecursionError` e o `ValueError` de conversão em recusa
  nomeada cobrindo todos os formatos; mensagens de
  `parse_flags` truncam valor gigante e resumem inteiro
  fora de faixa por bits, sem vazar a chave.
- Resultado (evidência D): profundidade/tamanho extremos
  recusam nomeados (`MaskFlagsError` curta), nunca crash;
  controle 674 intacto; hipótese segue E, sem elevação.
- Testes: 78 aprovados (`tests/test_mask_flags.py`) em
  1,89 s; subconjunto relacionado (mask/docs/matrix/preset/
  variant) com 133 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — bytes ilegíveis na ingestão MaskFlags (ciclo 14:53)
- Sincronização: `origin/main` segue em `ffa5eec` (141 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + API de issues): ShadowMountPlus segue
  em `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `eb07d39` (sem release nova desde a
  v0.6.4) — HEADs inalterados desde o ciclo 12:53; issues
  #239/#237/#245 e kraken-mount #130 seguem fechadas, sem
  correção documentada nova (últimas atualizações em
  23/12, 23/12, 20/12 e 29/11). Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): auditoria por fuzz de bytes — 3 mil amostras
  de bytes aleatórios vazavam `UnicodeDecodeError` cru em
  `decode_export`: bytes indefinidos no cp1252 (0x81, 0x8D,
  0x8F, 0x90, 0x9D) e UTF-16 truncado (comprimento ímpar ou
  surrogate solto no fim). Correção na raiz: ambos viram
  recusa nomeada (`MaskFlagsError`), cobrindo também os
  caminhos SQLite/DBF/literal Python que reusam o decode.
- Resultado (evidência D): fuzz pós-correção com 9.000
  amostras (bytes aleatórios, texto aleatório e mutações do
  CSV válido) e 0 crashes; formas UTF-16/cp1252 válidas
  seguem carregando; controle 674 intacto; hipótese segue
  E, sem elevação.
- Testes: 79 aprovados (`tests/test_mask_flags.py`) em
  1,92 s; subconjunto relacionado (mask/docs/matrix/preset/
  variant) com 124 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — campo gigante/controle na ingestão MaskFlags (ciclo 16:53)
- Sincronização: `origin/main` segue em `ffa5eec` (142 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + clone raso do kraken-mount):
  ShadowMountPlus segue em `34206a5` (drakmor) / `98c5248`
  (fork PS5-Exploits); kraken-mount avançou 2 commits desde
  `eb07d39` (`b80f705` rest mode/Files, `9081169` ocultar
  instalados; sem release nova além da v0.6.4) — sem correção
  do streaming de texturas da #130 nem p/ o alvo; matriz
  atualizada com a revisão. Nenhuma evidência capaz de
  resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): auditoria de limites de tamanho — campo CSV
  acima de 128 KiB vazava `_csv.Error` cru e NUL/controle em
  chave/textura era aceito como peça fantasma. Correção na
  raiz: `csv.Error` vira recusa nomeada no wrapper
  `load_rows` (cobre CSV/Markdown/HTML/planilha) e
  `make_row` recusa controle (exceto tab/CR/LF, whitespace
  normalizado a jusante) em qualquer formato.
- Resultado (evidência D): campo gigante e controle recusam
  nomeados, nunca crash nem linha fantasma; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 80 aprovados (`tests/test_mask_flags.py`) em
  2,52 s; subconjunto relacionado (mask/docs/matrix/preset/
  variant) com 135 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — tipos não escalares na ingestão MaskFlags (ciclo 18:53)
- Sincronização: `origin/main` segue em `ffa5eec` (143 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + API de issues): ShadowMountPlus segue
  em `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `9081169` (sem release nova além da v0.6.4) —
  HEADs inalterados desde o ciclo 16:53; issues #239/#237/#245
  e kraken-mount #130 seguem fechadas, sem correção documentada
  nova (últimas atualizações em 23/12, 23/12, 20/12 e 29/11).
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): auditoria de tipos — objeto/lista/`true`/
  `Infinity` num slot viravam texto via `str()` em `make_row`
  e contavam como textura presente; chave `Infinity` ou com
  surrogate solto (JSON `\ud800`) virava peça fantasma que
  quebra escrita UTF-8. Correção na raiz (`_scalar_text`):
  não escalar/infinito/surrogate recusam nomeados em qualquer
  formato; `False`/NaN em textura é ausência (o `str()` os
  convertia antes de `_is_zero`); float inteiro de planilha
  normaliza (`123.0` é a mesma chave que `123`, não peça nova
  que escapava da guarda de duplicadas).
- Resultado (evidência D): campo corrompido recusa nomeado,
  nunca presença fantasma; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 81 aprovados (`tests/test_mask_flags.py`) em
  2,02 s; subconjunto relacionado (mask/docs/matrix/preset/
  variant) com 126 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 29/12/2026 — notação científica na ingestão MaskFlags (ciclo 20:53)
- Sincronização: `origin/main` segue em `ffa5eec` (144 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + API de issues): ShadowMountPlus segue
  em `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `9081169` (sem release nova além da v0.6.4) —
  HEADs inalterados desde o ciclo 16:53; issues #239/#237/#245
  e kraken-mount #130 seguem fechadas, sem correção documentada
  nova (últimas atualizações em 23/12, 23/12, 20/12 e 29/11).
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): auditoria de formas numéricas — planilha grava
  float em notação científica (`2.42E+02` = 242, pt-BR
  `2,42E+02`) e o `e` do expoente caía no caminho hex,
  recusando a exportação; pior, `_is_hex_form` marcava a
  coluna como hex e os valores só com dígitos da mesma tabela
  eram lidos em outra base. Correção na raiz
  (`_is_scientific`): só formas inequívocas (mantissa com
  separador decimal ou expoente com sinal) são científicas;
  `1E2` sem separador/sinal segue hex ambíguo; não inteiro
  (`2.425E+02`) recusa nomeado.
- Resultado (evidência D): científica carrega como decimal sem
  envenenar a base da coluna, coluna hex de verdade segue hex;
  controle 674 intacto; hipótese segue E, sem elevação.
- Testes: 82 aprovados (`tests/test_mask_flags.py`) em
  2,47 s; subconjunto relacionado (mask/docs/matrix/preset/
  variant) com 127 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 30/12/2026 — notação de base na ingestão MaskFlags (ciclo 00:53)
- Sincronização: `origin/main` segue em `ffa5eec` (145 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + API de issues): ShadowMountPlus segue
  em `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `9081169` (sem release nova além da v0.6.4) —
  HEADs inalterados desde o ciclo 16:53 de 29/12; issues
  #239/#237/#245 e kraken-mount #130 seguem fechadas, sem
  correção documentada nova (últimas atualizações em 23/12,
  23/12, 20/12 e 29/11). Matriz inalterada. Nenhuma evidência
  capaz de resolver a integração nativa; A–F inalterados,
  `native_ready=false`. GitHub CLI sem login: push/PR seguem
  bloqueados até M2 conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): auditoria de notações de base — octal/binário
  inequívoco de ferramenta/assembly/VB (`0o362`, `&O362`,
  `362o`/`362q`, `&B11110010`, `%11110010`) recusava a
  exportação inteira como inválido, e o `b` de `&B101` ainda
  marcava a coluna como hex em `_is_hex_form`, deslocando a
  base dos valores só com dígitos da mesma tabela. Correção
  na raiz (`_radix_value`): as formas carregam como o
  `0b`/`&H` já aceitos, zero na notação é ausência em
  `_is_zero` e dígito fora da base (`&B102`, `0o389`) recusa
  nomeado. Sufixo `b`/`d` deliberadamente fora: são dígitos
  hex e `1B`/`9D` numa coluna hex são valores de verdade.
- Resultado (evidência D): notação de base carrega sem
  envenenar a base da coluna; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 83 aprovados (`tests/test_mask_flags.py`) em
  2,10 s; subconjunto relacionado (mask/docs/matrix/preset/
  variant) com 128 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 30/12/2026 — marcador de texto do Excel na ingestão MaskFlags (ciclo 06:53)
- Sincronização: `origin/main` segue em `ffa5eec` (146 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote` + API de issues): ShadowMountPlus segue
  em `34206a5` (drakmor) / `98c5248` (fork PS5-Exploits) e
  kraken-mount em `9081169` (sem release nova além da v0.6.4) —
  HEADs inalterados desde 29/12; issues #239/#237/#245 e
  kraken-mount #130 seguem fechadas, sem correção documentada
  nova (últimas atualizações em 23/12, 23/12, 20/12 e 29/11).
  Matriz inalterada. Nenhuma evidência capaz de resolver a
  integração nativa; A–F inalterados, `native_ready=false`.
  GitHub CLI sem login: push/PR seguem bloqueados até M2
  conectar o GitHub e selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): auditoria do marcador de texto do Excel — a
  forma de preservar texto no CSV (`'242`, `="242"`) já era
  aceita no hash, mas na coluna MaskFlags recusava a
  exportação inteira; e `="2.42E+02"` marcava a coluna como
  hex pelo `e` do expoente em `_is_hex_form`, deslocando a
  base dos valores só com dígitos da mesma tabela. Correção
  na raiz (`_excel_text_marker`, reusado por `_hex_digits`,
  `_is_hex_form` e `parse_flags`): o conteúdo carrega na base
  dele e conteúdo inválido (`="xyz"`) recusa nomeado.
- Resultado (evidência D): marcador de texto carrega sem
  envenenar a base da coluna, coluna hex de verdade segue
  hex; controle 674 intacto; hipótese segue E, sem elevação.
- Testes: 84 aprovados (`tests/test_mask_flags.py`) em
  2,40 s; subconjunto relacionado (mask/docs/matrix/preset/
  variant) com 129 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 30/12/2026 — marcador hex explícito na ingestão MaskFlags (ciclo 08:53)
- Sincronização: `origin/main` segue em `ffa5eec` (147 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote`): ShadowMountPlus segue em `34206a5` e
  kraken-mount em `9081169` (sem release nova além da v0.6.4) —
  HEADs inalterados; issues #239/#237/#245 e kraken-mount #130
  sem correção documentada nova. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): auditoria do marcador hex explícito — o
  prefixo de cor/log (`#F2`) já era aceito no hash, mas na
  coluna MaskFlags recusava a exportação inteira; e marcador
  só com dígitos (`$10`, `&H10`, `10h`) não marcava a coluna
  como hex em `_is_hex_form`, então o `10` puro da mesma
  tabela lia dez enquanto `$10` lia 16, deslocando os bits de
  parte das linhas. Correção na raiz: `#` entra no ramo hex
  de `parse_flags` e marcador explícito com dígitos hex
  declara a base da coluna; marcador inválido (`#xyz`,
  `#242` = 0x242) recusa nomeado e coluna decimal pura segue
  decimal.
- Resultado (evidência D): `#F2` carrega 242 e a coluna com
  marcador explícito lê os valores puros em hex; controle 674
  intacto; hipótese segue E, sem elevação.
- Testes: 85 aprovados (`tests/test_mask_flags.py`) em 2,39 s;
  subconjunto relacionado (mask/docs/matrix/preset/variant)
  com 130 aprovados; ruff limpo nos arquivos alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.

## 30/12/2026 — hash numérico na ingestão MaskFlags (ciclo 10:53)
- Sincronização: `origin/main` segue em `ffa5eec` (148 commits à
  frente na branch local antes deste ciclo, sem sobrescrita;
  branch ainda sem ref no remoto, sem PR aberto). Fonte
  primária (`ls-remote`): ShadowMountPlus segue em `34206a5`
  (drakmor) / `98c5248` (fork PS5-Exploits) e kraken-mount em
  `9081169` (sem release nova além da v0.6.4) — HEADs
  inalterados; issues #239/#237/#245 e kraken-mount #130 sem
  correção documentada nova. Matriz inalterada. Nenhuma
  evidência capaz de resolver a integração nativa; A–F
  inalterados, `native_ready=false`. GitHub CLI sem login:
  push/PR seguem bloqueados até M2 conectar o GitHub e
  selecionar o repo.
- Frente executada (backlog nº 1, prontidão do motor p/ a
  tabela real): auditoria do hash numérico — exportação
  JSON/SQLite com a chave como número gravava o texto
  decimal (`11206861`), que não casa com a mesma peça em hex
  (`AB00CD`: contava duas vezes, inflando suporte) e ainda
  colide com a peça hex `11206861`. Correção na raiz
  (`_scalar_text`): o inteiro é o valor do hash e a forma
  canônica é o hex dele, na chave e nas texturas (161 = A1,
  0 segue sentinela); índice hex com campo interno numérico
  casa (`_same_hash`); negativo (hash com sinal sem largura
  declarada) e float não inteiro recusam nomeados em vez de
  peça fantasma. Teste antigo da chave 123.0 atualizado p/ a
  forma canônica `7B`.
- Resultado (evidência D): identidade numérica e hex da
  mesma peça unificadas; controle 674 intacto; hipótese
  segue E, sem elevação.
- Testes: 86 aprovados (`tests/test_mask_flags.py`) em
  2,48 s; subconjunto relacionado (mask/docs/matrix/preset/
  variant) com 131 aprovados; ruff limpo nos arquivos
  alterados.
- Próxima implementação: correlação real das 11.171 peças
  quando a exportação local estiver acessível; correção dos
  2 testes joint-local diagnosticados (revalidação cara,
  ~20 min/teste); sem isso, reavaliação de provedores a cada
  mudança documentada das issues monitoradas.
