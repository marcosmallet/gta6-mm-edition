# Editor de estampas

## Teste local

1. Abra **Editor de estampas** sem uma seleção da galeria. A base é um quadrado branco sintético de 1024 × 1024. O modelo inicial gera a arte colorida **M&M TEST 001**.
2. Mova **Esquerda** até 25%. A seleção passa a começar no pixel 256. Os controles de largura e altura usam porcentagens da imagem e param na borda. A linha rosa indica o recorte e nunca é gravada no PNG.
3. Escolha a posição, escala, rotação, opacidade e proporção. **Cobrir estampa anterior** preenche a região com uma cor sólida e pode apagar detalhes nessa região. A cobertura vem antes do ajuste de opacidade da arte. Mantenha **Preservar alfa original** ligado para conservar a transparência. Não use em mapas normais, máscaras ou atlas sem identificar os canais.
4. **Salvar projeto** substitui o último projeto local. **Reabrir** recupera a imagem base, parâmetros e eventual foto. **Restaurar original** limpa a edição em memória. Salve antes de sair da página ou recarregar.
5. Confira a prévia. A comparação mostra a textura inteira projetada no peito de uma ilustração vetorial própria. Não reproduz as coordenadas UV, os materiais nem o caimento do modelo do jogo.
6. Use **Exportar PNG** para validar o intermediário. Mantenha o original intacto. A base pode ter até 4.194.304 pixels. O editor trabalha em RGBA de 8 bits. A conversão pelo navegador pode alterar valores RGB de pixels transparentes, perfis de cor e precisão. Não use o resultado como substituição binária de um recurso proprietário.

## Fotos após homologação

O editor só libera o seletor de foto quando o aplicativo confirma a etapa de teste no PS5. Não foram usadas fotos reais. Os modelos das gêmeas, das duas irmãs são rótulos de projeto e usam a foto escolhida manualmente. O modelo com texto preenche a homenagem editável.

Use PNG ou JPEG de até 12 MB e 32 megapixels. A maior dimensão da foto é reduzida para até 1800 pixels. Os controles de recorte removem margens simétricas, e a posição desloca a composição. Para remover um fundo plano, aumente gradualmente a tolerância de cor do canto superior esquerdo. Essa operação também pode apagar partes da pessoa que tenham cor semelhante. Volte a zero para desfazer. Prefira PNG com transparência pronta se o fundo for complexo.

O salvamento inclui uma cópia rasterizada no workspace. Mantenha o diretório fora de serviços de sincronização. O limite do projeto serializado é 40 MB. Não compartilhe o projeto nem os backups se contiverem fotos.
