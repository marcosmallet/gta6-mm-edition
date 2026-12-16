# Grafo de peças e texturas

O Material Studio usa `materials.sqlite3` no workspace já configurado. Ao primeiro acesso, uma transação cria a versão 1 com `PRAGMA user_version`. Os metadados iniciais vêm do [levantamento de referência](MATERIAL_RESEARCH.md). A abertura do painel não executa uma nova leitura do jogo. Esse recorte permanece disponível sem o HD quando o workspace está acessível. Miniaturas reais só aparecem com a origem de referência configurada e o recorte local disponível.

## Como consultar

| Operação | Uso |
|---|---|
| GET /api/materials | Lista o catálogo, metadados, referências e observações. O parâmetro opcional q aceita fragmentos de nome ou hash. |
| GET /api/materials/graph?texture=9AD9A9CD2697B2E7 | Devolve peças, chaves distintas e relações das fichas que referenciam a textura. O parâmetro usa 16 dígitos hexadecimais. |
| POST /api/materials/import | Importa o catálogo JSON em uma transação. Uma chave repetida rejeita o lote inteiro com HTTP 409. |
| POST /api/materials/notes | Acrescenta uma hipótese ou resultado à peça e devolve o catálogo atualizado. |

A tabela garments contém as fichas. Cada linha de edges tem ID estável, ficha de origem, nós de partida e destino, tipo, fonte, plataforma, versão, data, nível, confiança e observações. Os prefixos distinguem itens, variantes, modelos, materiais, máscaras por textura, registros UV, arquivos, entradas e mipmaps. As texturas são indexadas pelo destino da relação. A consulta inclui as outras relações da mesma ficha para contextualizar o impacto.

Um destino nulo marca um vínculo ainda desconhecido. Os dados de arquivo conferidos no PC são D. A tabela ETPF e a listagem do OpenRage confirmam os arquivos por duas leituras. Associação sugerida a personagem, variante e nome é E. Dados importados e ausentes são F. As anotações em notes não elevam o nível, não mudam o pacote e não habilitam operação externa. O grafo usa oito referências para a quinta máscara de Vice City, das quais só uma tem ficha completa. As quatro máscaras auxiliares têm apenas as fichas curadas no grafo. Consulte a auditoria para as contagens totais da tabela PSO.

## Catálogo sintético mínimo com material

```json
{
  "source": "Ensaio sintético 01",
  "platform": "PC",
  "version": "1",
  "items": [
    {
      "item_hash": "ABCDEF12",
      "texture_hash": "0011223344556677",
      "name": "Camiseta de laboratório",
      "category": "Camisetas",
      "variant": "Teste",
      "material": {
        "model": "camiseta.glb",
        "name": "Malha",
        "shader": "PBR",
        "roughness": "0.8",
        "uv_sets": "TEXCOORD_0"
      }
    }
  ]
}
```

Somente source, items e os três primeiros campos de cada ficha são obrigatórios. Cada ficha tem uma textura principal. A identificação de material por hash ou nome cria o vínculo de material com a textura. Campos de material são strings ou valores nulos. O campo file, se fornecido, aceita um nome simples com extensão. Os campos não abrem caminhos, URLs ou arquivos de modelo. Limites de 100 itens por importação, 500 fichas por workspace e 40 parâmetros de material por ficha. O identificador do item é único em todo o catálogo, inclusive entre plataformas. Para revisar dados de outra revisão com os mesmos hashes, use um workspace separado.

Exemplo de anotação local com até 1.000 caracteres, limitado a 50 registros por ficha. O campo kind aceita hypothesis ou experiment.

```json
{"item_hash":"4215264C","kind":"hypothesis","text":"Comparar orientação com marcadores assimétricos."}
```

## Validação e custo

Execute `rtk proxy .venv\Scripts\python.exe -m pytest -q tests/test_materials.py`. Os testes isolam o SQLite em pasta temporária e cobrem referências, persistência, validação, reversão do lote, metadados ETPF e transformação UV.

Em uma pasta temporária local, o banco inicial ocupou 57.344 bytes. A primeira chamada direta a catalog levou 13,12 ms incluindo criação. Nas 30 repetições seguintes, a mediana foi 1,10 ms. Para graph com a textura da branca, foram 1,22 ms de mediana em 30 chamadas após aquecimento. Essas medições excluem HTTP e renderização. O projeto não tinha grafo para comparação anterior.
