# Auditoria final da produção local da camiseta

Em 16/12/2026, o Material Studio produziu, validou, visualizou e exportou uma arte sintética em DDS independente e Pack v2. O fluxo foi exercitado com uma base de demonstração e com os pixels autenticados da 1019 da cópia local. A entrada 674 foi conferida a partir de duas extrações. O resultado sobre formato e integridade tem nível D, no PC. A identificação da malha real e a homologação no console continuam dependentes das evidências abaixo.

## Comparação com a base de trabalho

A branch `codex/mm-real-garment-validation` parte de `df43e056884e`. O baseline já tinha o Pack v1 auditado, simulação, comparação de materiais, inspeção UV, modelo genérico e importação local. A branch acrescenta codificação de composições novas, prévia dos níveis recém-exportados, diagnóstico de geometria importada, pacote v2 verificável e registro de evidências separado da disponibilidade dos provedores.

| Critério | Estado | Evidência | Teste | Limitação |
|---|---|---|---|---|
| Criar e compor a arte dentro da região | Validado | Igualdade de pixels RGBA fora de X [168, 856) e Y [16, 1008) | Edição no navegador, exportação sintética e recusa de composição divergente | Filtragem e BC7 podem mudar amostras na borda ou fora da região após decodificar |
| DDS BC7 sRGB 1024 × 1024, DX10, DXGI 99 e nove níveis | Validado | Cabeçalho de 148 bytes e 1.398.244 bytes no total | Parser e Pillow conferem mips de 1024 a 4 px, bytes e modo dos blocos | DDS linear independente |
| Transparência, qualidade e leitura independente | Validado | Cobertura, caixa, SHA, MAE, PSNR, SSIM e erros de alfa por nível | Pillow decodifica DDS integral e cada nível, testes rejeitam perdas extremas e blocos inválidos | A compressão é com perdas |
| Reprodutibilidade | Validado | ZIP idêntico em duas gerações sem cache no mesmo ambiente. DDS de ZIP Windows reproduzido no WSL | `python -m backend.production pacote.zip --reproduce` | O codificador e o leitor têm versões fixadas. Uma exportação independente pode usar compressão PNG diferente |
| Grafo, campos compartilhados e variantes | Validado | [Rastro de 1019 e 674](TRACE_1019.md) e [grafo](ASSET_RELATIONSHIPS.md) | Seleção, filtro, comparação e catálogo sintético no navegador | A cadeia a jusante do registro permanece incompleta |
| Hipóteses de material e seletor UV | Validado como diagnóstico | [Campos lidos e hipóteses E](MATERIAL_HYPOTHESES.md). O seletor de camada `Uv=1` permanece separado do atributo da malha | Seis interpretações com relatórios RGB e alfa em dados sintéticos | Shader, ordem de mistura e `TEXCOORD_n` da variante seguem sem confirmação |
| Geometria autorizada, procedência e parâmetros reais | Bloqueio externo registrado | [Busca local](LOCAL_KIT_SEARCH.md) e [revisão incremental](GOAL_UPSTREAM.md) | Nenhuma cadeia item → kit → drawable encontrada nas fontes aptas. O GLB sintético importado tem SHA e inventário verificáveis | Falta modelo autorizado vinculado à variante, com LOD, material e conjunto UV |
| 2D, 3D e comparação dos mips | Validado offline | Capturas sintéticas no [desktop](screens/dds-production-desktop.png), no [celular](screens/dds-production-mobile.png) e no [inspetor UV](screens/dds-production-uv.png) | Seleção de Mip 8, comparação com base arquivada, download DDS e ZIP | O caimento real permanece sem validação |
| Inspetor UV, identificação e fallback | Validado offline | [Diagnóstico e limites](UV_INSPECTOR.md). O visor identifica camiseta genérica ou arquivo local | GLB sintético com dois canais UV e primitiva sem UV, rejeição de dependência externa, execução sem WebGL | Contagem de ilhas limitada por primitiva a 40 mil triângulos |
| Pack v1 e v2 | Validado | [Contrato v2](MM_PACK_V2.md) e [contrato v1](mm-pack-v1.md) | E2E anterior e novo, hash de cada componente, rejeição de corrupção e validação local | V2 classificado como PC, com `ps5_validated=false` |
| Controle 674 e originais | Validado | Duas extrações 674 concordam byte a byte. Geração nova lê somente PNGs de entrada | Reexportação OpenRage 0.2.0 do TTPF original e da cópia anterior, 1.398.244 bytes cada | A produção atual opera no DDS e no workspace |
| Regressões, build, lint e guias | Validado | Contagens abaixo e reprodução documentada | Suítes Windows, subconjunto no WSL e ensaio C++17 | Avisos existentes de tamanho do bundle e de descontinuação do cliente de teste |
| Matriz e bloqueio do PS5 | Bloqueio externo registrado | [Matriz atualizada](COMPATIBILITY_MATRIX.md) e [critérios](ps5-validation-gate.md) | Registro de evidências e três provedores bloqueados conferidos em Playwright | Falta interface autorizada e reversível para o título e patch alvo |

