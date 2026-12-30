# Marcador unificado do slot 4 (orientação + canais + alfa)

Evidência D (ferramenta local, arte sintética). Uma única textura e uma única foto passam a responder às três perguntas — orientação UV, hipótese de canal e semântica do alfa — com as interações modeladas (alfa invertido apaga patches opacos; permutação de canais recolore os patches de alfa; UV rodada permuta as grades). Hipóteses seguem E; `native_ready=false`; alvo PPSA38500, 01.002.002, FW 13.60, entrada 1019, controle 674 intacto.

- Layout sem sobreposição: cantos de orientação (18% do lado, alfa 255), grade 3×2 de canais em (0.23, 0.2, 0.77, 0.5) (alfa 255) e grade 6×2 de alfa em (0.08, 0.56, 0.92, 0.82) (linha azure em alfa decrescente em u, para o ajuste espacial/local não absorver o sinal do alfa: margem 4,62 → 7,94 sob gamma 0,5 + sombra local 0,7); DDS BC7 sRGB 1024×1024, 9 mipmaps (1398244 bytes), read-back dos 22 centros (mips ≥ 64) com erro máximo 1 (tolerância 1). Não entra no M&M Pack v2.
- Classificador conjunto sobre 560 combinações (8 transformações × 10 canais × 7 alfas), pipeline assumido canal → alfa sobre a base → sombreamento, com sombreamento e cor de base ajustados por mínimos quadrados em cada combinação. Recusas: `incompatible` (melhor RMSE > 20 ou faixa dinâmica < 40) e `ambiguous` (margem < 6 RMSE), com resolução por dimensão registrada à parte.

## Separabilidade sintética (subconjunto representativo)

Arnês de 128 combinações (8 transformações × canais direto/cinza/máscara R/perm_grb × alfas ignorado/blend sRGB/blend linear/invertido, base 225/228/230, sombreamento 0,8): 96 classificadas por inteiro, 32 ambíguas só dentro da família direta/tint (transformação e alfa decididos), transformação resolvida em 128/128 e alfa resolvido em 128/128.

## Auto-teste sintético (foto em perspectiva)

- Sessão: `ready_for_review`; melhor combinação `identity` + `slot4_direct_rgb` + `alpha_blend_srgb` (RMSE 0.448, margem 1.18, ambiguidade de família: true).

Uma observação autorizada futura precisa de uma troca de textura e uma foto com quadrilátero geométrico, em vez de três marcadores — e nenhuma dimensão é assumida para classificar as outras. Até lá, hipóteses seguem E e a integração nativa ainda não implementada.
