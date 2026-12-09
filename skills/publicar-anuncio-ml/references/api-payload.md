# Montar e enviar o anúncio pela API

Script: `scripts/ml_api.py` (ver `--help`). Pastas de trabalho em `~/.claude/ml-fotos/<codigo>/` ou na pasta do item da fila.
Não há ambiente de teste no ML: **tudo que é criado fica público**. Testar só com `validate` (não cria nada). Nunca publicar "anúncio de teste".

## Ordem
1. `me` → anotar `modelo_user_products` (define o formato do payload, abaixo).
2. Categoria: `api GET "/sites/MLB/domain_discovery/search?q=<peça+modelo>"` (confirmar o endpoint na doc se vier 404). Depois `api GET /categories/<ID>` e conferir `settings.item_conditions` contém `used`, `listing_allowed: true` e `max_title_length`; e `api GET /categories/<ID>/attributes` para os atributos obrigatórios (tags `required`).
3. Fotos: `pictures <foto1> <foto2> ...` na ordem do usuário (capa primeiro) → `picture_ids`.
4. Montar `payload.json` (modelos abaixo) e rodar `validate payload.json`. Corrigir até `"valido": true`.
5. Resumo ao usuário (ou, na fila, conferência automática) → **só então** `publish payload.json --yes`.
6. Com o `id` devolvido, na ordem: `description ITEM descricao.txt`, `compat ITEM compat.json`, `flex ITEM`, depois `get ITEM` e ler `status`, `sub_status`, `tags` (`incomplete_compatibilities` = faltou compatibilidade; `moderation_penalty`; qualidade de imagem).
7. Planilha: fechar a linha como em `anuncio-ml/references/planilha.md` seção B (link = `permalink`).

## Confirmado na conta real (2026-11-11, só leitura)
- Conta `RUBYAUTOPECAS` (id 3691434346): tag `user_product_seller` = **modelo novo** (sem `title`, com `family_name`).
- `GET /sites/MLB/domain_discovery/search?q=...` funciona e devolve `category_id`, `category_name`, `domain_id` (ex.: "chicote principal nissan versa" → MLB431130 Instalações Elétricas, domínio MLB-VEHICLE_WIRE_HARNESSES). Conferir sempre a categoria sugerida antes de usar.
- `GET /sites/MLB/listing_types`: Premium = `gold_pro`, Diamante = `gold_premium`, Clássico = `gold_special`.
- Categoria MLB431130: aceita `used`; `immediate_payment: required`; atributos obrigatórios `BRAND`, `PART_NUMBER`, `VEHICLE_TYPE` (Carro/Caminhonete = `11377043`); existem `OEM` (multivalorado), `MODEL`, `SELLER_SKU`; `ITEM_CONDITION` Usado = `2230581`. Outras categorias variam: ler `/categories/<ID>/attributes` de cada uma.
- **Atenção:** `/users/me` mostra `mercadoenvios: "not_accepted"`. Frete grátis e Flex dependem de Envios no Mercado Livre (me2). O `validate` do primeiro anúncio vai dizer se isso bloqueia; se bloquear, avisar o usuário (é configuração da conta dele no ML, não algo para contornar).

## Primeiro anúncio real pela API (teste MLB7979936908, 2026-11-11): o que mudou no guia
- **Frete grátis e retirada NÃO vêm sozinhos.** Enviar no payload `"shipping": {"free_shipping": true, "local_pick_up": true}` (ou `PUT /items/ID` com o mesmo bloco depois). O `mode me2`, `xd_drop_off` e Flex vêm pela conta. Conferir no `get`: `free_shipping` e `local_pick_up` true e tag `self_service_in`.
- **Flex:** `flex ITEM` devolve 204 (ok).
- **Compatibilidade no modelo novo NÃO usa `/items/ID/compatibilities`** (400 "has User Product compatibilities"). Usar `user_product_id` do `get` e:
  - **copiar de um anúncio da loja com o mesmo veículo** (caminho que funcionou): `api POST /user-products/<UP_NOVO>/compatibilities/copy-paste` com `{"domain_id":"MLB-CARS_AND_VANS","category_id":"<categoria da peça>","user_product_id":"<UP_ORIGEM>","item_id":null,"extended_information":true}`; conferir com `GET /user-products/<UP>/compatibilities?main_domain_id=MLB-CARS_AND_VANS` (precisa do `main_domain_id`).
  - Por família (marca/modelo/ano em texto) devolveu "No products were found": os produtos são ids de catálogo (ex.: `MLB19593848` "Peugeot 308 2012 2.0 Allure Flex 5p BR"); para peça nova de outro veículo, achar os ids em `catalog_compatibilities/products_search` (ainda não explorado) ou copiar de anúncio parecido.
