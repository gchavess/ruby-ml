# Modelo da mensagem final do lote (formato que o usuário aprovou, 2026-11-30)

Quando o usuário pedir "me entregue em formato de mensagem" (ou ao fechar um lote), entregar **um texto único, pronto para copiar e colar no WhatsApp**, neste molde. Sem tabela, sem markdown de link, sem alertas no meio.

```
Anúncios novos no Mercado Livre (Ruby Auto Peças) - CX20 ✅

1) Quebra Sol Direito Espelho Original Renault Sandero 2022 - R$ 109
https://produto.mercadolivre.com.br/MLB-5634386857

2) Quebra-sol Esq Espelho Renault Sandero 2015 A 2022 Original - R$ 138
http://produto.mercadolivre.com.br/MLB-8078918074-quebra-sol-esq-espelho-renault-sandero-2015-a-2022-original-_JM

3) Caixa Filtro De Ar Renault Sandero Logan 1.6 2017 A 2020 - R$ 229
http://produto.mercadolivre.com.br/MLB-5634412467-caixa-filtro-de-ar-renault-sandero-logan-16-2017-a-2020-_JM
```

Regras:
- Primeira linha: `Anúncios novos no Mercado Livre (Ruby Auto Peças) - CX<NN> ✅` (CX do lote/zip).
- Um item por bloco, numerado `N) `, separados por linha em branco: linha 1 = `<título publicado> - R$ <preço>` (sem centavos se for inteiro); linha 2 = link puro (URL, sem markdown, sem texto de âncora).
- Mesma ordem dos anúncios do zip/lote. O título é o publicado de fato (conferir no ML), não o rascunho.
- Anúncio não publicado ainda: não entra na lista; avisar numa linha fora do bloco copiável.
- Anúncio publicado SEM frete grátis (exceção pedida pelo usuário, ex.: V003-074 a R$ 49): na linha do título, acrescentar ` - sem frete grátis` depois do preço. Isso aparece DENTRO da mensagem (pedido do usuário, 2026-12-01). Anúncio com frete grátis não leva nada.
- Observações (alertas, pendências, dúvidas) ficam FORA da mensagem, em até 3 linhas depois dela. A mensagem em si é só título, preço e link.
