# Camiseta Vice City — investigação

**Atualização** · A inspeção dos arquivos reais localizou a candidata 912. Leia [o ensaio local](LOCAL_PROBE.md). A captura enviada pelo usuário confirma a referência da loja. O [exame do PSO](MASK_912.md) ligou as chaves prováveis das duas peças à mesma máscara. O OCR do Windows complementa a classificação da galeria em um fluxo separado para recortes TTPF.

**Comparação visual em 12/12/2026** · A captura mostra o item branco selecionado, o preço de $36 e a posição 9/12. Na miniatura e no peito, VICE e CITY têm larguras semelhantes, os dois I ficam quase alinhados, os dois C têm terminais retos e o contorno projeta uma sombra curta à direita e abaixo. Essas características coincidem com a entrada 912. A miniatura imediatamente à esquerda tem desenho semelhante em cor clara sobre azul. A comparação foi seguida da confirmação de uso compartilhado nos metadados locais.

A comparação foi visual, sem medição automática de similaridade com a captura. A imagem enviada não foi incluída no repositório. A tinta verde no arquivo e o traço escuro na peça são compatíveis com a hipótese de coloração pelo material. O mesmo hash está em pelo menos oito registros. A alteração direta não é isolada.

A referência descrita é a Camiseta Vice City Contorno Branco, de manga curta, vista com Jason na posição 9 de 12 por $36. A inscrição frontal ocupa duas linhas escuras sobre branco. “Vice City Outline White Tee” é uma hipótese de tradução. O número 9 não deve ser usado como ID.

## Busca progressiva

1. Filtre nomes e caminhos por `jason`, `wardrobe`, `clothing`, `apparel`, `garment`, `shirt`, `tshirt`, `tee`, `vice`, `vice_city`, `vicecity`, `outline`, `white` e `metapeds`, um termo por vez. Se só encontrar contêineres, consulte [OpenRage](OPENRAGE.md). Não extraia o jogo inteiro.
2. Guarde localmente imagens autorizadas de poucos candidatos e indexe a pasta dessas imagens. Recorte uma cópia da captura da loja com a estampa centralizada e sem interface. Importe-a como referência. O catálogo guarda apenas uma assinatura visual no SQLite, que também deve ser considerada privada.
3. Na ordenação por relevância, termos no caminho recebem três pontos cada, com bônus de doze para Vice City normalizado. Com referência, a comparação acrescenta até cem pontos por semelhança de luminosidade, cores, contraste e distribuição vertical de traços claros e escuros. A transparência é composta sobre branco. Não há OCR. A palavra “vice” em um caminho não prova que as letras estejam na imagem.
4. Compare a prévia ampliada, os canais e a transparência. Tecidos dobrados, decalques transparentes e ilhas UV podem reduzir a pontuação de uma correspondência verdadeira. Marque favoritos e selecione manualmente um candidato. A seleção é reversível e não comprova a identidade da peça.
5. Anote separadamente os caminhos, identificadores de roupa, variante, material, referências de textura e parâmetros de cor da opção branca e da azul anterior, quando disponíveis. Se ambas apontarem ao mesmo decal e diferirem apenas na cor do tecido, uma troca desse decal poderá afetar as duas. SHA-256 idêntico prova conteúdo idêntico, mas duas cópias podem ser independentes.

## Antes da homenagem

Determine se a arte está em uma textura base, decal, máscara ou composição. Se for máscara ou houver canais com função desconhecida, interrompa a conversão e mantenha apenas a prévia PNG. Preserve materiais, mapas auxiliares e geometria. Só avance para as fotos após validar **M&M TEST 001** no jogo por uma via compatível e autorizada. Confira também a variante azul e registre a restauração.


## Consulta à tabela distribuída

No vocabulary.txt da versão 0.2.0, as combinações pesquisadas de Vice City com tee, outline, shirt ou white e de Jason seguido por termos de roupa não produziram uma ligação direta. A lista contém nomes candidatos recuperados por hash. Essa ausência não exclui nomes abreviados, entradas em outros níveis nem recursos sem nome. O botão Consultar kits de roupa chama rpf9 catalogue peds no arquivo superior e filtra o TSV pelo campo de pesquisa. Não identifica a roupa equipada em tempo real.
