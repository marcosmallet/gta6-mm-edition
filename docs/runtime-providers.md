# Provedores de execução do M&M Texture Studio

## Simular a troca no PC

O simulador usa o OpenRage CLI 0.2.0 para ler as duas estampas originais no HD e testar a seleção de **M&M TEST 001** em memória. O ensaio é offline e pode ser feito com o PS5 desligado. A aparência da peça no jogo continua pendente.

1. Conecte o HD com a origem auditada. Confira se o [M&M Pack v1](mm-pack-v1.md) está no diretório de trabalho e se a CLI verificada está disponível.
2. Abra **Validação → Runtime Compatibility → Simulador local**. Confira **Jogo configurado** e **Versão no registro local**. O perfil exige PPSA38500 e aceita `01.002.002` ou `1.002.002`. Uma versão registrada divergente bloqueia o ciclo. O firmware e o SSD são dados informados. A tela não consulta o aparelho.
3. Consulte **Critérios de compatibilidade**. O indicador **Compatível** descreve o perfil. Para habilitar **Run Simulator**, o Studio também precisa validar o pacote, localizar o TTPF e conferir o SHA-256 da CLI. Expanda **Alfa e integridade do DDS** para consultar a área visível e o hash da textura.
4. Selecione **Run Simulator** e mantenha o HD conectado. A conferência do SHA-256 lê os 2.592.739.328 bytes da origem antes e depois do ensaio. Pode levar alguns minutos.
5. No resultado **Simulação concluída no PC**, confira **Leitura com OpenRage** e abra **Tamanhos e hashes dos níveis**. A indicação **Ensaio com dados sintéticos** identifica uma execução de teste com dados substitutos.

O diagnóstico prévio mantém **Restauração local** como **Sem confirmação**. O resultado da execução e o arquivo `runtime-last.json` registram a conferência efetiva da restauração. Para consultar as fontes de cada provedor, selecione **Ver evidências** ou abra **Evidence Registry**.

![Simulação local concluída](screens/runtime.png)

## O que o simulador verifica

O [leitor local](../backend/resources.py) compara os descritores da tabela ETPF de `data/ttdb/peds/decorations_3_3.ttpf` com a listagem do OpenRage. Verifica os índices, os hashes das texturas e o perfil BC7 UNORM sRGB de 1024 × 1024 com nove níveis. A chave de seleção também inclui o item, o caminho, o título e a versão do perfil.

| Variante Drip Drops | Entrada | Hash da textura | Item | Durante a simulação |
|---|---|---|---|---|
| Branca | 1019 | `9AD9A9CD2697B2E7` | `4215264C` | M&M TEST 001 |
| Azul-marinho | 674 | `670891C1CAFD29E3` | `34428AA7` | DDS original |

O OpenRage exporta somente os dois DDS originais. O simulador confere os hashes completos e compara os blocos BC7 de cada nível, de 1024 × 1024 até 4 × 4. Na fase ativa, os nove níveis da branca devem diferir do original e coincidir com os hashes da auditoria. Os nove níveis da azul-marinho devem permanecer idênticos. A contagem de 1.715 DDS preservados em 1.716 vem da [auditoria do pacote](runtime-report.md). Cada simulação relê apenas as duas texturas da tabela.

O [ensaio opcional em C++](native-check.md) executa um segundo seletor no PC via WSL. O Python compara a saída binária completa das duas variantes antes, durante e depois da troca. Ambos os ensaios avaliam a seleção local de dados. Renderização, cache e streaming do jogo permanecem fora do escopo.

## Contrato dos provedores

O protocolo [RuntimeProvider](../backend/providers.py) define `id`, `display_name`, `supported_platforms` e as sete operações abaixo. A tabela descreve o comportamento do simulador.

