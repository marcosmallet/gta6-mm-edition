# Exportação e simulação

Cada exportação salva original.png (base recodificada), modified.png, report.json, mask.png, stamp.png e stamp.zip em diretório próprio. O ZIP leva somente máscara, pixels modificados e manifest.json. A máscara inclui alterações de transparência. O retângulo usa coordenadas esquerda, topo, direita e base, com os dois últimos limites exclusivos.

Para verificar a reconstrução local, execute na raiz, substituindo o caminho pela pasta do relatório.

~~~powershell
rtk proxy .venv\Scripts\python.exe scripts\check_package.py "E:\MMStudio-data\ID_DA_EXPORTACAO"
~~~

Simular transferência verifica o hash e registra simulation.json. O espaço remoto permanece desconhecido. O teste FTP é opcional e recebe apenas a saudação, sem login. Não existe envio nem instalação. O ZIP é um formato interno de comparação e não tem compatibilidade de carregamento demonstrada. Um arquivo TTPF reconstruído inclui dados da cópia original e deve permanecer privado.
