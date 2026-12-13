# Instalação no Windows

Ambiente verificado em Windows 11 Pro x64 com Python 3.11.15, Node.js 22.22.2, npm 10.9.7 e RTK no PATH. Chrome é usado pelos testes. Os scripts atuais usam o RTK já instalado nesta máquina. Não é necessário instalar Docker, WSL, Rust nem um SDK de console.

Abra Iniciar.cmd. Na primeira execução, se faltarem a compilação ou o ambiente Python, o script prepara ambos. Para reinstalar de forma explícita, execute na pasta do projeto em PowerShell.

~~~powershell
rtk proxy powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup.ps1
rtk proxy powershell -NoProfile -ExecutionPolicy Bypass -File scripts\doctor.ps1
rtk proxy powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start.ps1
~~~

Para fechar o serviço use o mesmo comando com scripts\stop.ps1. A janela do navegador pode ser fechada separadamente. O parâmetro -NoBrowser do start permite usar outra janela.

O instalador cria .venv e node_modules no projeto, compila dist, valida o ZIP oficial e separa a CLI e a tabela de nomes em %LOCALAPPDATA%\MMStudio\tools. Ele mantém o ZIP como cache. Não executa o loader. scripts\update-tools.ps1 repõe a versão fixada. A CLI é opcional para PNG. Confira a assinatura por hash em OPENRAGE.md.

O padrão privado é %LOCALAPPDATA%\MMStudio\workspace. Para outro disco, adicione por exemplo -Workspace 'E:\MMStudio-data' ao setup, ajustando a letra real. O diretório pai deve existir. Use pastas distintas para origem e dados. A troca não migra o histórico. O arquivo settings.json fica no perfil local. Não coloque o workspace no repositório nem em pastas sincronizadas.
