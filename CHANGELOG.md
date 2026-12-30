# Histórico de mudanças

## 27/12/2026 · Consolidação semanal da missão Muse

- Primeira semana da missão na branch `muse/mm-texture-bridge` (118
  commits à frente da main): motor MaskFlags com portões estatísticos
  e ingestão de CSV/JSON/Markdown/HTML/XML/YAML/TOML/INI/SQL/xlsx/ods,
  marcador unificado do slot 4 com cascata de resgates e orçamento de
  tempo, BOX como filtro de mip padrão. Detalhe em
  [MUSE_WEEKLY_REPORT.md](docs/MUSE_WEEKLY_REPORT.md).
- Regressão semanal completa: 736 aprovados, 7 falhas e 7 erros
  (ambiente da main, 1 deriva de fixture corrigida, 2 joint-local
  pendentes); ruff limpo em backend/tests/scripts após corrigir 14
  ISC004. Texture Bridge segue sem provedor nativo:
  `native_ready=false`.

## 17/12/2026 · Ciclos Muse na branch muse/mm-texture-bridge

- M&M Texture Bridge (`backend/texture_bridge.py`): leitura do Pack v2, validação DDS BC7/mipmaps/hashes, provedores, plano de integração e diagnóstico JSON.
- Laboratório de ciclo de vida (`backend/texture_lab.py`), matriz pontuada de alternativas (`backend/integration_matrix.py`, [documento](docs/INTEGRATION_MATRIX_SCORED.md)), vínculo variante → drawable (`backend/variant_link.py`, [documento](docs/VARIANT_LINK.md)) e preset/paleta/canais (`backend/material_preset.py`, [documento](docs/MATERIAL_PRESET_CHANNELS.md)).
- Filtro de mipmaps: BOX (média de área) vira o padrão do autor de DDS e da interface em 17/12/2026 — traço legível de 16 px em 64×64 contra 32 px dos demais e deriva de massa de alfa ~17× menor ([documento](docs/MIP_LEGIBILITY.md)); bilinear segue selecionável.
- Verificador de consistência documental (`backend/docs_consistency.py`) para CHANGELOG, STATUS e NEXT_STEPS não voltarem a ficar obsoletos.
- Nenhuma integração nativa comprovada: `native_ready=false`. Detalhe por ciclo em [MUSE_PROGRESS.md](docs/MUSE_PROGRESS.md).

## 16/12/2026 · Material Studio e Pack v2 (main)

- PR #1: M&M Material Studio local, com guias e auditorias de materiais.
- PR #2: autoria e validação local de DDS BC7, Pack v2 integrado ao Material Studio e auditoria de validação da peça com prévias sintéticas. `main` em `ffa5eec`.

## 12/12/2026 · M&M FM e M&M Phone

Adicionadas duas telas offline com três vinhetas, capas e seis fundos sintéticos. Testes da aplicação aprovados em 125 casos Python, 9 Vitest e 12 Playwright. Sem integração com o console.

## 12/12/2026 · Duração das leituras

- Adicionados os controles **Guardar leitura** e **Liberar leitura** no laboratório offline e dois testes em tamanhos de tela diferentes.
- Criados biblioteca C++17 local, demonstração e 15 testes de propriedade de objetos, validação, exceções e reentrada. [Guia do estudo e resultados](docs/estudo-memoria.md).

## 12/12/2026 · Laboratório de estampas

- Novo [exemplo de injeção de dependência](docs/laboratorio-local.md), disponível pelo painel ou pelo arquivo HTML local. Usa duas camisetas vetoriais sintéticas e exibe a escolha da função, a recusa de uma falha e a restauração.
- Dois testes de navegador adicionais. Nenhuma integração com o console.

## 12/12/2026 · Seleção de recursos no PC

- O simulador passou a trabalhar com os bytes das duas variantes e a conferir os nove níveis de cada DDS em memória.
- O [seletor em C++17](native/README.md) foi testado no WSL com os DDS locais. O ensaio opcional grava um relatório sem imagens e descarta o binário temporário.
- O painel detalha cinco critérios por provedor, inclui ScriptHook VI PS5 e oferece download do diagnóstico JSON. A operação no PS5 continua indisponível.
- O Studio e o seletor verificam os mesmos campos estruturais do cabeçalho DDS. Falhas de leitura invalidam o resultado anterior. Foram adicionados 49 testes. A [suíte completa](docs/runtime-report.md) passou com 140.

## 12/12/2026 · Validação de M&M TEST 001

- Adicionadas as telas **Runtime Compatibility** e **Evidence Registry** ao Studio, com consulta local do perfil e sete fontes versionadas.
- Criado o [M&M Pack v1](docs/mm-pack-v1.md) reproduzível com DDS, prévia, auditoria de alfa e níveis, hashes e manifesto de restauração. O ZIP anterior de arte continua disponível separadamente.
- Incorporada uma segunda leitura opcional pelo TTPF Viewer 0.6.0 e uma verificação da tabela ETPF. A CLI de edição continua sendo o OpenRage 0.2.0.
- Adicionados o contrato dos [provedores](docs/runtime-providers.md), a matriz de compatibilidade, o simulador local e a conferência do original no HD. Os adaptadores LeonidaID e NSFS foram registrados como experimentais.
- Mantido o banco SQLite existente, sem migração nem reindexação. Nenhum arquivo do jogo foi incluído no repositório.
- Adicionados 51 testes. Consulte os [resultados e limites](docs/runtime-report.md).
