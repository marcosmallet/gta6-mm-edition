# Inspetor UV

Em **Material Studio → Caimento e mapa UV → Inspetor UV**, escolha uma superfície e um conjunto de coordenadas. O painel da camiseta sintética usa uma projeção própria. Uma malha importada recebe o nome do arquivo e continua sem confirmação de procedência no jogo.

1. Selecione **Calibragem**. O cartão com texto M&M TEST 001 inclui marcadores E e D, topo, blocos RGB, preto e branco, gradientes de cor e alfa, quadriculado e linhas finas. Compare recorte, orientação e deformação. Alterne **Inverter X** e **Inverter Y** para investigar uma orientação suspeita.
2. Use **Comparar** para ver a base do editor à esquerda e o resultado à direita. Inspecione R, G, B ou A em tons de cinza. Em RGBA, o fundo quadriculado mostra a transparência. A seleção de canal e as inversões afetam só a prévia.
3. Ao mover o ponteiro, U cresce para a direita e V para baixo. O canto superior esquerdo da imagem corresponde a (0, 0). Arraste para mover a vista e ajuste o zoom de 0,25× a 6×. **Centralizar** repõe a transformação. O retângulo rosa segue a área definida no editor, inclusive após uma inversão.
4. A malha ciano mostra a conectividade de cada triângulo. As regiões de sobreposição tendem a ficar mais claras. O preenchimento translúcido tem limite de custo informado na interface. As linhas permanecem disponíveis. **Salvar prévia PNG** inclui a malha visível e o retângulo na região mostrada, em 1024 × 1024 por painel.

## Interpretação

O sinal do determinante entre as duas arestas UV de cada triângulo indica a orientação no mapa. A contagem considera degenerados os triângulos com valor absoluto inferior a 10⁻¹⁰. Orientações mistas sugerem avaliar espelhamentos e a própria ordem dos vértices. UVs fora do intervalo 0–1 podem representar repetição legítima. O mapa mostra somente o quadrado unitário e o 3D usa repetição.

A cobertura e a sobreposição aproximadas usam os centros de 128 × 128 células no quadrado unitário da superfície e do conjunto UV selecionados. A cobertura conta células atingidas por pelo menos um triângulo, e a sobreposição requer pelo menos dois. A regra de bordas semiabertas evita contar duas vezes a aresta compartilhada. Se a estimativa atingir o limite de um milhão de intervalos horizontais, o painel ainda mostra a malha e as contagens de orientação. Ilhas menores que uma célula podem passar despercebidas.

A comparação visual não detecta todas as interseções ou diferenças de gama. O navegador converte as imagens em canvas, com possível perda de RGB sob alfa zero. Consulte o ensaio de qualidade para valores numéricos de DDS e mipmaps. A malha da camiseta do jogo ainda precisa ser identificada com fonte, variante e associação do material ao conjunto UV. Consulte [3D_PREVIEW.md](3D_PREVIEW.md).
