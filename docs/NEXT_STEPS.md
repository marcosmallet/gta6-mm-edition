# Próximas evidências (27/12/2026)

Estado atual em [STATUS.md](STATUS.md); fila priorizada em
[DEVELOPMENT_BACKLOG.md](DEVELOPMENT_BACKLOG.md). A integração nativa
segue bloqueada (`native_ready=false`); manter as integrações de
console bloqueadas conforme os [critérios de homologação](ps5-validation-gate.md).

1. Rodar a correlação MaskFlags (`backend/mask_flags.py`) sobre a exportação local das 11.171
   peças (só agregados; ver [MASK_FLAGS_CORRELATION.md](MASK_FLAGS_CORRELATION.md));
   sem a tabela, reavaliação de provedores a cada mudança
   documentada das issues monitoradas.
2. Acompanhar ShadowMountPlus #239/#237/#245 e kraken-mount #130 na
   fonte primária; reavaliar provedores e a matriz pontuada a cada
   mudança documentada de compatibilidade. Evitar redirecionamento no
   pacote instalado e o teste global da entrada 912 (máscara compartilhada).
3. Ao surgir metadado novo, promover elos F→E/D da variante `4215264C`
   (kit/estado → drawable → LOD/slots/shader/UV) e hipóteses de canal
   somente com fonte registrada.
4. Exigir evidência independente de um carregador adequado ao PS5
   nativo e à versão exata 01.002.002, restauração prevista e
   autorização explícita antes de qualquer intervenção. Tratar foto
   RGB como experimental até provar o suporte do material; fotos
   privadas fora dos testes.
5. Higiene da suíte: marcar varreduras caras do marcador como
   `slow` (a suíte rápida soma 3h11) e diagnosticar os 2 testes
   joint-local que falharam na regressão semanal, sem afrouxar
   portões; dividir `backend/mask_flags.py` (ingestão × correlação)
   quando a tabela real chegar.
