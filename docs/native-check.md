# Verificação do seletor C++ no PC

Este ensaio opcional executa o seletor local em C++17 no Ubuntu via WSL. Ele verifica quais bytes uma aplicação de teste recebe para as duas variantes Drip Drops em três momentos. O teste não inicia o jogo, não renderiza a camiseta e não acessa o PS5.

## Executar no Windows

1. Use o ambiente Python do Studio e uma distribuição WSL chamada `Ubuntu` com `g++` disponível. A unidade do workspace precisa aceitar a execução do programa Linux temporário. O script não instala dependências.
2. Selecione o perfil PPSA38500 01.002.002 e a origem auditada. Conecte o HD, confira se o workspace está fora do OneDrive e reserve pelo menos 96 MiB livres. Use o [pacote local M&M TEST 001 v1](mm-pack-v1.md) e o OpenRage CLI 0.2.0 verificado. Mantenha o HD conectado durante as duas leituras completas do TTPF.
3. Na raiz do projeto, abra o PowerShell e execute uma vez por vez.

```powershell
rtk proxy .venv\Scripts\python.exe -B -m scripts.check_native
```

O código de saída zero indica que a comparação e a verificação final da origem passaram. Consulte `native-check.json` diretamente no workspace configurado. Confira a hora UTC em `checked_at` e o campo `status`.

| Estado | Como interpretar |
|---|---|
| `running` | Verificação em andamento ou interrompida. Não há aprovação. |
| `failed` | Etapa indicada em `stage` falhou. Confira o ambiente antes de repetir. |
| `verified` | A saída completa coincidiu, o original foi reconferido e a pasta temporária foi removida. |

Se o workspace estiver inacessível ou a gravação falhar, desconsidere qualquer relatório anterior. Uma interrupção forçada pode deixar uma pasta `mm-native-*` no workspace. Confira se o processo terminou antes de investigar resíduos. Em caso de erro de compilação, confira a distribuição, o compilador e o acesso à unidade. Em caso de SHA-256 divergente, interrompa o ensaio e confira a origem e a revisão selecionadas.

## O que é comparado

O script valida o perfil e o ZIP, compila [probe.cpp](../native/probe.cpp) com avisos tratados como erros e confere o SHA-256 do TTPF antes de chamar o OpenRage. Apenas as duas entradas originais são exportadas. O script compara os hashes dos três DDS com as referências fixas de `TEST_001` e envia os buffers completos pela entrada padrão, na ordem branca, azul-marinho e substituta. Não há fotografias nesse fluxo.

O programa avalia o [seletor](../native/resolver.hpp) em memória. O Python compara toda a saída binária com a combinação esperada dos blocos BC7 de cada DDS, sem os 148 bytes de cabeçalho DX10. São nove níveis de 1024 × 1024 até 4 × 4 em cada uma das seis leituras.

| Fase | Entrada 1019 | Entrada 674 |
|---|---|---|
| Antes | Branca original | Azul-marinho original |
| Ativa | M&M TEST 001 | Azul-marinho original |
| Depois | Branca original | Azul-marinho original |

O código confere novamente a origem mesmo se a leitura dos DDS ou a execução da sonda falhar. O relatório de sucesso guarda hashes do pacote, dos DDS, da saída e do TTPF antes e depois. A gravação é atômica e omite caminhos, imagens e mensagens dos subprocessos. Os binários e os DDS exportados ficam na pasta temporária exclusiva durante o ensaio.

Essa verificação cobre o contrato local de seleção dos níveis. A aparência do material, a leitura pelo jogo e a restauração no aparelho continuam sujeitas aos [critérios de homologação](ps5-validation-gate.md).
