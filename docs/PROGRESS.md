# M&M Material Studio · 16/12/2026

## Auditoria inicial

Partida local em 0153bd4, codex/ps5-texture-runtime-poc. Trabalho em codex/mm-material-studio-advanced. AGENTS.md, native/README.md, captura móvel, scripts de reconstrução e inventário, dois módulos de teste Python, documentos e projetos nativos locais já tinham alterações ou estavam fora do índice. Mantidos fora dos novos commits. Resguardo das capturas antes do Playwright, que escreve em docs/screens.

- FastAPI em loopback, SQLite do workspace, React 19, TypeScript, Canvas, Vite, Pillow e utilitários privados. Python 3.11 do ambiente virtual. Rust e Blender ausentes do PATH Windows. O fluxo novo usa CPU e WebGL opcional.
- 138 pytest incluindo testes locais não rastreados, 9 Vitest, 12 Playwright, Ruff e build aprovados antes das alterações. Avisos de Starlette/httpx e diretivas use client do Lucide.
- 9 TTPF de peds, 22.094.929.920 bytes. SQLite com 38.988 entradas e 38.987 hashes. 6.929 linhas de decorações, 5.994 pré-selecionadas, 5.498 recortes numéricos e 120 pranchas. O total de 140 testes e a contagem de decorações do pedido misturavam etapas.
- Nenhum GLB, glTF, FBX, YDR ou YFT solto localizado na raiz do dump e subpastas. O inventário de extensões não examina o interior de contêineres.

## Execução

Investigação de fontes, relações dos PSO e visualizador local em paralelo. Prioridade para distinguir a textura plana, a transformação de camada e o UV da malha. Perfil de console permanece bloqueado. Nenhuma operação no aparelho.

### Marcos intermediários

- Fontes e pesquisa local concluídas em EXTERNAL_TOOLS, SIXNG_ANALYSIS, COMPATIBILITY_MATRIX e MATERIAL_RESEARCH. Tabela de 11.171 itens e consulta SQLite reproduzidas. A associação à geometria real continua em aberto.
- Leitura do TTPF original e cópia existente com OpenRage, integridade das entradas e métricas BC7 conferidas. Não houve criação de outro TTPF.
- Grafo, editor e visualizador integrados. No primeiro marco passaram 147 pytest, 16 Vitest, 14 Playwright, build e Ruff. O teste adicional de brilho revelou associação incorreta do controle e divergência ao comparar pixels. Rótulo explícito, espera pela primeira composição e canvas preparado para leitura frequente. Os quatro testes de edição, roupas e mídia passaram na repetição.
- Monitor opcional implementado. A primeira coleta teve respostas parciais por limite da API. Último dado válido preservado por fonte, sem promover descobertas automaticamente.

### Entrega local

- O Material Studio reúne o catálogo com filtros e notas, comparação de materiais, grafo pesquisável, editor de base 1019 autenticada e prévias UV e 3D. O inspetor estima cobertura e sobreposição na superfície selecionada. A prévia passou no Chromium com WebGL e com WebGL desabilitado. No perfil de referência, a região 688 × 992 e o Mip 4 apareceram no editor. A captura sintética está em [docs/screens/material-studio-3d.png](screens/material-studio-3d.png).
- A auditoria confirmou 11.171 pares peça–textura nos PSO analisados. Nos dados lidos, a branca 1019 e a marinho 674 têm uma chave distinta cada, enquanto a candidata Vice City 912 tem oito. As duas Drip Drops compartilham o seletor `Uv=1` e a transformação de camada. A relação com o conjunto de coordenadas da malha segue em aberto. Ver [pesquisa de materiais](MATERIAL_RESEARCH.md).
- A cópia experimental de ETPF preserva todos os bytes externos à 1019. A entrada 674 teve o mesmo SHA-256, e a 1019 reexportada coincidiu com o DDS do Pack. Os nove níveis foram medidos com PSNR, alfa, SSIM global e erro em luz linear. Ver [qualidade das texturas](TEXTURE_QUALITY.md).
- Suites finais com 153 pytest, 17 Vitest e 17 Playwright. TypeScript, build, Ruff, Prettier e 15 casos C++17 em duas configurações aprovados. A etapa de segurança incluiu inspeção e testes locais. O Daybreak retornou acesso negado e workspace inelegível. Ver [comandos e resultados](TEST_REPORT.md).
- [Plano de implementação](IMPLEMENTATION_PLAN.md), [guia do Material Studio](MATERIAL_STUDIO.md), [matriz de compatibilidade](COMPATIBILITY_MATRIX.md) e [pendências com o prompt de continuidade](REMAINING_BLOCKERS.md) registram o que pode ser reproduzido e os dados ainda necessários.
