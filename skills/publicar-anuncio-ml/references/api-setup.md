# API do Mercado Livre: como o token funciona e configuração

Quem faz: o titular da conta Ruby Auto, logado nela. Eu não crio app, não digito senha e não vejo a chave secreta.
Fonte: documentação oficial (developers.mercadolivre.com.br, páginas "Crie uma aplicação" e "Desenvolvimento in-house Quick Start", lidas em 2026-11).

## Como funciona hoje (desde 2026-12-09): token guardado na planilha
- O **client secret** e o **refresh token** ficam só nas Propriedades do Apps Script da planilha (`ML_CLIENT_ID`, `ML_CLIENT_SECRET`, `ML_REDIRECT_URI`, `ML_REFRESH_TOKEN`, `ML_ACCESS_TOKEN`, `ML_EXPIRA_EM`, `ML_USER_ID`). Não editar à mão.
- Cada PC (sócio ou vendedor) pede o access token (6 h) ao Apps Script com a **senha individual** de `~/.config/planilha-ruby/config.json` e guarda só esse access token em `~/.config/ml-api/acesso.json` (600). A renovação acontece no Apps Script, sob trava: o refresh token é de uso único e, se cada PC renovasse, um derrubaria o outro.
- O `ml_api.py` escolhe sozinho: **sem** `~/.config/ml-api/tokens.json` → modo planilha (o normal). Com `tokens.json` → modo local antigo (só serve para migrar).
- PC de vendedor novo: não precisa de nada do ML. Basta a planilha configurada (`anuncio-ml/references/planilha-api-setup.md`); teste com `ml_api.py me`.
- Anúncio duplicado: `publish` procura o SKU na conta inteira do ML (`/users/<id>/items/search?seller_sku=`), qualquer status, e recusa se achar. Republicar de propósito (ex.: trocar título) exige `--force` e o anúncio antigo finalizado.

## Se o token cair (ML devolve invalid_grant, app desautorizado, senha da conta trocada)
Um sócio, logado na Ruby Auto no navegador:
```bash
python3 scripts/ml_api.py auth-url
```
Abrir o link, Autorizar, copiar a URL **inteira** da barra (a do redirect, com `?code=`) e colar no prompt de:
```bash
python3 scripts/ml_api.py auth-code
```
A troca do código é feita no Apps Script; deve imprimir a conta (`RUBYAUTOPECAS`).

## Primeira configuração (já feita; só se for preciso refazer do zero)
### 1. Criar a aplicação
1. Abrir o DevCenter (developers.mercadolivre.com.br → Minhas aplicações) **na conta da loja**, não em conta pessoal de funcionário. O app não pode ser transferido depois.
2. Criar aplicação. No Brasil só se pode criar **1** e só depois de os dados do titular estarem completos e validados.
3. Campos:
   - Nome: único e **sem** as palavras "mercado", "livre", "pagamento", "envios", "crédito" (proibido pelos termos do programa, cláusula 2.2.4). Ex.: "Ruby Auto Publicador".
   - Descrição (até 150 caracteres): ex. "Publicação de anúncios da Ruby Auto Peças".
   - Logo: PNG até 1 MB.
   - URL de redirecionamento: **HTTPS** exato (ex.: página do site da loja). A página nem precisa existir: o ML redireciona e o `?code=` fica na barra de endereço.
   - PKCE: deixar desligado. Device Grant: desligado.
   - Permissões funcionais: **Publicação e sincronização** (escrita) + Usuários (já vem). Só isso. Escopos: leitura, escrita e acesso offline (offline_access).
   - Tópicos de notificação: nenhum (não usamos webhook).
4. Salvar. Aparecem o **client_id** e a **chave secreta (client secret)**.

### 2. Salvar as credenciais num PC de sócio (você mesmo, no Terminal) e autorizar em modo local
```bash
mkdir -p ~/.config/ml-api && chmod 700 ~/.config/ml-api
cat > ~/.config/ml-api/config.json <<'EOF'
{"client_id": "COLE_O_CLIENT_ID", "redirect_uri": "https://O-MESMO-REDIRECT-DO-APP"}
EOF
printf '%s\n' 'COLE_A_CHAVE_SECRETA' > ~/.config/ml-api/client_secret
chmod 600 ~/.config/ml-api/*
```
Não cole a chave secreta no chat. Se ela aparecer em algum lugar, renove no DevCenter ("Renove agora").
Autorizar em modo local (o `ML_MODO=local` força o modo antigo, porque ainda não há `tokens.json`): rodar `ML_MODO=local python3 scripts/ml_api.py auth-url`, abrir o link logado na Ruby Auto, Autorizar, e colar a URL inteira do redirect em `ML_MODO=local python3 scripts/ml_api.py auth-code`. Isso cria o `tokens.json`; em seguida, passo 3.

### 3. Levar para a planilha (uma vez)
```bash
python3 scripts/ml_api.py migrar-token
```
Envia client_id, client_secret, redirect_uri e refresh token ao Apps Script (sem imprimir), que já renova para provar que valem, e renomeia o `tokens.json` local para `tokens.json.migrado-<data>`. O Apps Script precisa da permissão "Conectar a um serviço externo" (rodar a função `autorizar` uma vez pelo editor).

## Se algo falhar
- 403/"app sem permissão": conferir no DevCenter a permissão "Publicação e sincronização".
- "Você não tem permissão para chamar UrlFetchApp.fetch": no editor do Apps Script, escolher a função `autorizar`, Executar e permitir.
- "ML não configurado na planilha": rodar `migrar-token` num PC que ainda tenha `tokens.json` válido, ou `auth-url`/`auth-code`.
- App criado em conta errada: não dá para transferir; criar outro na conta certa (e excluir o antigo).
- Chave exposta: renovar no DevCenter e mandar a nova para a planilha (Propriedade `ML_CLIENT_SECRET`, editada pelo dono da planilha).
