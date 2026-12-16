# Codificação CPU e qualidade dos mipmaps

## Opções examinadas

| Ferramenta | Capacidade documentada | Decisão |
|---|---|---|
| ISPC Texture Compressor · ispc-texcomp 1.0.1 | Codificação BC7 por blocos, perfis com alfa, wheels Windows e Linux x86-64. Licença MIT e proveniência da publicação na revisão `f30953391a9b6c619a4dc2a9e3c1cf19ae4bee9f`. | Usado no fluxo, com wheel verificado por hash e leitura independente no Pillow. [Distribuição](https://pypi.org/project/ispc-texcomp/1.0.1/) · [Licença](https://github.com/K0lb3/ispc_texcomp_py/blob/master/LICENSE) |
| DirectXTex | CLI com BC7 e modo CPU. Tem caminho Windows simples e biblioteca MIT. | Alternativa para comparação externa. Não executada nesta etapa. [Texconv](https://github.com/microsoft/DirectXTex/wiki/Texconv) · [Licença](https://github.com/microsoft/DirectXTex/blob/main/LICENSE) |
| Compressonator | Codecs CPU, BC7 RGBA e mipmaps em Windows e Linux. | Alternativa documentada. Sem medição comparável neste ambiente. [AMD GPUOpen](https://gpuopen.com/compressonator/) · [CLI](https://compressonator.readthedocs.io/en/latest/command_line_tool/commandline.html) |
| Rust · intel_tex_2 0.5.0 | Binding MIT ou Apache-2.0 para os mesmos kernels ISPC, com perfil BC7 para alfa. | Alternativa para um executável dedicado. Neste Studio Python exigiria outra integração ou um processo auxiliar. [API Rust](https://docs.rs/intel_tex_2/latest/intel_tex_2/bc7/index.html) · [Licença](https://docs.rs/crate/intel_tex_2/latest/source/Cargo.toml.orig) |
| OpenRage 0.2.0 | A ajuda da CLI autenticada oferece BC7 para importação e recodificação em dicionários. A integração anterior usa o comando do TTPF e a conferência por DDS. | Conservado para ler a referência e a 674. Nenhum contêiner intermediário é necessário com o codificador por blocos. [OpenRage](OPENRAGE.md) |
| Pillow 13.0.0 | Decodifica BC7. Os formatos comprimidos com suporte de gravação não incluem BC7. | Decodificador independente de todos os níveis. [Implementação](https://pillow.readthedocs.io/en/stable/_modules/PIL/DdsImagePlugin.html) |

## Experimentos reproduzíveis

~~~powershell
rtk proxy .venv/Scripts/python.exe -m scripts.benchmark_dds --profile alpha_fast --output caminho/novo/fast
rtk proxy .venv/Scripts/python.exe -m scripts.benchmark_dds --profile alpha_basic --output caminho/novo/basic
rtk proxy .venv/Scripts/python.exe -m scripts.benchmark_dds --profile alpha_fast --filters bilinear --refine-tail --output caminho/novo/producao
~~~

Cada diretório leva um relatório JSON e pranchas reais dos nove mips decodificados em preto e branco. A bancada usa texto, linhas de 1 a 8 pixels, quadriculado, círculos, gradiente RGB e alfa. Há uma arte de alto contraste e outra de baixo contraste. Os dados abaixo comparam a compressão ao nível RGBA filtrado correspondente. Comparações de filtro entre níveis também exigem leitura das pranchas.

![Prancha sintética do perfil de produção em fundo preto e branco](screens/dds-production-contact.png)

| Filtro · perfil alpha_fast | Arte colorida · menor SSIM no branco | Arte de baixo contraste · menor SSIM no branco |
|---|---:|---:|
| Box | 0,35551 | 0,99274 |
| Bilinear | 0,89934 | 0,99102 |
| Bicubic | 0,36315 | 0,99261 |
| Lanczos | 0,34106 | 0,96274 |

Sem seleção adaptativa dos níveis pequenos, o tempo de codificação de alpha_fast variou de 3,97 a 5,00 s e o de alpha_basic de 9,42 a 10,58 s neste PC. Na arte colorida bilinear, alpha_basic teve menor SSIM em fundo branco de 0,22818. O ganho de velocidade e a menor perda da arte colorida sustentam a escolha de bilinear e alpha_fast como padrão. A partir de 64 × 64, a produção também testa perfis alternativos e retém a menor soma de erros quadráticos em alfa e nas composições sobre preto e branco. A seleção preserva o resultado inicial em caso de empate.

Como referência, a composição com arte sintética sobre a base 1019 verificada teve erro máximo de alfa 25 no Mip 0 e 13 no Mip 8. O SSIM em fundo branco foi 0,99998 no Mip 0, 0,89934 no Mip 7 e 0,97505 no Mip 8. Um nível intermediário chegou a erro de alfa 102 em um pixel. As linhas de um pixel e o texto perdem informação na redução extrema, como mostram as pranchas. A comparação não sustenta promessa de legibilidade no jogo ou preservação perfeita do alfa após BC7.

**Arquivo DDS desse ensaio** · `8afb52a211f8b48321f43efaa74559c78ebc8b76e76c797dfb0dd40fff5e6943` · 1.398.244 bytes. O ensaio repetiu a geração sem cache e conferiu igualdade. A 674 reexportada do original e da cópia anterior foi idêntica com SHA-256 `e809a15cebfb0a4ade48ca789710e2a792ac5ff0054f1d39f7e470c9ae85c8b1`. O pipeline não grava TTPF.
