# Resolvedor local de níveis BC7

O [resolvedor C++17](resolver.hpp) modela a escolha entre duas imagens originais e a arte sintética **M&M TEST 001**. Opera em memória, sem alocações próprias, sistema de arquivos, rede, componentes externos ou dependências de plataforma. O único programa de teste é [probe.cpp](probe.cpp), destinado ao Linux local.

## Contrato do host

O host é responsável por autenticar os três DDS **antes** de criar o resolvedor e manter seus buffers válidos e imutáveis enquanto houver consultas ou vistas. Use as evidências externas descritas no [pacote v1](../docs/mm-pack-v1.md). Um cabeçalho válido sozinho não atesta a identidade da arte, sua proveniência ou a validade de todos os blocos comprimidos.

1. Passe para `mm::Resolver::create` três `mm::Bytes` com ponteiro constante e tamanho, em ordem branca original, azul-marinho original e branca de teste. A função recusa todo o conjunto se qualquer buffer divergir do perfil estrutural esperado.
2. Informe a chave de consulta recebida do host à função `resolve`. A comparação é literal e diferencia maiúsculas de minúsculas. O perfil único é `PPSA38500`, versão `01.002.002`, caminho `data/ttdb/peds/decorations_3_3.ttpf`.
3. Selecione a fase e o nível de 0 a 8. Em caso de recusa, o resultado é `std::nullopt`. O host deve manter a resolução normal e evitar qualquer troca. O chamador determina a fase. Não há estado persistente.

| Entrada | Hash de textura | Item | before | active | after |
|---|---|---|---|---|---|
| 1019 | 9AD9A9CD2697B2E7 | 4215264C | Original branca | Teste | Original branca |
| 674 | 670891C1CAFD29E3 | 34428AA7 | Original azul | Original azul | Original azul |

Cada consulta aceita devolve uma vista somente leitura dos blocos do nível solicitado. O formato é DDS DX10 2D, uma imagem BC7_UNORM_SRGB, nove níveis quadrados de 1024 a 4 pixels. Um bloco 4 × 4 ocupa 16 bytes. O arquivo contém 148 bytes de cabeçalho e 1.398.096 bytes de blocos.

O [verificador do Studio](../docs/native-check.md) automatiza a compilação, valida os três DDS antes de executar o teste e remove o binário temporário.

## Ensaio isolado

Na raiz do projeto em PowerShell, crie um diretório temporário exclusivo e compile o teste Linux.

```powershell
$destino = rtk proxy wsl.exe -d Ubuntu -- mktemp -d /tmp/mm-native.XXXXXXXX
rtk proxy wsl.exe -d Ubuntu -- g++ -std=c++17 -Wall -Wextra -Werror -pedantic -O2 native/probe.cpp -o "$destino/probe"
```

O processo lê exatamente três DDS concatenados da entrada padrão e aguarda EOF. O chamador deve fechar o fluxo e capturar a saída em modo binário. Evite canalizar dados binários por strings do PowerShell. Não grave o resultado no Git, pois ele inclui os blocos originais.

A saída é a sequência das três fases da tabela, branca seguida de azul em cada fase, níveis em ordem crescente de índice. São 54 vistas sem cabeçalhos, 8.388.576 bytes. O teste confere posições, comprimentos e seleção dos buffers antes de emitir a primeira vista. Também simula trocas de chave, fases e níveis inválidos, ponteiro nulo, tamanhos divergentes e corrupção dos campos estruturais dos três DDS.

| Código | Resultado |
|---|---|
| 0 | Testes internos aprovados e saída completa |
| 2 | Falta ou sobra de dados na entrada |
| 3 | Perfil DDS recusado |
| 4 | Falha nas verificações internas |
| 5 | Erro detectado ao escrever |

Ensaio realizado com g++ 13.3.0 no WSL Ubuntu e dados sintéticos distintos por imagem e nível. A sequência completa coincidiu byte a byte. Entradas truncadas, excedentes e com terceiro cabeçalho inválido foram recusadas sem emitir dados. Isso valida a escolha local de buffers. O teste não executa o jogo, não substitui material 3D e não demonstra restauração física no PS5.
