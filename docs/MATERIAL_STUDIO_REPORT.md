# Entrega do M&M Material Studio · 16/12/2026

O Studio passou de um editor plano com catálogo e simulador offline para um fluxo local que relaciona peças, materiais e texturas. É possível comparar a branca e a marinho, investigar referências compartilhadas, aplicar a estampa sintética à região protegida de 1019 e visualizar a composição no mapa UV e em malha estática. O pacote sintético auditado conserva o contrato v1. O guia descreve tanto a edição quanto a leitura dos nove mips BC7. [Guia do Material Studio](MATERIAL_STUDIO.md)

![Prévia do Material Studio com camiseta de demonstração](screens/material-studio-3d.png)

## Resultado por frente

| Frente | Antes | Entrega e alcance da evidência |
|---|---|---|
| Peças e materiais | Identificação parcial por textura e metadados locais | Catálogo filtrável, comparação, notas em SQLite, importação e grafo JSON. Nos PSO lidos, 1019 e 674 têm uma chave distinta cada. A candidata 912 tem oito. D para a leitura dos campos, E para a associação ainda incerta a nome, personagem e variante comercial. |
| Máscaras e UV | Texturas exibidas isoladamente | As duas fichas Drip Drops registram a mesma transformação de camada e `Uv=1`. Cada uma tem chaves próprias de material e valores distintos de máscara e tinta. A 1019 tem RGB visível com canais diferentes. D para metadados e pixels medidos, E para o papel das máscaras no shader e para a UV da malha. |
| Composição | Edição e exportação 2D | Recorte autenticado, histórico reversível, ajustes de cor, lado a lado e arte de calibragem. Inspetor com canais, inversões, orientação e estimativa de sobreposição. Three.js mostra a composição em malha sintética ou GLB/glTF estático local. D para o fluxo e as fixtures. A camiseta em jogo segue F. |
| Qualidade BC7 | Verificação do formato e da integridade | Nove PNGs de mip e relatório com PSNR, SSIM global, alfa e erro em luz linear. Na auditoria D, o DDS da 1019 reexportada foi idêntico ao do Pack. A entrada 674 e todos os bytes externos ao intervalo da 1019 foram preservados. |
| Ferramentas e compatibilidade | Relatos e bloqueios já registrados | Análise de código, releases, licenças e ocorrências com revisão fixa. Monitor local opcional consulta metadados públicos. A coleta nova permanece F até avaliação. |
| M&M FM e Phone | Protótipos sintéticos | Regressão de rádio, capas e fundos. Opção Phone 512 × 1024 exercitada. D no PC. C para o que ferramentas externas descrevem para PS5. |
| Testes | 138 Python, 9 Vitest, 12 Playwright | 153 Python, 17 Vitest, 17 Playwright, 15 C++17, build e lint aprovados. A revisão de segurança foi feita no PC. O Daybreak retornou acesso negado no workspace ativo. |

[Relatório de testes e comandos](TEST_REPORT.md) · [Pesquisa de materiais](MATERIAL_RESEARCH.md) · [Integridade e hashes](TEXTURE_QUALITY.md)

## Escolhas técnicas

- A CLI OpenRage instalada foi consultada e usada na verificação local. A ajuda da versão 0.2.0 lista `texture replace --dds-mips`. A montagem de personagem com saída GLB aparece em revisão posterior. A fonte foi examinada sem trocar a ferramenta já autenticada. [Pesquisa do OpenRage](EXTERNAL_TOOLS.md)
- O catálogo e o editor do SixNG serviram de referência para vínculos de peças, presets e dependências. O leitor examinado exige RDS5, inclusive na atualização v0.50.0. A entrada direta ETPF foi descartada nesse leitor. OpenVI, OpenSix, Chomp e outros projetos contribuíram referências de formatos e fluxos. [SixNG](SIXNG_ANALYSIS.md) · [Ferramentas externas](EXTERNAL_TOOLS.md)
- Three.js é dependência MIT, carregada ao abrir a vista 3D. Essa vista usa um contexto WebGL e redesenha ao mudar controles. A alternativa 2D continua acessível com WebGL indisponível. [Limites da prévia](3D_PREVIEW.md)
- O editor continua a exportar PNG e o pacote local MM-local-1. A exportação do Pack v1 entrega o artefato autenticado da auditoria. A composição livre tem validação de pixels na região da estampa. A geração livre de DDS BC7 e a inclusão de metadados v2 ficaram fora desta implementação. [Fluxo de exportação](MATERIAL_STUDIO.md)

