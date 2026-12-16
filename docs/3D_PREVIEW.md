# Prévia local da peça

Em **Material Studio → Caimento e mapa UV**, o modelo inicial é uma camiseta sintética. O corpo curvo, o painel frontal, a gola e as mangas são gerados por funções geométricas próprias. A prévia sincroniza o PNG do editor com a superfície selecionada. A simulação é de nível D e não reproduz a geometria, o comportamento do tecido ou o shader do GTA VI.

- Arraste para girar e use a roda ou pinça para ampliar. **Frente**, **Lateral** e **Costas** reposicionam a câmera segundo os eixos convencionados pelo visualizador. O modelo importado pode ter outra orientação.
- **Original** mostra a base do editor. **Personalizada** mostra a composição atual. **Comparar** mantém as duas vistas com a mesma câmera. **PNG do modelo** aparece quando existe um mapa de cor PNG compatível na superfície. **Calibragem** oferece um cartão de teste sintético com marcas de posição, cor, detalhe e transparência.
- Ajuste a luz, o fundo e a suavização. **Salvar prévia PNG** captura o quadro do canvas. O arquivo baixado pode conter a arte selecionada e deve permanecer privado se necessário.
- Se WebGL 2 estiver indisponível ou o contexto se perder, o [inspetor UV](UV_INSPECTOR.md) mantém a visualização 2D, a comparação e a captura.

## Importação local autorizada

Escolha um GLB 2.0 com JSON e BIN ou um glTF 2.0 com um único buffer base64 incorporado. O leitor estático usa apenas bytes locais. Recusa referências externas e extensões obrigatórias. Não resolve URLs fornecidas pelo arquivo. Não envia o modelo à API. Se a leitura falhar, o modelo anterior permanece disponível.

Abra **Identificação do arquivo local** para conferir o SHA-256, os vértices somados por primitiva e a contagem de triângulos. Cada primitiva lista o nome disponível, os conjuntos UV e os tipos de mapas PNG lidos. As primitivas sem UV aparecem no inventário e ficam de fora do seletor de superfície para estampa. O total de vértices inclui repetições entre primitivas. O hash identifica os bytes importados. A associação à variante exige evidência externa ao arquivo.

| Recurso | Limite efetivo |
|---|---|
| Arquivo | 16 MiB, uma cena ativa, até 1.024 nós visitados e 64 níveis de hierarquia |
| Geometria | Até 64 primitivas triangulares, posições e normais float32, índices sem sinal opcionais, até 400 mil elementos por accessor e 3 milhões de componentes lidos |
| UV | Até quatro conjuntos contíguos a partir de TEXCOORD_0, float32 ou inteiros de 8 ou 16 bits normalizados sem sinal |
| PNG | Até oito imagens referenciadas, dimensões de até 2048 por eixo, total de 4.194.304 pixels conferido antes da decodificação |
| Material convencional | Fatores de cor, alfa, rugosidade e metalicidade, mapas de cor sRGB, normal e rugosidade/metalicidade em PNG com TEXCOORD_0 |

O leitor aplica as transformações estáticas dos nós, centraliza e dimensiona a cena para inspeção. Não avalia animações, skinning, morph targets, pesos, atributos esparsos, compressão de malha, JPEG incorporado, samplers específicos ou extensões de materiais. Exportar previamente em pose estática, com PNG e dados incorporados. Selecionar o conjunto UV afeta a estampa. Os mapas auxiliares usam o primeiro conjunto. A iluminação e a transparência são aproximações e o painel ativo substitui o mapa de cor. A textura do editor é normalizada para um quadro quadrado de 1024 pixels.

## Desempenho e validação

Three.js é carregado sob demanda. Um único contexto WebGL desenha ambas as vistas com recortes. O desenho ocorre ao mudar câmera, tamanho, luz, modelo ou textura, sem loop de animação, com teto de 1200 × 750 no canvas e sem sombras. Os mapas incorporados são limitados a 1024 por eixo na prévia. O componente descarta buffers, materiais, texturas e contexto ao sair da vista 3D e revoga URLs temporárias após o uso.

Os testes de `src/garment.test.ts` cobrem GLB, glTF, UV, RGBA, PBR, dados inválidos e limites com triângulos artificiais. `tests/garment.spec.ts` cobre o fluxo de comparação, exportação e uso sem WebGL. Para avaliar um modelo real ainda será preciso registrar a origem lícita da geometria, o vínculo com o item, a variante, o conjunto UV e uma referência visual independente.
