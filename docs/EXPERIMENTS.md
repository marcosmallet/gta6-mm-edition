# Experimentos

## 16/12/2026 — Contrato inicial do Texture Bridge
- Hipótese: um contrato tipado de provedores, com validação independente do
  Pack v2/DDS, separa o que já funciona no PC do bloqueio nativo no PS5.
- Ambiente: Linux, Python 3.12, fixtures sintéticas, sem arquivos do jogo.
- Implementação: `backend/texture_bridge.py` + `tests/test_texture_bridge.py`.
- Testes: 11 casos (DDS válido/inválido, hash corrompido, alegação
  `ps5_validated`, ZIP inválido, seleção de provedor, bloqueio nativo).
- Resultado: somente o laboratório independente é compatível; provedores
  PS5 conhecidos estão como experimentais, com motivos explícitos.
- Limitações: validação estrutural; nenhuma prova de carregamento no jogo.
- Próximo passo: laboratório gráfico independente com ciclo de vida completo.

## 17/12/2026 — Ciclo de vida no laboratório independente
- Hipótese: alternância, cache, descarte e restauração podem ser provados
  localmente com o mesmo contrato que um provedor nativo deverá cumprir.
- Implementação: `backend/texture_lab.py` + `tests/test_texture_lab.py`.
- Testes: 8 casos novos (swap/restore, controle imutável, nove mips,
  cache-hit e conflito, DDS inválido, unload protegido, orçamento/evicção,
  25 ciclos preservando o controle). Suíte Bridge+Lab: 19 aprovados.
- Resultado: ciclo completo estável em CPU; evidência D.
- Limitações: sem decodificação BC7 nem renderização; nada prova o jogo.
- Próximo passo: matriz pontuada de alternativas de integração.
