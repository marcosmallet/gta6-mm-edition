# Matriz pontuada de alternativas de integração

Alvo: PPSA38500 · 01.002.002 · FW 13.60 · entrada 1019 · controle 674 · arte sintética. Nota de 0–100 por critérios fixos; o portão de elegibilidade nativa é separado e nenhuma nota, sozinha, desbloqueia a integração.

| Critério | Peso |
|---|---:|
| Versão alvo documentada | 20 |
| Textura de vestuário 3D | 25 |
| Preservação de não selecionados | 15 |
| Restauração e reversibilidade | 15 |
| Estabilidade e reprodutibilidade | 15 |
| Documentação e licença | 10 |

| # | Alternativa | Âmbito | Evidência | Nota | Portão |
|---:|---|---|---|---:|---|
| 1 | Laboratório gráfico independente (PC) | local-pc | D | 82 | não elegível |
| 2 | VI-Patch | ps5 | C | 28 | não elegível |
| 3 | kraken-mount | ps5 | C | 27 | não elegível |
| 4 | ShadowMountPlus (redirecionamento NSFS) | ps5 | E | 27 | não elegível |
| 5 | LeonidaID | ps5 | B | 25 | não elegível |
| 6 | ampr-emu-ng | ps5 | C | 23 | não elegível |
| 7 | LeonidaX | ps5 | C | 17 | não elegível |
| 8 | ML6 | ps5 | C | 15 | não elegível |
| 9 | ScriptHook VI PS5 | ps5 | F | 0 | não elegível |

**Integração nativa: not_implemented.** Nota mede prontidão documental. Nenhuma alternativa passa no portão; integração nativa ainda não implementada e nenhuma evidência foi elevada sem prova.

## Leitura e portão

- Revisão de 22/12/2026 na fonte primária: ShadowMountPlus segue em
  1.7beta12 (40fea1c) e kraken-mount publicou a v0.6.1 (1a3478c;
  PS4 param.sfo, homebrew /app0, MkPFS, ampr-emu-ng 0.5.4); as
  issues #239/#237/#245
  (ShadowMountPlus) e #130 (kraken-mount) não ganharam correção
  documentada para PPSA38500 01.002.002/FW 13.60. Nenhuma evidência
  foi elevada.
- Revisão de 23/12/2026: kraken-mount v0.6.2 (1c8b045; SDK FW
  14.23/14.40/14.42, traduções, UI, self-update) e ShadowMountPlus
  inalterado (0de93f6); #239/#237/#245 e #130 sem correção para o
  alvo. Notas inalteradas.
- O laboratório local lidera a nota (82, evidência D) porque valida
  DDS BC7, nove mipmaps, preservação do controle 674 e restauração no
  PC. Isso não é integração nativa e não prova carregamento no PS5.
- A melhor nota nativa é 28 (VI-Patch, evidência C), mas com zero em
  textura de vestuário, preservação e restauração. Imagem de interface
  (LeonidaID, evidência B para esse resultado) pontua zero em vestuário.
- Portão de elegibilidade: âmbito PS5, evidência A/B, nota >= 80 e
  mínimos por critério (alvo 16, vestuário 20, preservação 15,
  restauração 15, estabilidade 10, documentação 5). Nenhuma
  alternativa o cumpre; a integração nativa ainda não foi implementada.
- Implementação: `backend/integration_matrix.py` (validação de pesos,
  limites, justificativa obrigatória para nota positiva, evidência F
  sem pontuação, ranking determinístico, lacuna até o portão e saída
  JSON/Markdown). Testes: `tests/test_integration_matrix.py`.
- Reavaliar somente quando uma fonte primária documentar mudança de
  compatibilidade; relato de outro recurso não comprova a camiseta.
