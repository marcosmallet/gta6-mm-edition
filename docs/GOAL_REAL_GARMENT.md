# Validação local da camiseta e produção de estampas

Branch `codex/mm-real-garment-validation` em `df43e056884e`. A meta é reproduzir o fluxo da composição RGBA ao DDS BC7 sRGB de nove níveis, auditá-lo e exportá-lo no Material Studio. A geometria e o UV reais exigem um modelo autorizado e uma cadeia de procedência até a variante branca 4215264C.

| Frente | Condição de aceitação | Estado inicial |
|---|---|---|
| Geometria | Evidência item → kit → drawable → malha → material → UV, ou pendência fundamentada após consulta incremental | Item, camada e textura confirmados. O drawable candidato de outro registro não comprova a associação. |
| DDS | 1024 × 1024, DXGI 99, nove níveis, auditoria por leitura independente, geração repetível e região verificada | Pack v1 autentica um DDS fixo. Falta codificação livre. |
| Interface | Edição e comparação 2D/3D, mapa UV, seleção de mip do resultado, relatório e exportação local | Prévia e inspeção existentes. Falta usar uma composição recém-codificada. |
| Pacote e integridade | Manifesto versionado e verificação local com limites, hashes e testes de corrupção. Preservar Pack v1, originais e controle 674. | Controle auditado. Falta o pacote do novo fluxo. |
| Compatibilidade e evidências | Distinguir campos observados, hipóteses, visualização sintética e validação. PS5 condicionado à interface compatível autorizada. | Interfaces PS5 indisponíveis. Evidências locais nível D. |
| Verificação | Suítes completas, build, lint, checagem visual desktop e móvel, documentação e relatório final | Baseline confirmado em árvore idêntica à main. |

Arte sintética, processamento local e acesso apenas de leitura às origens. A instalação, os saves e o console ficam fora do ensaio. Histórico e arquivos locais preexistentes foram preservados em outro checkout.

[Progresso](GOAL_PROGRESS.md) · [Evidências da 1019 e da 674](TRACE_1019.md) · [Critérios para PS5](ps5-validation-gate.md)

## Resultado

O fluxo local foi entregue e testado em arte sintética, incluindo a geração privada sobre a base 1019 autenticada. O DDS foi reproduzido no Windows e no WSL. A 674 foi conferida byte a byte, e o Pack v1 passou pelos testes existentes. O novo pacote guarda a composição rasterizada e os hashes para repetir a auditoria.

As frentes de pesquisa, UV e materiais registraram separadamente os campos conhecidos, as hipóteses e a procedência do modelo. Continua pendente o vínculo autorizado entre a variante, o kit e a malha. A próxima ação depende desse catálogo ou de um GLB acompanhado da cadeia. A homologação do PS5 exige ainda uma interface compatível e autorizada. [Auditoria final](GOAL_COMPLETION_REPORT.md)
