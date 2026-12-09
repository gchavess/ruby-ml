# Planilha por API (Apps Script): configuração única, feita pelo usuário

Objetivo: reservar e fechar a linha da aba "Peças" com 1 chamada cada, sem abrir o Chrome, sem colisão de códigos. O script roda DENTRO da planilha, na sua conta Google; eu só chamo o endereço dele com uma senha.

## 1. Colar o script
1. Abrir a planilha `Controle_Ruby_Auto_Pecas_2` → **Extensões → Apps Script**.
2. Apagar o que houver e colar TODO o conteúdo de `scripts/planilha_apps_script.gs`. Salvar (Ctrl+S).
3. **Configurações do projeto** (engrenagem) → **Propriedades do script** → **Adicionar propriedade**: nome `USUARIOS`, valor = um JSON com **uma senha por pessoa** (cada senha longa e aleatória, 30+ caracteres, sem espaço, inventada por você):
   ```json
   {"SENHA-DO-GUSTAVO": {"nome": "Gustavo", "papel": "socio"},
    "SENHA-DO-LUCAS":   {"nome": "Lucas",   "papel": "socio"},
    "SENHA-DO-JOAO":    {"nome": "João",    "papel": "vendedor"}}
   ```
   - `socio`: tudo (Peças e Vendas). `vendedor`: só reservar, fechar, existe, quem-sou, pecas-listar e pegar o access token do ML (`ml_token`, usado pelo `ml_api.py`); não lê nem lança Vendas; o nome dele vai sozinho em "Cadastrado por" e ele não fecha linha de outra pessoa.
   - O `nome` é o que aparece na coluna W: escrever igual ao da lista de vendedores da planilha.
   - Gerar uma senha no terminal: `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`.
   - A propriedade antiga `TOKEN`, se existir, continua valendo como sócio "Gustavo". Depois que todos usarem a própria senha, apague `TOKEN`.

## 2. Publicar como aplicativo da web
**Implantar → Nova implantação → tipo "Aplicativo da Web"**:
- Executar como: **Eu** (sua conta).
- Quem tem acesso: **Qualquer pessoa** (necessário para eu chamar de fora; quem não tiver uma senha de USUARIOS é recusado pelo próprio script).
- Implantar, autorizar as permissões (a planilha) e **copiar o URL** que termina em `/exec`.
Se você alterar o script depois, é preciso **Implantar → Gerenciar implantações → editar → nova versão**; senão o URL continua rodando o código antigo.

## 3. Salvar no computador (você mesmo; não cole no chat)
Windows ou Linux: `python3 scripts/configurar.py` e responder as perguntas (URL do `/exec` e a sua senha). Grava `~/.config/planilha-ruby/config.json` com permissão restrita ao dono nos dois sistemas; o mesmo script também pergunta a chave do PhotoRoom.

Alternativa manual (só Linux/Mac, no Terminal):
```bash
mkdir -p ~/.config/planilha-ruby && chmod 700 ~/.config/planilha-ruby
cat > ~/.config/planilha-ruby/config.json <<'EOF'
{"url": "COLE_O_URL_EXEC", "token": "COLE_A_SUA_SENHA_DE_USUARIOS"}
EOF
chmod 600 ~/.config/planilha-ruby/config.json
```

## 4. Teste (cria uma linha; apague-a depois)
```bash
python3 scripts/planilha_api.py quem-sou
```
Deve devolver o seu nome e papel. Depois:
```bash
python3 scripts/planilha_api.py reservar --veiculo V002 --peca "TESTE API (apagar)" --localizacao CX12
```
Deve devolver `ok`, o código (ex.: `V002-052`), a linha e o que foi gravado. Conferir na planilha: código, peça e CX nas colunas certas, coluna C (cinza) intacta, linha de cima intacta. Depois **apagar essa linha à mão**.

## Segurança
- O Apps Script também guarda o token do ML (Propriedades `ML_*`; ver `publicar-anuncio-ml/references/api-setup.md`). Quem tem senha recebe só o access token de 6 h, nunca o client secret nem o refresh token. Configurar/reautorizar o ML (`ml_configurar`, `ml_auth_url`, `ml_auth_code`) é só de sócio.
- O URL + a senha dão acesso de escrita à planilha: tratar como senha. Se vazar a de alguém, trocar só a chave daquela pessoa em `USUARIOS` (as outras continuam valendo) e regravar o `config.json` dela. Vendedor que sai da loja: apagar a entrada dele.
- O script só escreve em A, B, D–H (reservar) e D, E–G, I, K, W (fechar). Nunca na C.
- Aba Vendas (skill lancar-vendas-ml): `vendas-listar` e `pecas-listar` só leem; `vendas-lancar` escreve só em A, B, E–I, K, P da Vendas e recusa código repetido/já lançado/fora da aba Peças.
- W = "Cadastrado por": o `fechar` com link grava o dono da senha só se a célula estiver vazia (sócio pode passar `--cadastrado-por` com outro nome; para vendedor é ignorado). Mudou o script? Implantar → Gerenciar implantações → editar → Nova versão.
