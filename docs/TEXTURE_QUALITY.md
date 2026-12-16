# Qualidade das texturas · M&M TEST 001

## O que foi medido

O leitor de qualidade abre o M&M Pack v1 já autenticado, confere a cadeia de nove níveis com o leitor existente e decodifica os blocos BC7 de cada nível com Pillow. Para o PNG de referência pré-compressão exige o SHA-256 `fd9d7b07e44f6a82e8937ff36b8dd49f1c9769d0880a2cd356511a455bde66f4`. Sem esse PNG, compara os níveis menores ao Mip 0 decodificado. Nesse caso omite as métricas de compressão do Mip 0.

Em Material Studio, abra **Qualidade do Pack** e selecione o nível. **Métricas JSON** contém os hashes por nível, limites de alfa, cobertura, média e pixels parcialmente transparentes. O endpoint `GET /api/quality` fornece os mesmos dados. `GET /api/quality/mip/0` até `/8` fornece PNGs com as dimensões nativas. Os nove endpoints, o relatório, o PNG original local e o pacote responderam com HTTP 200 no perfil de referência.

| Nível | Dimensão | Cobertura com alfa ≥ 128 | Erro médio de alfa em 8 bits |
|---|---:|---:|---:|
| 0 | 1024 | 33,6695% | 0,000695 |
| 1 | 512 | 33,7669% | 0,078709 |
| 2 | 256 | 33,8379% | 0,125244 |
| 3 | 128 | 33,3984% | 0,303589 |
| 4 | 64 | 33,3984% | 0,755859 |
| 5 | 32 | 35,1562% | 1,574219 |
| 6 | 16 | 34,3750% | 1,406250 |
| 7 | 8 | 25,0000% | 8,453125 |
| 8 | 4 | 25,0000% | 15,250000 |

No Mip 0, o PSNR RGB foi 63,931 dB. Erros médios R/G/B de 0,019465 / 0,020563 / 0,018439, máximos RGBA de 6 / 9 / 6 / 1. O alfa mudou em 729 pixels. A diferença RGBA fora de [168,856) × [16,1008) foi nula contra o PNG de entrada. Os limites do alfa da arte de teste são [205,819) × [225,800). A área original é maior.

O PSNR usa RGB codificado de 8 bits e fica nulo quando o erro quadrático é zero. O fundo transparente pode inflar a medida. Nos níveis menores, a referência redimensionada por Lanczos RGBA inclui no resultado as diferenças de filtro, redução e compressão. O SSIM global compara a luminância após compor em preto e em branco. Esse índice é calculado sobre a imagem inteira. A média do erro absoluto em luz linear converte sRGB, pré-multiplica pelo alfa e reduz a referência com Lanczos. Cada canal é normalizado no intervalo 0–1.

| Nível | SSIM em preto | SSIM em branco |
|---|---:|---:|
| 0 | 0,99999744 | 0,99999684 |
| 4 | 0,99592367 | 0,99523945 |
| 8 | 0,96602020 | 0,92641034 |

Em 4 × 4 cada pixel representa 6,25 pontos percentuais de cobertura. As medidas indicam quais níveis inspecionar primeiro. A legibilidade a distância, a filtragem na GPU e o comportamento do shader do jogo continuam por demonstrar. O encoder continua o mesmo.

## Integridade da cópia existente

Repetição de `scripts.verify_ttpf.audit_pair` com OpenRage autenticado em 88,87 s. Foram lidos o arquivo base, a cópia experimental já existente e o pacote de referência. A conferência não gerou um terceiro contêiner. Ambos os ETPF 0x270 medem 2.592.739.328 bytes, com 1.716 entradas. Cabeçalho, diretório, chaves e metadados iguais. Todos os bytes fora da região de 1019 são iguais. Os DDS de 1019 e 674 são DX10, DXGI 99, 1024 × 1024, nove níveis, 1.398.244 bytes.

| Artefato | SHA-256 |
|---|---|
| ETPF original | `c84992c05c0d98685b5d044fca3a3cb2caf74524373d5bba7709581e193d4f5f` |
| ETPF reconstruído | `4717635ebaa0166be2fa683ea6c07a9da2e02e9deed5465b07db792559e4111a` |
| DDS 1019 original | `3ad1f63b9b7a3aa64ea3655a2276adf97c9b6fba52d90ad2d37e90ff3ec431e0` |
| DDS 1019 reexportado e DDS do Pack | `6f1fccbbd26058867d8ded1f3e2882fc87118976ab4b02f52ab0ed3962457e1d` |
| DDS 674 em ambos | `e809a15cebfb0a4ade48ca789710e2a792ac5ff0054f1d39f7e470c9ae85c8b1` |

O comando de verificação da cópia depende do script local preexistente, fora dos commits desta entrega. A nova API usa exclusivamente o validador v1 versionado. Os resultados históricos do TTPF Viewer estão em [mm-pack-v1](mm-pack-v1.md). Nesta rodada conferimos o leitor do Pillow e a reexportação seletiva do OpenRage. O Viewer não foi executado novamente.

## Custo

No perfil de referência, duas chamadas diretas a `report()` após incorporar as novas métricas levaram 529 ms e 36 ms, respectivamente, sem HTTP. O cache de uma entrada retém a última combinação de DDS e PNG e o resultado numérico. A autenticação do ZIP se repete antes de servir os dados. Uma trava serializa a decodificação para limitar o pico de memória.
