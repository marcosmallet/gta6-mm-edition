# Progresso da validação local

## Baseline de 16/12/2026

- A `main` remota está em `df43e056884e`. A árvore coincide com o checkout público em `c2a8ba2`. A branch da meta foi aberta em worktree separada. O checkout antigo contém alterações locais que permaneceram intactas.
- Passaram 140 casos Python versionados, 17 Vitest, 17 Playwright e build. O bundle 3D sob demanda tem 565,37 kB sem gzip, com o aviso de tamanho do Vite já existente.
- Estado inicial do leitor. Pillow 13.0.0 decodifica BC7 e sua rotina de escrita não oferece BC7. A CLI OpenRage Windows autenticada oferece BC7 nas operações com dicionário de texturas. O fluxo novo precisa de codificação direta com entrada RGBA e preservação dos níveis planejados.
- Próxima ação. Provar codificação explícita e repetível em CPU com perfil de alfa, validar a leitura de cada nível no Pillow e ligar a composição protegida já existente ao novo fluxo. Pesquisar apenas mudanças upstream posteriores às evidências registradas.

## Produção e auditoria de 16/12/2026

- A codificação CPU e a leitura independente dos nove níveis passaram no Windows e no WSL. A bancada comparou quatro filtros e dois perfis, e mediu o perfil final com seleção por erro nos níveis pequenos. [Medições](DDS_ENCODER_BENCH.md)
- O Pack v2 e a comparação de mip foram integrados ao Material Studio. A primeira execução completa revelou que o teste procurava o plural de uma ilha UV. A verificação foi corrigida para a contagem real e os 18 testes Playwright passaram. O WSL reproduziu o DDS do ZIP Windows após a reprodução passar a usar a composição arquivada.
- Passaram 153 testes Python, 18 Vitest, 18 Playwright, build e Ruff. O controle 674 foi reextraído e conferido. As capturas sintéticas foram revistas no desktop e em 390 px.
- A revisão incremental manteve a geometria real e os parâmetros do shader como pendentes de evidência. O drawable candidato aparece em outro registro. O próximo insumo é um catálogo autorizado que vincule o kit ao drawable ou um GLB da variante com essa procedência. [Auditoria de conclusão](GOAL_COMPLETION_REPORT.md)
