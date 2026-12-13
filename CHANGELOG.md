# Histórico de mudanças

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
- Adicionados o contrato dos [provedores](docs/runtime-providers.md), a matriz de compatibilidade, o simulador local e a conferência do original no HD. Os adaptadores LeonidaID e NSFS permanecem bloqueados.
- Mantido o banco SQLite existente, sem migração nem reindexação. Nenhum arquivo do jogo foi incluído no repositório.
- Adicionados 51 testes. Consulte os [resultados e limites](docs/runtime-report.md).