- O ML **reescreve o título** a partir de `family_name` + atributos (ex.: "… 9680477080 Teste Esquerdo"); o que sai é o título final para a planilha.
- Planilha: `planilha_api.py reservar` → publicar → `planilha_api.py fechar` (sem Chrome).
- Anúncio duplicado do mesmo código só com autorização explícita do usuário (foi um teste, que ele exclui).

## Aprendido em 2026-11-11 (leitura de anúncios reais da loja + validate)
- **Não existe rascunho nem link de prévia na API.** `validate` não cria nada e não devolve link; só `publish` cria (e aí é público). Para "ver como ficou" antes: mostrar o payload/resumo e as fotos no chat.
- **Peso e medidas da embalagem** são atributos: `SELLER_PACKAGE_LENGTH` (comprimento), `SELLER_PACKAGE_WIDTH`, `SELLER_PACKAGE_HEIGHT` (formato `"74 cm"`) e `SELLER_PACKAGE_WEIGHT` (`"540 g"`). No papel das fotos: L = largura, P = profundidade/comprimento, A = altura.
- **Envio:** anúncios reais da loja têm `shipping.mode me2`, `logistic_type xd_drop_off`, frete grátis, retirada e tag `self_service_in` (Flex). Não é preciso enviar o bloco `shipping`; o ML aplica pelo cadastro da conta.
- **`validate` devolve HTTP 400 mesmo sem erro**: a conta só tem o aviso `shipping.lost_me1_by_user` (sem ME1, normal). O script considera válido quando não há causa `type: error`.
- Categoria de braço de limpador: MLB63583 (domínio MLB-VEHICLE_WINDSHIELD_WIPER_ARMS). Atributos: `SIDE_POSITION` Esquerdo `364128` / Direito `364127`, `MATERIAL` Metal `112648`, `INCLUDES_WIPER_BLADE` Não `242084`, `COLOR` texto livre, `OEM` e `PART_NUMBER` iguais ao código.
- Antes de criar qualquer anúncio: conferir na planilha se o código já foi publicado (anúncio duplicado é moderado).

## Payload (modelo atual, vendedor com `user_product_seller`)
Sem `title`; o nome vai em `family_name` (limite = `max_title_length` da categoria). Usar o mesmo texto do TÍTULO do pacote.
```json
{
  "family_name": "Moldura Inferior Coluna Direção Nissan Versa 484709lh1a",
  "category_id": "MLB....",
  "price": 79.0,
  "currency_id": "BRL",
  "available_quantity": 1,
  "buying_mode": "buy_it_now",
  "listing_type_id": "gold_pro",
  "pictures": [{"id": "PIC-1"}, {"id": "PIC-2"}],
  "shipping": {"free_shipping": true, "local_pick_up": true},
  "sale_terms": [
    {"id": "WARRANTY_TYPE", "value_name": "Garantia do vendedor"},
    {"id": "WARRANTY_TIME", "value_name": "30 dias"}
  ],
  "shipping": {"mode": "me2", "free_shipping": true, "local_pick_up": true},
  "attributes": [
    {"id": "ITEM_CONDITION", "value_id": "2230581"},
    {"id": "BRAND", "value_name": "Nissan"},
    {"id": "MODEL", "value_name": "Versa"},
    {"id": "PART_NUMBER", "value_name": "484709LH1A"},
    {"id": "OEM", "value_name": "48470-9LH1A"},
    {"id": "VEHICLE_TYPE", "value_id": "11377043"},
    {"id": "SELLER_SKU", "value_name": "CX12 V001-057"}
  ]
}
```
- Vendedor **sem** a tag (modelo antigo): trocar `family_name` por `"title"` e acrescentar `"condition": "used"`.
- `ITEM_CONDITION` Usado = `2230581` (Novo `2230284`); confirmar em `/categories/<ID>/attributes`. Se a categoria só aceitar Novo, **parar e avisar**: publicar peça usada como nova é anúncio enganoso (o ML proíbe e pune), não contornar.
- Premium = `gold_pro`; confirmar em `/sites/MLB/listing_types` se o validate reclamar.
- `SELLER_SKU` (CX + código da planilha) é o que o script usa para recusar duplicados.
- Atributos obrigatórios variam por categoria (ficha técnica do pacote: cor, lado, origem etc.): mapear do pacote para os `id`s que `/categories/<ID>/attributes` devolve. Não inventar valor; o que não souber, não enviar.
- O que o `validate` devolver sobre frete grátis / retirada: seguir a resposta. Frete grátis pode ser obrigatório acima de certo preço (tag `mandatory_free_shipping`).

