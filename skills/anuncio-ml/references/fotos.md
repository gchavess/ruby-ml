# Tratamento das fotos (fundo branco + centralizar)

O vendedor manda a foto **bruta** (peça na bancada, no chão, na mão). O script `scripts/tratar_fotos.py` tira o fundo na API do PhotoRoom, recorta na peça, centraliza em fundo branco 1500x2000 (padrão da loja) e salva `1.jpg`, `2.jpg`... na ordem recebida. Esse script é a ÚNICA edição permitida nas fotos; nada de recorte, filtro ou ajuste à mão.

## O que fazer com cada foto
Olhar todas antes de rodar e classificar:

| Foto | Destino |
|---|---|
| Bruta, com fundo (bancada, chão, mão, parede) | tratar |
| Já tratada (nome `Photoroom_*`, já em fundo branco/transparente, ou o usuário disse que já tratou) | `--manter` (não gasta crédito, não roda de novo) |
| Close que enche o quadro: código gravado, etiqueta, detalhe de conector/presilha | `--manter` (não há fundo para tirar; tratar estraga) |
| Papel/anotação com peso e medidas | fora do comando e fora do anúncio (só ler os valores) |

Cor, nº de presilhas, código gravado e estado visual são lidos nas **brutas**, antes do tratamento.

## Fotos mandadas direto na conversa (entrada padrão)
O vendedor anexa as fotos brutas no chat. Elas chegam só como imagem, sem caminho de arquivo, então primeiro salvar em disco:
```bash
python3 scripts/extrair_anexos.py --saida ~/.claude/ml-fotos/brutas/<codigo-ou-data-hora>
```
- Pega os anexos da última mensagem com foto, na ordem enviada (`anexo-01.jpg`...). Peça mandada em várias mensagens: `--mensagens N`. Rodar do diretório de trabalho da sessão; com mais de uma sessão aberta, passar `--sessao <id>` (penúltimo trecho do caminho do scratchpad).
- **Conferência obrigatória, sem pular (já falhou: o script salvou 6 de 7 anexos, perdeu o close do conector e o papel de medidas foi publicado como foto):**
  1. Contar os anexos que o usuário mandou na conversa e comparar com os arquivos salvos. Se o número não bate, parar: pedir o caminho dos arquivos originais ou reenvio das que faltam. Nunca seguir com menos fotos em silêncio.
  2. Abrir (Read) CADA arquivo salvo e dizer o que é (peça, etiqueta, conector, papel...). A lista de fotos do anúncio só é montada depois disso, a partir do que foi visto, nunca por número de arquivo.
  3. Foto de papel/anotação: tirar da lista (só ler os valores). Conferir de novo antes de publicar que nenhuma foto da lista é o papel.
- O app reduz o anexo (em geral para ~1500x2000). Serve para o anúncio, mas se o JSON do tratamento avisar "ampliada" acima de ~2x, avisar o usuário e oferecer usar o arquivo original (caminho no computador) para aquela foto.
- Se o script não achar anexos (o formato do transcrito é interno do app e pode mudar), pedir o caminho da pasta/arquivos. Se o usuário já deu caminho de arquivo, usar o caminho e não o anexo.

## Comando
```bash
python3 scripts/tratar_fotos.py \
  --saida <pasta> --manter 2,5 "<foto1>" "<foto2>" ...
```
- Fotos na ordem em que o usuário mandou (sem a do papel). `--manter` recebe as posições nessa lista (1 = primeira).
- `<pasta>`: na fila, `~/.claude/ml-fila/NNN-<codigo>/fotos/`; anúncio avulso, `~/.claude/ml-fotos/<codigo-sem-hifen>/`.
- Origem: os anexos extraídos da conversa (seção acima) ou, se o usuário passou caminho, o arquivo original (melhor resolução). HEIC bruta pode ser tratada (a API aceita e a saída é JPG); HEIC em `--manter` só se o script conseguir converter, senão pedir JPG. Vídeo MOV: pedir MP4.
- Saída: JSON com `fotos` (lista final, na ordem, é ela que vai para o anúncio/`item.json`), `creditos_usados` e, por foto, `avisos` e `erro`.
- Rodar de novo na mesma pasta não cobra de novo: foto igual vem do cache. `--refazer` só se o usuário pedir.
- `--margem 0.04` é o respiro padrão; `--saldo` mostra os créditos restantes.
- `--sandbox` é só para testar a conexão sem gastar crédito: a imagem volta com a marca d'água "Photoroom" espalhada, o que também impede a centralização (a marca conta como parte da peça). Nunca usar em foto de anúncio.

