---
name: publicar-fila-ml
description: Publica no Mercado Livre (Ruby Auto Peças), pela API oficial, todos os itens pendentes da fila ~/.claude/ml-fila/ criada pela skill fila-anuncio-ml, um por vez e sem pedir "pode publicar" por item (o preço guardado na fila é a autorização), e no fim entrega a lista com os links dos anúncios. Use quando o usuário pedir "publica a fila", "sobe a fila", "processa a fila do ML", "publica os pendentes". Triggers: /publicar-fila-ml.
---

# Publicar a fila do ML (API oficial)

Sem navegador: nada de Chrome no ML (termos do site proíbem automação em área logada). Pré-requisito: token do ML guardado na planilha + senha individual neste PC (`../publicar-anuncio-ml/references/api-setup.md`). Se `ml_api.py me` falhar por configuração/token, **parar** e passar os passos ao usuário; não pedir chave nem senha no chat.

**Ler antes:** `../publicar-anuncio-ml/SKILL.md` e `references/api-payload.md`. Cada item segue esse passo a passo, com as diferenças abaixo.

## Modo fila (diferenças em relação à publicar-anuncio-ml)
- **Autorização**: o item estar na fila com preço é o "pode publicar". Não esperar confirmação por item. Antes de começar, mostrar a lista (nº, título, preço) e fazer UMA confirmação geral: "publico estes N?". Só prosseguir com o sim. Se o usuário já pediu "publica a fila" deixando claro que é para valer, a lista serve de resumo.
- **Dados** vêm da pasta do item: `pacote.md`, `item.json` (preço, fotos na ordem, SKU, categoria) e os arquivos de API `payload.json`, `descricao.txt`, `compat.json` (gerados na entrada na fila). Faltando algum, montá-los agora a partir do `pacote.md` conforme api-payload.md. Nada é perguntado ao usuário durante o item.
- **Fotos**: `pictures` com exatamente `item.json.fotos` (já tratadas e conferidas), na ordem; preencher `pictures` do `payload.json` com os ids. Arquivo faltando: item `erro` ("foto N não encontrada").
- **Vídeo**: a API não aceita arquivo. Se `item.json.video` tiver caminho, listar o item no relatório final em "anexar vídeo no painel (manual)".
- **Padrão da loja** e regras fixas da publicar-anuncio-ml continuam (Premium, **frete grátis SEMPRE por conta do vendedor**, retirada, Flex, garantia 1 mês (30 dias), Usado de verdade, sem garantia na descrição).
- **Conferência antes de publicar** (sem esperar o usuário): `validate` com `"valido": true`; título/family_name igual ao do pacote; condição Usado; preço igual ao do item; SKU igual ao do item; fotos = nº do item; linha da planilha existe e sem duplicata. Divergência que não consiga corrigir: não publicar, marcar `erro` com o motivo e seguir.
- **Ritmo**: uma publicação por vez, pausa de 15 a 30 s entre itens (o ML alerta que ações em massa podem gerar sanções) e no máximo 20 itens por rodada sem novo OK do usuário. Nunca em paralelo.

## Loop
Para cada pasta `pendente` em ordem de NNN:
1. `status` = `em-andamento` no `item.json`.
2. `pictures` → `validate` → conferência → `publish --yes` → `description` → `compat` → `flex` → `get`.
3. Sucesso (publicado, `compat` com contagem > 0, sem `incomplete_compatibilities`): completar a linha da planilha (`planilha.md` B: Peça = título final, Preço, Link = `permalink`, Cadastrado por = o vendedor do `config.json`) e gravar `status: publicado`, `link`, `id`.
4. Criado mas com pendência (envio fora de me2 / `not_specified` — trocar categoria conforme `publicar-anuncio-ml`, compat falhou, Flex negado, pausado, moderação): `status: publicado-pendencia`, `link` e `erro` com o que falta; seguir. O usuário decide.
5. Falha antes de criar: `status: erro` + motivo curto; seguir.
6. **Parar toda a fila** em 401/403 de autorização (token/app), 429 persistente ou aviso do ML sobre a conta: avisar e esperar o usuário. O item em curso volta a `pendente` (ou `em-andamento` se já criado: ver abaixo).

Itens `em-andamento` de uma execução interrompida: procurar o SKU em `~/.config/ml-api/publicados.log` e fazer `get` do id; se existe, completar as etapas que faltam (descrição, compat, Flex, planilha) em vez de criar de novo; se não existe, voltar a `pendente`. O `publish` procura o SKU na conta inteira do ML e recusa se já existir, então um segundo `publish` do mesmo item não duplica (nem se outro PC já tiver publicado).

## Relatório final (obrigatório)
Tabela com todos os itens da rodada:
| nº | título | preço | status | link |
Depois, em poucas linhas: quantos publicados, pendências e erros com o motivo, suposições que ficaram (lado, posição, origem...), vídeos a anexar à mão, e confirmar que as linhas da planilha foram fechadas. Links em texto puro.