## Evidência binária do ensaio

- **1019:** DDS do ensaio com arte nova sobre a base 1019 autenticada. SHA-256 `8afb52a211f8b48321f43efaa74559c78ebc8b76e76c797dfb0dd40fff5e6943`. ZIP do ensaio Windows `b74470b50a0245e564523dba359d65236ce10ab7d8424e591c41072cd9e00dd5`. Esse ZIP contém a base local e ficou privado.
- **Mip 0 a 8:** comprimentos de 1.048.576, 262.144, 65.536, 16.384, 4.096, 1.024, 256, 64 e 16 bytes. Em fundo branco, o SSIM foi 0,99998 no Mip 0, 0,89934 no Mip 7 e 0,97505 no Mip 8. O maior erro de alfa foi 102 em um pixel do Mip 4.
- **674:** SHA-256 `e809a15cebfb0a4ade48ca789710e2a792ac5ff0054f1d39f7e470c9ae85c8b1` nas duas extrações. O ensaio abriu as origens em leitura e gravou as extrações em diretório temporário.
- **Reprodução entre ambientes:** em um segundo ensaio com base totalmente sintética, o mesmo DDS `15fdeb7874f548be5ed3f2a5425b2ffa6f7112b8688ab8ed43734ad4dfbc972c` passou pela recodificação independente no WSL a partir do Pack v2 gerado no Windows.

## Geometria, material e visualização

Os metadados lidos ligam a variante branca `4215264C` ao registro `780E8D12`, à textura `9AD9A9CD2697B2E7`, à entrada 1019 e a `Uv=1` da camada. A 674 é o controle azul-marinho. O candidato `4939AFC1B6F78051` aparece em outro registro com texturas diferentes. O comparativo usa os campos observáveis. As capturas e a importação verificada usam somente geometria sintética.

Os caminhos locais legíveis, os índices conhecidos e os deltas do OpenRage, SixNG e catálogos foram examinados. As leituras que exigiam credenciais ficaram fora do ensaio. Nenhum GLB com procedência para `4215264C` foi localizado. O primeiro recurso que permite avançar é um GLB autorizado acompanhado do vínculo a item, kit e estado, ou um catálogo autorizado que resolva a cadeia até o drawable. Para validar o material, esse conjunto precisa preservar slots, nomes e coordenadas UV e ser acompanhado do contrato dos canais do shader. A prova de instalação e restauração no console exige, em uma etapa futura, uma interface autorizada para o patch alvo.

## Testes e desempenho

| Verificação | Antes | Depois |
|---|---:|---:|
| Python Windows | 140 | 153 |
| Vitest | 17 | 18 |
| Playwright | 17 | 18 |
| Build Vite e TypeScript | Aprovado | Aprovado |
| Ruff | — | Aprovado |
| Python WSL, produção e materiais | — | 13 |
| C++17 WSL, otimizado e com sanitizadores | — | 15 em cada configuração |

Na bancada Windows, as duas artes com a configuração de produção levaram 3,68 e 3,78 s por geração e auditoria, com 3,58 e 3,64 s de CPU. A reprodução sintética no WSL levou 3,57 s com pico de RSS de 115.416 KiB. Os tempos variam com a arte e a carga da máquina. O ensaio com a base 1019 levou 12,70 s para duas gerações sem cache e auditoria independente. O backend usa cache limitado, workspace por hash, verificação de espaço e uma codificação concorrente. [Comparação dos filtros e perfis](DDS_ENCODER_BENCH.md)

## Histórico

Commits locais da branch `codex/mm-real-garment-validation`.

- `4889617` · Meta e pesquisa incremental.
- `245b557` · Codificação e auditoria DDS, manifesto e pacote v2.
- `420da3c` · Material Studio, UV, hipóteses de material e testes do navegador.
- O commit deste relatório registra a auditoria e as capturas sintéticas.

Os commits e as capturas sintéticas estão no checkout local. Nenhum pacote privado ou recurso do jogo faz parte do diff. O nível final é D no PC e o estado de homologação PS5 permanece bloqueado.