| Operação | Condição e efeito |
|---|---|
| probe_compatibility | Avalia o CompatibilityContext e retorna supported, confidence, reasons, evidence_refs, blocking_conditions e status. Não há procura automática por um substituto. |
| validate_pack | Exige o perfil correto e o [M&M Pack v1](mm-pack-v1.md) canônico. |
| stage | Confere o hash do TTPF. Cria uma pasta exclusiva no diretório de trabalho para os dois DDS originais exportados e o DDS de teste. |
| activate | Revalida o DDS temporário e seleciona a substituição em memória somente para a chave da entrada 1019. |
| status | Devolve o estado da sessão. |
| deactivate | Descarta o mapeamento e remove a pasta temporária. |
| verify_rollback | Confere os dois DDS originais, a remoção da pasta e o SHA-256 do TTPF relido no HD. |

O fluxo de sucesso passa por idle → staged → active → inactive → verified. Uma falha durante a ativação também aciona a limpeza e a conferência. O resultado da operação permanece uma falha mesmo que a limpeza funcione. A interrupção forçada de um processo pode deixar um temporário local. Não há alteração do TTPF a desfazer pelo simulador.

## Diagnóstico e resultado da execução

**Baixar diagnóstico local (JSON)** salva `mm-diagnostic.json`. O arquivo tem `schema_version` 1 e `scope` igual a `local_preflight`. Inclui o perfil com valores desconhecidos normalizados, as chaves `requested` e `preserve`, o SHA-256 do pacote quando válido, os critérios de cada provedor e o registro de evidências. O campo `simulation_ready` vale apenas para o PC. Os campos `console_validated` e `console_actions_available` permanecem falsos. O arquivo omite endereços do console, caminhos locais e imagens.

O Studio grava o último ciclo em `runtime-last.json` no diretório de trabalho. Em caso de sucesso, o arquivo contém os estados, horário UTC, hash do pacote, hashes da origem e manifesto de restauração. O campo `resource_check` informa o leitor, as entradas, o SHA-256 do DDS de teste, dimensões, tamanho em bytes e SHA-256 por nível, a contagem da auditoria e o resultado da restauração. Uma falha tratada registra `result` igual a `failed`, as etapas alcançadas e o estado de restauração disponível. Ao iniciar uma execução o Studio grava `result` igual a `running`. Se o processo parar nesse estado, a verificação fica inconclusiva.

## API local

- `GET /api/runtime` retorna o perfil, as evidências, os critérios por provedor, a auditoria do pacote válido e a disponibilidade do simulador.
- `GET /api/runtime/diagnostic.json` recalcula o diagnóstico prévio para download. A consulta não executa a simulação.
- `GET /api/runtime/preview` entrega somente a prévia da arte validada.
- `POST /api/runtime/simulate` aceita `{"provider":"simulator"}` ou o objeto vazio. Outros provedores, caminhos ou parâmetros são recusados. A API devolve HTTP 409 se já houver um ciclo em andamento no processo.

## Extensão e persistência

Os adaptadores **LeonidaID** (`leonidaid`), **ShadowMount+ NSFS** (`nsfs`) e **ScriptHook VI PS5** (`shvi`) oferecem somente diagnóstico. O último consulta duas referências locais, `shvi` para o componente PS5 e `shvi-sdk` para o SDK. A [matriz de evidências](evidence-matrix.md) detalha as versões e limitações.

![Limites documentados do ScriptHook VI PS5](screens/providers.png)

O editor é independente dos provedores. Uma futura integração exige uma classe própria, evidência independente, testes do contrato e revisão do [protocolo de homologação](ps5-validation-gate.md). Registrar a classe para diagnóstico não cria uma rota de execução. O Studio usa o [registro versionado](../backend/evidence.py), artefatos locais e gravação atômica do relatório. O índice e os projetos permanecem intactos, sem migração SQLite.

Para exercitar o contrato e os critérios com dados sintéticos no ambiente Windows do projeto, execute `rtk proxy .venv\Scripts\python.exe -m pytest -q tests/test_runtime.py tests/test_capabilities.py`. Para conferir os arquivos reais do HD, use o simulador pelo painel.
