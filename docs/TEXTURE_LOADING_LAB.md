# Laboratório independente de ciclo de vida de texturas

Componente: `backend/texture_lab.py` (CPU, biblioteca padrão, recursos
sintéticos). Modela o ciclo que um provedor nativo precisaria sustentar:
carregar DDS BC7 validado pelo Texture Bridge, associar textura a slot de
material, alternar original/personalizada, servir os nove mipmaps, cache
com orçamento e descarte LRU de inativas, slot de controle imutável
(azul-marinho 674), restauração verificada por hash e diagnóstico JSON.

`run_lifecycle(original, custom, control, cycles)` exercita
alternância/restauração repetidas e confirma preservação do controle e
estado final restaurado. Evidência D: prova de conceito em aplicação
própria. Não é integração com o GTA VI nem prova de compatibilidade no PS5;
o provedor `standalone-lab` do Bridge é o único `available` exatamente por
este alcance.
