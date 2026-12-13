# Relatório local · 12/12/2026

## Validação atual

O [estudo de memória](estudo-memoria.md) passou em 15 testes C++17, repetidos com instrumentação de memória, sem alertas. A suíte da aplicação passou em 125 testes Python, 9 Vitest e 10 Playwright. São 159 casos distintos, incluindo 2 testes de retenção e liberação da leitura em 1440 e 390 pixels. Build, Ruff e formatação dos arquivos do laboratório passaram. Permanecem os avisos de dependências descritos abaixo. A abertura direta do HTML com o navegador em modo offline também foi verificada.

## Primeira versão do laboratório

Após adicionar o [laboratório de estampas](laboratorio-local.md), passaram 125 testes Python, 9 Vitest e 8 Playwright, totalizando 142. O build e o Ruff passaram. Os dois novos testes conferem em larguras de 1440 e 390 pixels a preservação da peça azul, a igualdade dos desenhos após restauração e a recusa de uma mudança indevida. Não houve chamadas à API do Studio ou a serviços externos pelo laboratório. A abertura direta do arquivo HTML e a página local foram conferidas no Chrome.

## Etapa anterior

O [relatório de runtime](runtime-report.md) registra 140 testes aprovados, a segunda leitura dos TTPF, o ciclo local de restauração e a comparação em C++ sob WSL. Os registros abaixo correspondem a etapas anteriores.

## Segunda etapa com arquivos da cópia do usuário

18 testes Pytest, 6 Vitest e 4 Playwright passaram. Ruff e build passaram. A consulta via Chrome por VICECITY abriu a entrada 912 na resolução original. A abertura real dos TTPF e a verificação da escrita em cópia estão em [ensaio local](LOCAL_PROBE.md). A consulta RPF9 foi recusada pela CLI. O teste de cópia via FTP cobre interrupção e retomada simuladas, com e sem suporte a REST.

## Registro anterior à conexão do HD

## Resultados reproduzíveis

| Comando no projeto | Resultado |
|---|---|
| rtk proxy .venv\Scripts\python.exe -m pytest -q | 14 aprovados |
| rtk npm test | 6 aprovados |
| rtk npm run build | TypeScript e Vite concluídos |
| rtk npm run e2e | 4 aprovados no Chrome |
| rtk proxy .venv\Scripts\ruff.exe check backend tests scripts | Sem problemas |

Foram exercitados setup, doctor, start e stop. A CLI instalada retornou openrage-cli 0.2.0 e as ajudas de rpf9 e ttpf foram conferidas. Ela recusou um arquivo inválido. Listagem, cache e filtragem de kits foram testados com respostas simuladas. Não houve leitura de um arquivo válido do jogo. Houve avisos de depreciação do TestClient com httpx e de diretivas use client do Lucide ignoradas no build.

O catálogo foi exercitado com imagens e arquivos artificiais. Os testes incluem busca, filtros, verificação de integridade, cache, varredura incremental, cancelamento, caminho inválido, CLI ausente, espaço insuficiente, endereços inválidos, backup e restauração. O teste de foto usa JPEG artificial com uma autorização simulada somente no perfil temporário. Nenhum acesso ao console.

## Evidência do projeto sintético salvo

- PNG RGBA de 1024 × 1024, alfa preservado. Retângulo de alteração [78, 189, 946, 835].
- SHA-256 do PNG 9b2ffdd5e863d95cee47c31839c169eb49bfe845c9efbf3357150b71a6d48be1.
- ZIP de 182404 bytes com SHA-256 15caeb237d8544fe0d4e4ec0b9d5ea04ee9680880e25c7f96659ed0d235befb6. Reconstrução idêntica com scripts/check_package.py. Simulação local, zero bytes transmitidos.
- Os hashes descrevem esta execução. Fontes e navegadores diferentes podem mudar a rasterização. O arquivo ZIP inclui datas.
- Capturas Playwright em perfil isolado com dados sintéticos. [Painel](screens/painel.png) e [celular simulado](screens/mobile.png).

## Limites de evidência

Sem HD externo montado, captura da loja, metadados da peça, textura, material nem teste nativo. A versão e o firmware foram informados pelo usuário. Nenhuma conclusão sobre aparência no personagem, montagem, desempenho do jogo ou restauração no aparelho pode ser derivada destes testes.
