# M&M Material Studio

Abra **Iniciar.cmd** e selecione **Material Studio** no menu do [Studio local](http://127.0.0.1:8765). Após atualizar um checkout já instalado, instale as dependências do lockfile com `rtk npm ci`, execute `rtk npm run build` e reinicie o Studio. As ferramentas externas e os arquivos do jogo são opcionais para o modelo sintético.

![Prévia da camiseta sintética](screens/material-studio-3d.png)

## Primeira comparação

1. Selecione Jason, Camisetas e a variante branca. Use o nome, uma chave hexadecimal ou a entrada 1019 para filtrar. O catálogo distingue os campos lidos do PSO e os nomes candidatos. O personagem é uma associação em investigação.
2. Abra **Comparar materiais**. Selecione a azul-marinho. Leia os valores das máscaras, a transformação e as médias RGBA. O realce rosa indica diferenças. Valores desconhecidos ainda precisam de fonte. A [pesquisa de materiais](MATERIAL_RESEARCH.md) descreve como repetir a coleta.
3. Em **Grafo de recursos**, filtre por máscara, UV, nome de campo ou hash. Expanda uma relação para ver a fonte e a confiança. Para Vice City há oito referências no PSO. Use **Caderno** para registrar hipóteses e resultados locais. A função **Importar catálogo** aceita o [formato JSON do catálogo](ASSET_RELATIONSHIPS.md). Guarde o JSON exportado do grafo em local privado se incluiu informações próprias.
4. O cartão selecionado serve para inspeção. Para mudar a composição, use **Usar base 1019**. Essa ação inicia outra base e limpa o histórico de ajustes em memória. Salve primeiro se precisar continuar o trabalho anterior. O botão requer a origem de referência configurada e o PNG local de 1019 já exportado em rgb-*/base/1019.png, com hash conferido. Sem esses dados, mantenha a base sintética.
5. Comece com **M&M TEST 001**. Ajuste a composição abaixo do visor. O retângulo da base 1019 é fixo em X 168, Y 16, largura 688, altura 992. Por padrão a nova arte substitui a camada nesse retângulo, com alfa próprio. Preservar o alfa original pode recortar a arte. Use os controles de posição, recorte, opacidade, cor e cobertura. Desfazer e refazer guardam até 40 ajustes da mesma imagem. Trocar imagem, reabrir ou restaurar reinicia esse histórico.
6. Na [prévia 3D](3D_PREVIEW.md), alterne **Comparar**, **Calibragem**, frente, costas e lateral. No [inspetor UV](UV_INSPECTOR.md), confira orientação, escala e canais. Importações de malha ficam no navegador e devem ser refeitas ao sair do visor. O projeto salvo restaura a composição 2D. A malha de demonstração é genérica.
7. Se o Pack v1 estiver autenticado no workspace, o seletor da área 1019 permite usar um dos nove mipmaps como imagem personalizada no visor. Para ver suas próprias edições, volte a **Composição atual**. Em **Qualidade do Pack** confira as [métricas BC7](TEXTURE_QUALITY.md) e baixe o pacote de teste validado.
8. **Exportar PNG** verifica diferenças dentro da área e disponibiliza a imagem e o pacote de alterações MM-local-1. O [M&M Pack v1](mm-pack-v1.md) contém o DDS específico da auditoria sintética. As alterações no editor não recriam esse DDS automaticamente. O contrato v1 permanece fechado para proteger compatibilidade, procedência e integridade. Dados de pesquisa, malhas e notas ficam separados do ZIP.
9. Em **Produção DDS local**, instale o codificador opcional conforme o guia, ajuste a região e gere o DDS. Selecione um mip para comparar com a base congelada em 2D ou no visor e baixe o DDS, o pacote v2 ou as métricas. [DDS e M&M Pack v2](MM_PACK_V2.md)
10. Consulte **Compatibilidade PS5** e o [diagnóstico](COMPATIBILITY_MATRIX.md). Nenhuma ação de instalação ou execução em console faz parte do Material Studio.

O seletor de fotos mantém as regras de autorização existentes. Nos ensaios desta sessão só foram utilizados arte sintética e recursos técnicos da cópia local. A importação de modelo aceita apenas GLB ou glTF autocontido, com os [limites do leitor](3D_PREVIEW.md).

## Monitor público para o Muse

O monitor é opcional. A abertura do aplicativo não consulta o GitHub. Para atualizar metadados, execute manualmente na raiz do projeto um dos comandos abaixo.

~~~powershell
rtk proxy .venv\Scripts\python.exe -m scripts.watch_tools
rtk proxy .venv\Scripts\python.exe -m scripts.watch_tools drakmor/ShadowMountPlus quer3q/kraken-mount
~~~

A consulta padrão cobre catálogo, SixNG e OpenRage. A lista de nomes públicos aceitos está em scripts/watch_tools.py. O monitor usa GET na API REST pública do GitHub, sem credenciais. Compara SHA do README, três commits e três releases recentes, filtra por assunto entre 20 issues ou PRs recentes e acompanha explicitamente as quatro ocorrências da [matriz](COMPATIBILITY_MATRIX.md). Verifica links novos no README do catálogo desde a leitura anterior. Essa detecção é textual e pode incluir links de referência.

O workspace recebe **mm-watch.json** com o último estado por fonte e **mm-watch.md** com as mudanças da última execução. Baixe ambos em **Evidence Registry → Monitor público opcional**. Os arquivos são sobrescritos em cada execução. O monitor usa ETag, não segue redirecionamentos, preserva o último dado válido em caso de falha e interrompe as consultas ao atingir a reserva da cota. Saída 1 indica coleta parcial. Consulte checked_at de cada fonte. Uma atualização de código ou encerramento de issue permanece nível F até revisão. Nenhum código é baixado para execução nem instalado pelo monitor.
