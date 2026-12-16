# Licenças e procedência

O Studio consulta a CLI separadamente. [OpenRage v0.2.0](https://github.com/ragetools/openrage/blob/f7a4f55d7b23fc8cbb2afb95111d8f51b38d564c/LICENSE) é MIT, copyright 2026 OpenRage contributors. Conservar os avisos fornecidos pelo pacote, inclusive os de componentes de terceiros. [LeonidaX](https://github.com/a0yark/LeonidaX/blob/38edc12c5ec020cab52e5e5ad68740b849c35814/LICENSE) é MIT, copyright 2026 a0yark. As demais referências e licenças estão na [pesquisa](RESEARCH.md). Nenhum código dos menus foi incorporado. Não se presume permissão de redistribuição de projetos sem licença identificada.

O verificador opcional chama o [TTPF Viewer 0.6.0](https://github.com/paryzius/ttpf-viewer/releases/tag/v0.6.0) separadamente no HD. [Licença MIT](https://github.com/paryzius/ttpf-viewer/blob/1da9dd83e45ef097ee46d92e122e75848e8aae5e/LICENSE), copyright 2026 paryzius. O [guia do pacote](mm-pack-v1.md) registra o SHA-256 da distribuição Windows x64. O binário não integra o repositório.

## Dependências locais

O visualizador usa Three.js 0.187.0, MIT, copyright © 2010–2026 three.js authors. O [aviso integral](../public/three-LICENSE.txt) acompanha o build. @types/three da mesma versão é MIT e usado apenas no desenvolvimento. O Studio não distribui os utilitários de jogos pesquisados.

Inventário resumido a partir de package-lock.json e dos metadados Python instalados. As versões ficam em [requirements.txt](../requirements.txt) e [package-lock.json](../package-lock.json). Os avisos completos acompanham cada pacote em node_modules e nos diretórios dist-info do ambiente virtual.

- MIT · React, React DOM, tipos do React, Vite, Vitest, FastAPI, Pydantic, pydantic-core, pytest, Ruff, pluggy, annotated-doc, annotated-types, AnyIO, h11, iniconfig e typing-inspection.
- ISC · lucide-react. Ver também os créditos de Feather no pacote.
- Apache-2.0 · TypeScript, Playwright, python-multipart e opentelemetry-api.
- MIT-CMU · Pillow.
- MIT · ispc-texcomp 1.0.1, codificador CPU opcional com hashes fixos para as wheels. Os avisos acompanham a distribuição. [Publicação](https://pypi.org/project/ispc-texcomp/1.0.1/) · [Licença](https://github.com/K0lb3/ispc_texcomp_py/blob/master/LICENSE)
- BSD-3-Clause · Uvicorn, Starlette, click, httpcore, httpx e idna.
- BSD-2-Clause · Pygments. Packaging aceita Apache-2.0 ou BSD-2-Clause.
- MPL-2.0 · certifi. PSF-2.0 · typing_extensions. Para Colorama consultar o arquivo de licença incluído no pacote.

A distribuição do Studio não deve incluir recursos do jogo, imagens privadas, credenciais ou os pacotes completos modificados.
