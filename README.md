# ruby-ml — anúncios da Ruby Auto Peças no Mercado Livre

Plugin privado do Claude Code para montar, enfileirar e publicar anúncios de
peças usadas no Mercado Livre da Ruby Auto Peças (Joinville/SC), pela API
oficial (sem navegador).

Inclui as skills:
- **anuncio-ml** — monta o anúncio (título, ficha técnica, OEM, compatibilidade,
  descrição, fotos) a partir do código da peça e das fotos brutas.
- **fila-anuncio-ml** — fila de anúncios (adicionar, listar, reordenar, remover).
- **publicar-anuncio-ml** — publica um anúncio pronto na API oficial do ML.
- **publicar-fila-ml** — publica todos os itens pendentes da fila.

**Não inclui** `lancar-vendas-ml` (lançamento de vendas na planilha): isso fica
só com os sócios, em cada PC deles.

## Instalação (PC novo, vendedor ou sócio)

### 1. Pré-requisitos
- Claude Code instalado e logado na conta da empresa.
- Python 3.10+ no PATH.
- No Windows, instalar pelo [python.org](https://www.python.org/downloads/) marcando
  **"Add python.exe to PATH"** no instalador; no Linux geralmente já vem pronto
  (`python3 --version` para conferir).
- Instalar as bibliotecas Python usadas pelos scripts:
  ```bash
  python3 -m pip install --upgrade requests Pillow
  ```
  (Windows: abrir o **Prompt de Comando** ou **PowerShell** e rodar o mesmo
  comando; se `python3` não for reconhecido, usar `python` no lugar.)

### 2. Instalar o plugin
Repositório público, não precisa de convite nem login no GitHub. Dentro do
Claude Code:
```
/plugin marketplace add gchavess/ruby-ml
/plugin install ruby-ml@ruby-ml-marketplace
```
Isso traz as 4 skills acima. Reiniciar o Claude Code (ou abrir uma sessão nova)
para elas aparecerem na lista.

### 3. Configurar este PC
```bash
python3 scripts/configurar.py
```
(o caminho exato do `scripts/configurar.py` depende de onde o Claude Code
instalou o plugin; peça para o Claude mostrar o caminho, ou procure por
`configurar.py` dentro da pasta de plugins do Claude Code.)

Vai pedir:
- **URL do Apps Script** (termina em `/exec`) — pedir a um sócio.
- **Sua senha individual** — uma por pessoa, nunca compartilhada; pedir a um sócio
  (ele cadastra você em `USUARIOS` no Apps Script antes de passar a senha).
- **Chave do PhotoRoom** (opcional, para remover o fundo das fotos) — pedir a um
  sócio, ou pular e usar o modo local mais tarde (`--motor local`, mais lento e
  com qualidade menor, mas sem precisar de chave).

Grava `~/.config/planilha-ruby/config.json` e `~/.config/photoroom/api_key`,
com permissão restrita ao dono dos arquivos.

### 4. Testar
```
python3 scripts/planilha_api.py quem-sou
```
Deve devolver seu nome e papel (`socio` ou `vendedor`). Depois, no Claude Code,
peça para montar o anúncio de uma peça de teste e acompanhe o passo a passo da
skill `anuncio-ml`.

## Para o sócio: cadastrar um vendedor novo

Antes do vendedor fazer o passo 3 (configurar o PC), um sócio precisa:

### A. Cadastrar o nome dela na aba Config (comissão)
Na planilha `Controle_Ruby_Auto_Pecas_2` → aba **Config** → seção
"Vendedores (nome usado em "Cadastrado por" e na comissão do passo 4)" →
acrescentar uma linha: **Nome** (igual ao que vai aparecer em "Cadastrado por"),
**Comissão %** (o % dela sobre o que vende) e **Ativo** = `VERDADEIRO`. Essa
seção é criada sozinha (pelas funções do painel) na primeira vez que alguém
roda `montarAbaVendedores`/`montarPainelPecasML`; se ainda não existir, rodar
uma delas uma vez pelo Apps Script cria a seção vazia pra você preencher.
Vendedor que sai: marcar **Ativo** = `FALSO` (não apagar a linha, senão a
comissão histórica dele some dos relatórios).

### B. Criar a senha individual dela (USUARIOS)
1. Gerar uma senha longa e aleatória:
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
2. Abrir a planilha `Controle_Ruby_Auto_Pecas_2` → **Extensões → Apps Script** →
   ⚙️ **Configurações do projeto → Propriedades do script**.
3. Editar a propriedade `USUARIOS` (criar se não existir) acrescentando a nova
   pessoa ao JSON, sem apagar as que já estão lá:
   ```json
   {"SENHA-JA-EXISTENTE": {"nome": "Fulano", "papel": "socio"},
    "A-SENHA-QUE-VOCE-GEROU": {"nome": "Nome do vendedor (igual ao que vai na coluna W)", "papel": "vendedor"}}
   ```
4. Passar a URL do `/exec` (já implantado, não muda) e essa senha para o
   vendedor **fora do chat** (WhatsApp, por exemplo) — ele usa no `configurar.py`.
5. Vendedor que sai da loja: apagar a entrada dele desse JSON (as senhas das
   outras pessoas continuam valendo).

### C. Compartilhar a planilha "Ruby – Vendedores"
A planilha fica em
`docs.google.com/spreadsheets/d/1ejH6epTgZtG1a_uMZhMjm3IxegmZpUk1kkIIJ52IOjg`
(só peças sem custo/margem + o painel do ML + a lista de vendedores; sincroniza
sozinha a cada 10 min). **Compartilhar → Restrito → Convidar** o e-mail do
vendedor → papel **Leitor** (nunca Editor nem Comentarista).

## O que o vendedor vê e não vê
- Vê: a skill de anúncio, a planilha "Ruby – Vendedores" (compartilhada como
  Leitor; peças de todos, sem custo/margem) e a própria comissão
  (`planilha_api.py minhas-comissoes`).
- Não vê: a planilha principal (Painel, Mensal, Receita, Sócios, Custos,
  Vendas) nem a comissão de outra pessoa. `vendas-listar`/`vendas-lancar` são
  recusados para quem tem papel `vendedor`.

## Atualizando o plugin
Qualquer mudança nas skills (scripts ou SKILL.md) precisa ser commitada e
enviada ao repositório; quem já instalou atualiza com
`/plugin marketplace update ruby-ml-marketplace` (ou reinstala).