## Desempenho medido

| Medida local | Resultado |
|---|---:|
| Catálogo em SQLite, primeira consulta com criação | 13,12 ms |
| Mediana de 30 consultas ao catálogo e ao grafo aquecido | 1,10 ms e 1,22 ms |
| Banco inicial do catálogo | 57.344 bytes |
| Relatório dos nove mips, primeira e segunda chamadas diretas | 529 ms e 36 ms |
| Auditoria do ETPF completo com extração seletiva | 88,87 s |
| JavaScript inicial e módulo 3D, gzip | 98,64 kB e 144,22 kB |

Os tempos diretos do catálogo, grafo e relatório excluem HTTP e a renderização. São amostras da máquina usada no ensaio.

## Compatibilidade com o alvo

| Estado | O que foi demonstrado |
|---|---|
| Validado | D no PC para estrutura ETPF, preservação de 674, DDS, PSO e simulação local. Sem evidência A nesta sessão. |
| Experimental | Prévia genérica, calibração UV, hipóteses de material e cópia ETPF de referência. |
| Não validado | Geometria, shader, caimento, aplicação da estampa, rádio, fundos e reversão na versão alvo do jogo. |
| Incompatível | Entrada ETPF direta no leitor SixNG examinado. Limitação específica desse leitor. |
| Bloqueado | Integração real enquanto faltar interface autorizada e reversível para a camiseta no título e patch alvo. |

[Matriz com evidências, revisões e sintomas](COMPATIBILITY_MATRIX.md) · [Dependências, alternativas e prompt da próxima sessão](REMAINING_BLOCKERS.md)

## Código e histórico local

- `backend/materials.py`, `backend/material_audit.py` e `src/MaterialStudio.tsx` implementam o catálogo, grafo e painéis.
- `src/Editor.tsx`, `src/GarmentPreview.tsx`, `src/garmentModel.ts`, `src/garmentRender.ts` e `src/garmentDemo.ts` integram edição, comparação, importação estática e demonstração.
- `backend/quality.py` e `scripts/material_channels.py` medem a textura. `scripts/watch_tools.py`, `backend/evidence.py`, `backend/runtime.py` e `src/Runtime.tsx` integram os relatórios públicos opcionais.
- `tests/test_materials.py`, `tests/test_quality.py`, `tests/test_watch_tools.py`, `src/garment.test.ts`, `tests/garment.spec.ts` e `tests/material-studio.spec.ts` cobrem as adições.

A branch `codex/mm-material-studio-advanced` parte de `0153bd4`. O histórico abaixo inclui os commits anteriores a este relatório. O último commit reúne os guias, o plano e a validação final.

| Commit | Mudança |
|---|---|
| `d913578` | Registra a partida e o inventário |
| `82aa017` | Acrescenta as prévias dos nove níveis BC7 |
| `3027638` | Acrescenta catálogo, grafo e auditoria |
| `32e4310` | Registra pesquisa externa e compatibilidade |
| `e111194` | Mede canais de texturas e máscaras |
| `2b96bb1` | Implementa o leitor de malhas e o visualizador |
| `e334452` | Integra o fluxo de edição e inspeção |
| `8ad7d32` | Inclui o formato Phone 512 × 1024 |
| `3ad93fa` | Integra o monitor público opcional |
| `2e53585` | Mede SSIM e erro em luz linear |
| `711b675` | Estima cobertura e sobreposição UV |

As alterações locais anteriores à missão foram preservadas fora dos commits. O relatório de progresso identifica os grupos. [Progresso](PROGRESS.md)
