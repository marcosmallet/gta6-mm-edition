# Relatório local de testes

## Material Studio · 16/12/2026

No checkout público, o build foi concluído antes de executar os testes. Passaram os 140 testes Python versionados, os 17 do Vitest, os 17 do Playwright e o Ruff. A diferença na contagem Python corresponde aos testes locais fora da publicação.

O estado inicial em `0153bd4` passou em 138 testes Python, 9 Vitest e 12 Playwright. A entrega passou em 187 casos nessas três suítes, incluindo os testes locais que já existiam fora do Git. Os 15 casos do laboratório C++17 também passaram nas duas configurações.

| Comando na raiz | Resultado |
|---|---|
| `rtk proxy .venv\Scripts\python.exe -m pytest -q` | 153 aprovados em 9,88 s |
| `rtk npm test` | 17 aprovados em 1,22 s |
| `rtk npm run e2e` | 17 aprovados em 25,9 s no Chromium |
| `rtk npm run build` | TypeScript aprovado. Build Vite em 3,70 s. |
| `rtk proxy .venv\Scripts\ruff.exe check backend tests scripts` | Aprovado |
| `rtk proxy node_modules\.bin\prettier.cmd --check` com os arquivos TS, TSX e CSS da entrega | Aprovado |
| `rtk proxy wsl.exe -d Ubuntu -- bash native/lab/run.sh` | 15/15 na configuração otimizada e 15/15 com ASan, UBSan e LeakSanitizer |
| `rtk proxy .venv\Scripts\python.exe -m backend.material_audit` | Coleta reproduzida com PSO e ETPF locais |
| `rtk proxy .venv\Scripts\python.exe -m scripts.material_channels` | Sete DDS analisados em pasta temporária |
| `scripts.verify_ttpf.audit_pair` no Python local | 88,87 s. Entrada 1019 igual ao DDS esperado. 674 e todos os bytes fora da região 1019 preservados. |
| `rtk proxy .venv\Scripts\python.exe -m scripts.watch_tools` e rodadas por grupo | Metadados públicos de 11 projetos e quatro ocorrências. Uma atualização parcial pela cota conservou o último resultado válido. |

O Playwright testou edição, recuperação, área protegida, importação do catálogo, filtro, notas, exportação, 3D e uso sem WebGL, FM, Phone e estados de compatibilidade. No Chromium com o perfil de referência, a área X 168, Y 16, 688 × 992 apareceu junto aos dados reais do Pack sintético. A troca para o Mip 4 atualizou as imagens do inspetor. O PSNR mostrado foi 63,931 dB, sem erros do navegador.

Durante o desenvolvimento, o teste de brilho revelou um rótulo ambíguo. O rótulo acessível foi ligado diretamente ao slider, o teste passou a aguardar a primeira composição e a leitura repetida do canvas foi configurada para o teste de restauração de pixels. Os links do monitor ganharam descrições distintas para eliminar ambiguidade no teste do registro. A leitura de uma issue individual na API retornou objeto, tratado separadamente das listas com teste de regressão. A cota da API pública impediu uma nova leitura redundante da lista de issues do Kraken Mount no último ciclo.

Permanecem os avisos de Starlette com httpx e de diretivas do Lucide. O JavaScript inicial passou de 286,54 para 302,63 kB e de 92,82 para 98,64 kB gzip. O módulo 3D de 565,37 kB, ou 144,22 kB gzip, é carregado sob demanda e ultrapassa o limiar de aviso de 500 kB do Vite.

### Revisão de segurança e licenças

- O servidor real rejeitou com HTTP 403 a leitura de `/api/materials` com origem externa. Mantém a verificação da origem e do host e o limite de corpo para alterações. O serviço em loopback pressupõe processos locais confiáveis. [Limites de privacidade](SECURITY.md)
- A revisão local abrangeu validação de campos e transações no catálogo, nomes de arquivo sem componentes de caminho e consultas SQL parametrizadas. O Playwright e o Vitest cobriram a recusa de referências externas em glTF. O leitor valida dimensões do PNG e limites dos buffers antes de decodificar e não envia a malha para a API. Os testes de qualidade cobrem a referência ausente, limites de nível, integridade e prévias.
- O Daybreak retornou `access=denied`, `isEligibleWorkspace=false` e `localSecurityEnabled=false` para a conta ativa. A checagem de configuração não iniciou um scan. A branch permanece local.
- Three.js 0.187.0 integra a prévia sob MIT, com o aviso integral no build. Os utilitários externos de pesquisa continuam separados. [Licenças e procedência](THIRD_PARTY_LICENSES.md)

## Registro de 12/12/2026

### Validação daquela versão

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
