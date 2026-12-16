# Plano do M&M Material Studio

| Etapa | Entrega | Evidência e estado |
|---|---|---|
| Auditoria e preservação | Registrar inventário, testes iniciais, cópias em uso e alterações locais anteriores | [Progresso](PROGRESS.md) e [comparação de testes](TEST_REPORT.md) · concluída |
| Pesquisa de formatos e ferramentas | Revisar código e histórico públicos. Distinguir o leitor ETPF, a exportação GLB e os projetos descritos para PS5. | [Ferramentas](EXTERNAL_TOOLS.md), [SixNG](SIXNG_ANALYSIS.md) e [compatibilidade](COMPATIBILITY_MATRIX.md) · revisão registrada |
| Catálogo e grafo | Associar PSO e ETPF, importar metadados locais, consultar referências compartilhadas e registrar notas em SQLite | [Pesquisa de materiais](MATERIAL_RESEARCH.md) e [grafo](ASSET_RELATIONSHIPS.md) · validado no PC |
| Editor e visualização | Compor na região autenticada da branca, comparar com a base e calibrar UV. Carregar malhas estáticas locais. | [Guia](MATERIAL_STUDIO.md), [inspetor UV](UV_INSPECTOR.md) e [prévia 3D](3D_PREVIEW.md) · validado com malhas sintéticas |
| Qualidade e preservação | Comparar os nove mips BC7, reexportar 1019 e verificar a marinho 674 como controle | [Qualidade](TEXTURE_QUALITY.md) · auditado em dados locais |
| Homenagens complementares | Verificar FM, capa e prévia Phone, incluindo 512 × 1024 | [M&M FM e M&M Phone](MM_FM_PHONE.md) · validados no PC |
| Desempenho e entrega | Medir o processamento, manter o carregamento 3D sob demanda, revisar licenças e repetir as suítes | [Resultados](TEST_REPORT.md) e [licenças](THIRD_PARTY_LICENSES.md) · concluída |
| Material e geometria reais | Vincular a variante a drawable, LOD, shader, máscaras e coordenadas UV | [Próxima sessão](REMAINING_BLOCKERS.md) · faltam metadados e malha de origem autorizada |
| Compatibilidade do jogo | Obter evidência de uma interface autorizada compatível com a versão alvo, com teste de reversão | [Matriz](COMPATIBILITY_MATRIX.md) · bloqueada |
