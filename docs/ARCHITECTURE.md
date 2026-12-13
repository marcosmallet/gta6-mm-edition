# Arquitetura

Um processo Uvicorn em loopback serve a API FastAPI e a compilação React/Vite. O cliente usa Canvas 2D para compor as imagens, SVG para o mockup e CSS local. Não há serviços de processamento externos.

- settings.py controla diretórios locais, perfil e gravação atômica das configurações.
- catalog.py percorre a origem em uma thread e grava catalog.sqlite3 em lotes. A API limita miniaturas, paralelismo e arquivos lidos. ASSET_INDEXING.md descreve a retomada.
- rage.py serializa chamadas por lista de argumentos, confere o executável, usa temporários locais e guarda em archives.sqlite as linhas JSON por pacote e caminho interno. A invalidação usa tamanho e data. Os dados de kits são TSV transitório. Não há leitura do estado do personagem no console.
- Editor.tsx mantém a composição em memória. main.py salva um projeto atual e versões recuperáveis. A exportação verifica a diferença RGBA na região escolhida, recodifica e reabre o PNG. Cada pasta de exportação tem ID aleatório.
- O adaptador TTPF chama o escritor externo em cópia separada e compara a entrada reaberta. O relatório inclui informações textuais da CLI, hashes e retângulo de diferenças. Recompressão pode modificar blocos vizinhos. Exige revisão humana.
- A única ação de rede externa na aplicação é o teste FTP solicitado pela pessoa na interface. O módulo de simulação não contém escrita remota.