## Sem crédito no PhotoRoom (teste grátis esgotado, plano de API ainda não assinado)
O teste grátis da API é de 10 fotos/mês, **separado do plano do site/editor** (ter plano pago lá, ex. Max, não dá crédito de API). Testado em 2026-11: o modo local (abaixo) deixa resto de fundo visível em peça com muitos vãos/fios finos (ex.: chicote) — **não aprovado pelo usuário para esse tipo de peça**.

**Enquanto o plano de API não é assinado, o fluxo é:** o usuário trata a foto manualmente no site/editor do PhotoRoom (coberto pelo plano Max, sem limite de 10/mês) e manda aqui **já sem fundo**. Nesse caso:
- Essas fotos entram como `--manter` (o script só copia/renomeia, não reprocessa, não gasta nada).
- Não pedir pra tratar de novo nem sugerir o motor local por padrão nessas fotos.
- Mesma conferência de sempre (abaixo): checar se a peça saiu inteira e sem resto de fundo antes de usar.

`--motor local` (rembg, grátis, offline) continua disponível pra quando o usuário quiser usar — ficou bom em foto de detalhe/contorno simples, só não em peça cheia de vãos:
```bash
python3 scripts/tratar_fotos.py --motor local --saida <pasta> --manter 2,5 "<foto1>" ...
```
- Primeira vez: `pip3 install --user 'rembg[cpu]'` (baixa a lib) e a primeira foto tratada baixa um modelo de ~180MB (demora mais; as seguintes são rápidas).
- Por isso a conferência foto a foto (abaixo) é AINDA MAIS necessária nesse motor; o JSON já marca cada foto tratada no modo local com o aviso "conferir borda com mais atenção".
- Assim que o plano de API for assinado, voltar ao padrão (`--motor photoroom`, ou simplesmente omitir `--motor`) para tudo.

## Conferência (obrigatória, antes de usar as fotos)
A API erra, principalmente com peça preta em fundo escuro, hastes finas, presilhas e furos. Para CADA foto tratada, abrir o resultado (Read) e comparar com a bruta:
- a peça está inteira (nenhum pedaço comido, nenhuma presilha/haste sumiu);
- não sobrou resto de fundo, mão, sombra dura ou outro objeto;
- é a peça certa e está na orientação certa.

Ler também os `avisos` do JSON (peça encostada na borda, recorte minúsculo, ampliação alta).

Foto com defeito nunca vai em silêncio. Dizer qual foto e o que houve, e oferecer: (a) o vendedor refaz a foto (fundo liso e claro, peça inteira no quadro), ou (b) usar a bruta naquela posição (`--manter`). Na fila, resolver isso ANTES de gravar o item como `pendente`, porque depois ele publica sem nova confirmação.

Ao entregar o pacote, mostrar as fotos tratadas ao usuário e dizer quantos créditos foram usados.

## Erros
- **Chave não configurada**: o usuário cria a chave em https://www.photoroom.com/api e salva ele mesmo em `~/.config/photoroom/api_key` (uma linha, `chmod 600`). Nunca pedir a chave no chat nem imprimir.
- **402 sem créditos / 403 chave recusada**: parar e avisar. Não seguir com fotos brutas por conta própria; quem decide é o usuário.
- Foto com `erro` no JSON: as outras já ficaram prontas (cache); corrigir e rodar o mesmo comando de novo.

## Custo
1 crédito por foto tratada (plano básico Remove Background, cerca de US$ 0,02 por foto em 2026-11). `--manter`, cache e foto do papel não gastam.
