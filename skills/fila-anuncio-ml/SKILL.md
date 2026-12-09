---
name: fila-anuncio-ml
description: Fila de anúncios do Mercado Livre da Ruby Auto Peças. Adiciona peças à fila (gera o pacote com a skill anuncio-ml e guarda com preço, fotos e vídeo em ~/.claude/ml-fila/), lista, edita, reordena e remove itens. Use quando o usuário mandar código de peça + fotos + preço para "colocar na fila", "enfileira", "adiciona na fila", "ver a fila", "tira da fila", "muda o preço do item X da fila". A publicação em si é da skill publicar-fila-ml. Triggers: /fila-anuncio-ml.
---

# Fila de anúncios ML

A fila fica em `~/.claude/ml-fila/`. Cada item é uma pasta `NNN-<codigo-sem-hifen>/` com:
- `pacote.md`: o pacote COMPLETO da skill `anuncio-ml` (título, campos, características, OEM, compatibilidade, descrição, envio, CX/SKU).
- `item.json`: `{"status":"pendente","preco":123.9,"fotos":["/caminho/1.jpg",...],"video":null,"cx":"CX06","sku":"CX06 V002-008","titulo":"...","link":null,"erro":null,"criado":"AAAA-MM-DD"}`

- Para a API (gerados na entrada na fila, formatos em `../publicar-anuncio-ml/references/api-payload.md`): `payload.json` (sem fotos; elas são enviadas na publicação), `descricao.txt` e `compat.json`. Com a API configurada, rodar também `ml_api.py api GET /categories/<ID>` para confirmar categoria e que aceita Usado; categoria que só aceita Novo = avisar o usuário antes de enfileirar.

Status: `pendente` → `em-andamento` → `publicado` | `publicado-pendencia` | `erro`. A publicação é pela API (sem navegador).

## Adicionar item
Entrada: código da peça, fotos (na ordem), CX0X, **preço** e, opcional, caminho do vídeo mp4.
1. **Sem preço, perguntar.** O preço na fila é a autorização para publicar sem nova confirmação, então tem que ser o que o usuário disse (a faixa do anuncio-ml é só referência).
2. Executar o fluxo da skill `anuncio-ml` inteiro (inclui reservar a linha na planilha, pesquisa, pacote). Respeitar as regras de fotos dela (ordem do usuário, todas; foto de papel com peso/medidas fica fora). O usuário pode mandar as fotos **brutas** direto na conversa: salvar os anexos com `../anuncio-ml/scripts/extrair_anexos.py` e tratar com `../anuncio-ml/scripts/tratar_fotos.py` (ver `../anuncio-ml/references/fotos.md`) usando `--saida <pasta do item>/fotos/`, e conferir cada resultado contra a bruta. Foto tratada com defeito (pedaço comido, resto de fundo) é resolvida com o usuário ANTES de gravar o item como `pendente`, porque a fila publica sem nova confirmação.
3. Gravar a pasta do item (próximo NNN = maior existente + 1, 3 dígitos) com `pacote.md` e `item.json`. Fotos: a lista `fotos` do JSON que o script devolveu (caminhos absolutos em `<item>/fotos/`, na ordem); conferir que existem. Fotos que já vieram tratadas entram pelo mesmo comando em `--manter`, para ficarem numeradas na mesma pasta.
4. Mostrar o pacote, as fotos tratadas e as suposições (como o anuncio-ml faz) e dizer a posição na fila. O usuário pode corrigir antes de publicar: editar `pacote.md`/`item.json`.

## Listar
Tabela: nº, código, título, preço, CX/SKU, status, link (se publicado). Ler os `item.json`.

## Editar / reordenar / remover
Editar preço, fotos, título etc. no `item.json`/`pacote.md` (só itens `pendente` ou `erro`). Reordenar = renomear o prefixo NNN. Remover = apagar a pasta, só quando o usuário pedir, e avisar que a linha reservada na planilha continua lá.
Itens `publicado` não mexem; para corrigir o anúncio no ar, usar a skill publicar-anuncio-ml.

## Publicar
Não publica aqui. Quando o usuário quiser, usar `publicar-fila-ml`.
