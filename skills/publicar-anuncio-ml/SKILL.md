---
name: publicar-anuncio-ml
description: Publica no Mercado Livre (Ruby Auto Peças), pela API oficial, o anúncio montado pela skill anuncio-ml (título, ficha técnica, OEM, compatibilidade, descrição, fotos tratadas). Valida sem criar, mostra o resumo e NUNCA publica sem o "pode publicar" do usuário. Use quando o usuário pedir "cria o anúncio no ML", "publica esse anúncio", "sobe esse anúncio", logo depois de ter o pacote do anúncio-ml. Triggers: /publicar-anuncio-ml.
---

# Publicar anúncio no Mercado Livre (API oficial)

**Não usar o navegador para publicar nem para mexer no painel do ML**: os termos do site (cláusula 12) proíbem sistemas automatizados, inclusive de IA, em áreas logadas, e os termos da API (cláusula 7.6) proíbem robôs/scraping no site. Tudo aqui é pela API, com o script `scripts/ml_api.py`.

Pré-requisito: o token do ML fica guardado no Apps Script da planilha e cada PC usa a senha individual de `~/.config/planilha-ruby/config.json` (ver `references/api-setup.md`). Se `ml_api.py me` responder erro de configuração/token, **parar** e passar ao usuário a seção correspondente desse arquivo; não tentar criar app, abrir o DevCenter nem pedir chave/senha no chat.

**Antes de montar, ler `references/api-payload.md`** (ordem das chamadas, formatos de payload, compatibilidade, Flex, erros). Fechamento da planilha: `../anuncio-ml/references/planilha.md` seção B (essa parte usa a planilha do Google, não o ML).

## Regras fixas
- Fotos: subir a lista final do pacote (saída do `tratar_fotos.py`, já conferidas), **na ordem do usuário e todas**, 1ª = capa, via `pictures`. Máx. por categoria em `max_pictures_per_item`; se o pacote tiver mais, avisar antes (nunca cortar em silêncio). Não editar nem tratar de novo aqui. **Antes do `pictures`, abrir (Read) cada arquivo da lista, confirmar que a quantidade bate com o que o usuário mandou e que NENHUMA é foto de papel/anotação com medidas** (isso já foi publicado por engano); se faltar foto ou sobrar papel, parar e corrigir antes de subir.
- **Nunca rodar `publish --yes` sem o "pode publicar" do usuário** depois do resumo. Preço: o que o usuário disser; se não deu, perguntar.
- **Padrão da loja, sem perguntar:** Premium (`gold_pro`); **frete grátis SEMPRE, por conta do vendedor (`shipping.free_shipping: true`), nunca frete pago pelo comprador, sem perguntar**; retirada pessoalmente; Flex ativado; garantia do vendedor 30 dias (1 mês). O que o `validate` ou a categoria não permitir: seguir a resposta da API e dizer no resumo.
- **Condição Usado de verdade.** Categoria que só aceita Novo: parar e avisar. Não publicar peça usada como nova.
- **CX/SKU**: `CX0X <código da planilha>` (ex.: `CX06 V002-008`) idêntico no `SELLER_SKU` e na última linha da descrição; nunca só `CX0X`. Linha já reservada pelo `anuncio-ml`; sem linha reservada, reservar antes (planilha.md seção A).
- Descrição: template do `anuncio-ml`, SEM menção a garantia, sem emojis.
- Não inventar lado/posição/compatibilidade; o que não foi confirmado é suposição e deve ser dito. Sem OEM confirmado, não enviar o atributo.
- **Categoria tem que aceitar Envios do Mercado Livre (me2).** Categorias como "Revestimentos > Outros" (MLB458445) deixaram anúncios com `shipping.mode not_specified` ("combinar a entrega com o vendedor", sem etiqueta nem Flex), mesmo com `free_shipping: true`. No passo 2 preferir categoria específica (ex.: Revestimentos do Painel MLB458443, Revestimentos de Console MLB459340, Pilares, Bandeja de Bateria) e evitar "Outros". Depois do `get` (passo 5) conferir `shipping.mode == me2`, `logistic_type xd_drop_off` e tag `self_service_in`; se vier `not_specified`, trocar a categoria no próprio anúncio (`api PUT /items/ITEM` com `{"category_id":"<ID>"}`, funciona sem republicar), rodar `flex ITEM` de novo e reconferir; conferir também se a compatibilidade continua gravada. Anúncio fora de me2 não é "pronto".
- Uma publicação por vez; nunca em paralelo. O `publish` procura o SKU na conta inteira do ML (qualquer PC/vendedor, qualquer status) e recusa se já existir (anúncio duplicado é moderado). Recusou: avisar o usuário com os ids encontrados; `--force` só com o OK dele (ex.: republicar depois de finalizar o antigo).

## Resposta ao usuário: curta
Resumo antes de publicar e relatório depois saem enxutos (ver "Formato fixo, curto" na skill anuncio-ml): título, preço, link e no máximo uma linha de alerta. Sem narrar cada chamada da API.

## Passo a passo
1. `ml_api.py me` (confirma conta e formato `user_product_seller`).
2. Categoria e atributos obrigatórios (api-payload.md, passo 2).
3. `pictures` → `payload.json` → `validate` até `"valido": true`.
4. **Resumo ao usuário**: título (family_name), categoria, preço, condição, garantia, frete/retirada/Flex, SKU, nº de fotos, compatibilidade (N modelos×anos), o que foi suposição, o que o `validate` apontou. Conferir que a linha do SKU existe e não está duplicada na planilha (planilha.md B.1). Esperar "pode publicar".
5. `publish --yes` → `description` → `compat` → `flex` → `get`. Conferir envio (`shipping.mode me2` + `self_service_in`, ver regra de categoria acima). Relatar `status`, `sub_status`, `tags` e `created_compatibilities_count`. Anúncio criado mas com `incomplete_compatibilities`, pausado ou com erro em compat/flex **não é "pronto"**: dizer o que falta.
6. Vídeo (se houver): avisar que o usuário anexa no painel do ML por conta própria (a API não aceita arquivo).
7. Fechar a planilha (planilha.md B): Peça = título final, Preço, Link = `permalink`, Cadastrado por (W) = o vendedor do `config.json` (o dono da senha configurada, ver `planilha-api-setup.md`); mostrar os valores gravados.

## Se o usuário trocar o código
Corrigir planilha, SKU e linha CX da descrição; no anúncio já publicado, pela API: `api PUT /items/ITEM` (atributo SELLER_SKU) e nova descrição. Edição por API segue as mesmas regras de validação.

## Modo fila
Ver `fila-anuncio-ml` e `publicar-fila-ml`. O preço guardado na fila substitui o "pode publicar" por item.

## Não usar mais
`references/ritmo-e-armadilhas.md` descreve o fluxo antigo pelo navegador; fica só como histórico, não seguir.
