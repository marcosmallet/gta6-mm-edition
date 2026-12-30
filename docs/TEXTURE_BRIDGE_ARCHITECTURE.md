# M&M Texture Bridge — arquitetura

Componente: `backend/texture_bridge.py` (somente biblioteca padrão, CPU,
sem abrir arquivos do jogo). Reaproveita o contrato existente de
`backend/providers.py` e o Pack v2 de `backend/production.py`, sem duplicar
o simulador nem o validador canônico do pacote.

Módulos: `PackageReader` (ZIP + manifesto + hashes), `TextureValidator`
(DDS/DX10, DXGI 99, 1024×1024, nove mipmaps, SHA-256 por nível),
`ResourceDescriptor` (alvo 1019 e controle 674), `ProviderCapabilities` e
`ProviderRegistry`, `CompatibilityChecker` (recurso × capacidades declaradas),
`IntegrationPlanner` (estados, bloqueios e próximos passos, sem operações
fictícias), `EvidenceCollector` e `DiagnosticReporter` (JSON).

Uso: `python -m backend.texture_bridge caminho/MM-Pack-v2.zip` imprime o
diagnóstico e retorna 0 somente se o pacote for válido. Validade estrutural
do DDS não é prova de compatibilidade nativa; `native_ps5_integration`
permanece `not_implemented` até existir provedor comprovado para textura de
vestuário 3D na versão alvo, com preservação e restauração.
