# Resultado local da etapa de execução · 12/12/2026

**Aprovado no PC. A visualização no PS5 ainda não foi demonstrada.** A única arte usada foi M&M TEST 001. O teste se refere à Drip Drops Mascot branca. A [Vice City Contorno](MASK_912.md) pertence à investigação de outra máscara.

## Conferência dos arquivos no HD

| Verificação | Resultado |
|---|---|
| Auditoria anterior do OpenRage 0.2.0 | 1.715 pares idênticos em 1.716, com alteração apenas em 1019 |
| Nova auditoria com TTPF Viewer 0.6.0 | 1.716 DDS do original e 1.716 da cópia, mesma única diferença, nos nove níveis de 1019 |
| Confronto direto entre os dois leitores | SHA-256 dos DDS completos e hashes dos nove níveis coincidiram para 1019 e 674 no original e na cópia, totalizando quatro pares |
| Metadados | Tabela ETPF e OpenRage concordaram quanto às duas chaves, índices, 1024 × 1024, BC7 sRGB e nove níveis |
| Estampa | Alfa visível de (205, 225) até o limite exclusivo (819, 800), contido na área permitida. Azul-marinho 674 preservada |
| Pacote | Duas construções produziram os mesmos bytes. ZIP de 1.435.629 bytes. CRC e SHA-256 dos seis arquivos conferidos |
| Simulação pelo painel | idle → staged → active → inactive → verified. O simulador removeu a pasta temporária e confirmou o SHA-256 da origem antes e depois |

Cada leitor comparou o original com a cópia inteira. A comparação direta **entre** leitores se restringiu às duas entradas de interesse. Os ensaios reaproveitaram o [trabalho RGB](COLOR.md) e o índice existente.

| Identificador | SHA-256 |
|---|---|
| TTPF no HD, antes e depois | `c84992c05c0d98685b5d044fca3a3cb2caf74524373d5bba7709581e193d4f5f` |
| Cópia RGB da prova anterior | `4717635ebaa0166be2fa683ea6c07a9da2e02e9deed5465b07db792559e4111a` |
| DDS 1019 de teste | `6f1fccbbd26058867d8ded1f3e2882fc87118976ab4b02f52ab0ed3962457e1d` |
| DDS 674 nas duas leituras | `e809a15cebfb0a4ade48ca789710e2a792ac5ff0054f1d39f7e470c9ae85c8b1` |
| M&M Pack v1 com as duas leituras | `92c11e9f5f1fd0a584e5366db31cbb4463f50dad168b63fda809c4733f6da4a5` |

## Prova dos bytes de cada nível no PC

O Studio agora exporta as entradas 1019 e 674 da origem para uma pasta temporária exclusiva com a CLI verificada. O [adaptador em Python](../backend/resources.py) seleciona os blocos BC7 pelo título, versão, caminho, entrada, chave da textura e item. No ciclo pelo painel, os nove níveis da branca ativa coincidiram com os hashes do pacote. Os nove da azul-marinho permaneceram originais. Após a desativação, o Studio conferiu os dois DDS originais em memória e releu o hash do TTPF no HD. As 1.716 entradas da auditoria anterior não foram reindexadas.

No [ensaio C++17](native-check.md), o Windows validou os três DDS e o pacote. O executável temporário Linux rodou no Ubuntu via WSL. A saída completa de 54 leituras (duas peças × três fases × nove níveis) coincidiu byte a byte com os 8.388.576 bytes esperados. SHA-256 da saída `39169276cb38f89aaa8da4ad16c096b20e5a7beeded9c652ad006229ffecad32`. O relatório local é `native-check.json`. O teste cobre os dados entregues a um consumidor local. Não inclui um carregador, plugin ou executável para o console.

O diagnóstico JSON do painel registra os requisitos e as fontes de cada provedor. [LeonidaID, ShadowMount+ NSFS e ScriptHook VI PS5](evidence-matrix.md) estão como experimentais para PPSA38500 01.002.002. O suporte ao desenho de uma interface e a substituição de um material de roupa precisam de evidências distintas.

## Reprodução e testes

O [guia do pacote](mm-pack-v1.md) descreve os comandos de reconstrução. A pasta de trabalho guarda `MM-TEST-001-v1.zip`, `MM-TEST-001-v1.sha256.json` e `runtime-last.json`. A prova RGB no HD contém `viewer-check.json`. Binários, relatórios privados e texturas ficam fora do Git.

Para repetir o ciclo, abra **Validação → Runtime Compatibility → Simulador local → Run Simulator** com o HD conectado. A [página dos provedores](runtime-providers.md) detalha as verificações.

| Comando | Resultado |
|---|---|
| `rtk proxy .venv\Scripts\python.exe -m pytest -q` | 125 aprovados, incluindo 48 novos nesta etapa |
| `rtk npm test` | 9 aprovados |
| `rtk npm run e2e` | 6 aprovados, incluindo um novo nesta etapa |
| `rtk proxy .venv\Scripts\ruff.exe check backend tests scripts` | Sem erros |
| `rtk npm run build` | TypeScript e Vite concluídos |

Os 91 testes anteriores permanecem na suíte de 140. Os testes cobrem esquema, privacidade, divergências de versão, corrupção, travessia de diretórios, leitura de metadados, formatos, alfa, auditoria, limpeza, falhas de restauração, bloqueios e navegação móvel. O CI pode usar dados sintéticos. A conferência no HD, a simulação pelo painel com o pacote aprovado e a execução real do ensaio no WSL foram verificações adicionais. Houve avisos sobre a depreciação de httpx no TestClient, diretivas do Lucide no Vite e configuração de cores no terminal.

## Limites

O simulador verifica a escolha do DDS e o retorno à referência original. A aparência do material, carregamento em jogo, estabilidade, preservação de saves e restauração no aparelho continuam sem validação. Não houve comunicação com o PS5, uso de fotos pessoais ou envio de arquivos a terceiros. O Studio não oferece instalação no console. As condições para futura revisão estão no [protocolo de homologação](ps5-validation-gate.md) e no [registro de evidências](evidence-matrix.md).
