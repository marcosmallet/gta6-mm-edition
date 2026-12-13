# Viabilidade

| Etapa | Classificação | Limite |
|---|---|---|
| Examinar RPF9 por nome, hash e classe | Confirmada por código do OpenRage | Requer arquivos acessíveis e contexto compatível |
| Identificar camiseta, material, UV e variantes | Parcialmente verificada | O PSO contém oito relações de máscara. Faltam validar UV e aplicação no personagem. Ver MASK_912.md |
| Editar uma imagem de teste | Ver [relatório local](TEST_REPORT.md) | O PNG demonstra somente o processamento de imagem |
| Ler e substituir textura 2D TTPF PS5 | Testada em cópia local, experimental para a peça | A entrada 912 é uma máscara BC7 compartilhada |
| Reconstrução de arquivo com tabela alterada para uso direto | Não suportada | O projeto declara rejeição pelo jogo |
| Carregar a peça no PS5 | Bloqueada por dependência externa | Falta um mecanismo compatível verificado |
| Usar fotografias definitivas | Pendente | Aguardar teste sintético e restauração no console |

A [documentação da versão](https://github.com/ragetools/openrage/blob/v0.2.0/README.md#L171-L175) distingue a escrita de um arquivo da sua aceitação. O [teste de mods](https://github.com/ragetools/openrage/blob/v0.2.0/crates/io/or-io/tests/gta6_mods.rs#L47-L90) inclui recusa de arquivo PS5 sem o contexto correto. Isso não comprova o carregamento nem impede toda leitura. O [PR 17](https://github.com/ragetools/openrage/pull/17) é histórico de desenvolvimento, não evidência de execução.

Para decidir se uma estampa pode ser isolada, comparar o mapa de cor e o alfa com as referências do modelo. Suspender a edição se a região tocar uma máscara compartilhada, se a variante azul apontar para o mesmo recurso sem isolamento ou se a textura depender de canais cuja semântica não foi determinada.