## Descrição
Texto puro do template (`anuncio-ml/references/template-descricao.md`) salvo em `descricao.txt`, sem emojis e sem menção a garantia. Vai em chamada separada depois do `publish`.

## Compatibilidade (autopeça: obrigatória, senão o anúncio é pausado)
`compat.json`, por família de produtos (marca/modelo/ano), uma entrada por modelo e lista de anos; `creation_source` é obrigatório:
```json
{
  "products_families": [{
    "domain_id": "MLB-CARS_AND_VANS",
    "creation_source": "DEFAULT",
    "attributes": [
      {"id": "BRAND", "value_name": "Nissan"},
      {"id": "MODEL", "value_name": "Versa"},
      {"id": "YEAR", "value_name": "2016"}
    ],
    "restrictions": [{"attribute_id": "POSITION", "attribute_values": [{"values": [{"value_id": "...", "value_name": "..."}]}]}]
  }]
}
```
- Uma `products_families` por ano (ou usar `value_ids` onde a doc permitir); máx. 200 produtos por chamada e 10 famílias por chamada; limite de 100 requisições/min do app.
- Posição só se a categoria exigir (`restrictions_status`/`restrictions_required` no dump `GET /catalog/dumps/domains/MLB/compatibilities`); valores válidos em `GET /catalog_compatibilities/restrictions/values?main_domain_id=MLB-CARS_AND_VANS&secondary_domain_id=<dominio da peça>`.
- A resposta traz `created_compatibilities_count`; conferir contra o que se esperava. Zero ou erro = não considerar publicado "completo".
- Compatibilidade vem de fontes confiáveis (regra do `anuncio-ml`); o ML pune compatibilidade errada (reclamações por incompatibilidade afetam reputação).

## Flex
`flex ITEM`. 403 "item down" = categoria/anúncio não oferece Flex: avisar, não insistir.

## Vídeo
A API não aceita arquivo de vídeo (YouTube foi desativado; o recurso atual é Clips). Quando o item tiver vídeo, avisar o usuário no relatório para anexar **ele mesmo** no painel do ML depois (esse passo não é automatizado).

## Erros e ritmo
- 429: o script já espaça e tenta de novo; se persistir, parar e avisar. Nunca paralelizar publicações.
- Erro 4xx do `publish`: nada foi criado; corrigir pelo texto do erro. Se um `publish` retornar erro de rede após enviar, conferir `get`/lista de anúncios antes de repetir (evitar duplicado).
- Mensagens automáticas a compradores e alterações em etiquetas de envio são proibidas pelo ML: este fluxo não faz nenhuma das duas.

## Compatibilidade: como fazer hoje (aprendido em 2026-11-12, V003-010)
- `POST /catalog_compatibilities/products_search/chunks` foi **descontinuado em 15/07/2026**: ignora `offset`, `limit` e filtros e devolve sempre as mesmas 50 versões. Não varrer o catálogo por ele (já foi tentado e perdeu ~40 min).
- `/products/search?domain_id=MLB-CARS_AND_VANS&q=...` responde, mas não achou versões por nome.
- **Dicionário local `references/catalogo-veiculos.json`** (id de catálogo -> nome, ex.: `MLB7863886` = "Citroën C3 2015 1.5 Origine Flex 5p BR"), colhido de `GET /user-products/<UP>/compatibilities?main_domain_id=MLB-CARS_AND_VANS` dos anúncios da loja (~480 versões). Usar só como tabela de IDs: filtrar por nome/ano/motor conforme a lista **aprovada pelo usuário, de fonte confiável**; nunca copiar a seleção de outro anúncio. Faltando uma versão, achar o id num anúncio da loja que a tenha e acrescentar ao arquivo.
- Gravar: `POST /user-products/<UP>/compatibilities` com `{"domain_id":"MLB-CARS_AND_VANS","category_id":"<cat>","products":[{"id":"MLB..."}]}` (funciona, acrescenta). Conferir com `GET` e comparar `created_compatibilities_count`.

## Trocar descrição de anúncio já publicado (2026-12-09)
- `description ITEM` faz POST e devolve 400 se o anúncio já tem descrição. Para trocar: `api PUT /items/ITEM/description` com `{"plain_text": "..."}` (200) e conferir com `api GET /items/ITEM/description`.
- Anúncio finalizado/`under_review` com `sub_status forbidden` (ex.: categoria errada) não aceita `PUT category_id` (`item.category_id.not_modifiable`): o caminho é anúncio novo na categoria certa (mesmos picture ids servem) e deixar o antigo.
