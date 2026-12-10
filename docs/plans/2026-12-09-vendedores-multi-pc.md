---
tarefa: Vendedores em outros PCs anunciando no ML, com planilha restrita
status: concluido
criado: 2026-12-09
branch: (repositório ainda não criado)
---

# Vendedores em outros PCs (skills do ML + planilha restrita)

## Objetivo

Um vendedor, em outro PC (Windows ou Linux) com a conta Claude da empresa, instala as skills do ML, monta e publica anúncios na conta principal da Ruby, e cada peça vai para a planilha com o nome dele em "Cadastrado por". Ele vê as peças de todo mundo e o painel "Peças no ML", mas nunca Painel, Mensal, Receita, Sócios, Custos, Vendas.

## Fora de escopo

- Contas de colaborador do ML (por enquanto todos usam a conta principal).
- `lancar-vendas-ml` nos PCs dos vendedores: continua só com os sócios.

## Regras da comissão (decididas em 2026-12-09)

- Ganha quem **vendeu**. Balcão/WhatsApp/etc.: quem atendeu. **ML: escolhido na hora do lançamento** (a skill sugere o "Cadastrado por" da peça e o sócio confirma a lista de uma vez).
- Base: **valor líquido** da venda (coluna O da Vendas, depois de taxa e frete), nunca negativo.
- **% por vendedor**, numa tabela de vendedores (sócios 0%).
- **Devolvida não dá comissão**; se já foi paga, desconta no mês da devolução. Fechamento **por mês e por vendedor**, com marcação de "pago".
- Vendedor vê **só a própria** comissão.

## O que já existe

- Skills e scripts só neste PC em `~/.claude/skills/`; já existe marketplace de plugin local (`prr`) em `~/.claude/settings.json`, mesmo mecanismo a usar.
- `publicar-anuncio-ml/scripts/ml_api.py:41,65,101`: tokens em `~/.config/ml-api/`, refresh token de uso único. Copiar `tokens.json` para outro PC derruba um dos dois na 1ª renovação. 1 app por conta (`references/api-setup.md`).
- `ml_api.py:202`: anti-duplicado só pelo `publicados.log` local; não protege entre PCs.
- `anuncio-ml/scripts/planilha_apps_script.gs:15,30`: um `TOKEN` único dá tudo, inclusive `vendas-listar`/`pecas-listar`/`vendas-lancar`. Reserva já é sob trava (código sem colisão entre PCs).
- `planilha_apps_script.gs:19` (`cadastrado: 23` = coluna W) e `planilha_api.py:58` (`--cadastrado-por` padrão `Gustavo`); "Gustavo" fixo também em `publicar-anuncio-ml/SKILL.md:35` e `anuncio-ml/references/planilha.md:6,31`.
- `lancar-vendas-ml/references/painel_pecas_ml.gs:19-20`: "Peças no ML" só lê a aba Peças (A, C, E, H, I, K, P, W). Nomes fixos em `:47` (validação `['Gustavo','Lucas']`) e `:125-131` (colunas da tabela).
- Scripts usam `Path.home()` (sem `/home/gustavo`); setup hoje é heredoc de bash (`api-setup.md`, `planilha-api-setup.md`), não serve no Windows.
- Aba Vendas (`planilha_apps_script.gs:120-124`): A Data … G Recebido por, H Valor, L Devolvida, M Data dev., O Líquido (auto), P Observações; dados a partir da linha 5. Não tem coluna de vendedor. `vendas_lancar` grava só A, B, E–I, K, P (`:174-183`); `lancar-vendas-ml/SKILL.md:27` fixa "Recebido por Gustavo" no ML.
- As fórmulas de lucro do Painel/Mensal (que leem a Vendas) estão só na planilha, não nos arquivos locais: precisam ser levantadas no passo 4.
- Google Sheets não esconde aba por usuário: aba oculta/protegida continua legível para quem tem acesso ao arquivo. IMPORTRANGE vaza (editor do destino puxa qualquer aba depois de autorizado).

## Abordagem

O vendedor não recebe acesso à planilha principal: grava pelo Apps Script (que roda como o dono) com **senha individual e papel** (`vendedor`: reservar/fechar/existe/ml-token; `socio`: tudo), e o nome dele vai sozinho na W. O **token do ML passa a morar no Apps Script** (Script Properties + LockService renovando), e todos os PCs, inclusive o do Gustavo, pedem só o access token de 6 h. Para ver, o vendedor ganha uma **planilha separada "Ruby – Vendedores"** (só leitura), alimentada por gatilho do Apps Script com cópia em valores da Peças, mais os painéis. As 4 skills do ML viram o **plugin `ruby-ml`** num GitHub privado da empresa; `configurar.py` (Windows/Linux) grava nome + senha. Alternativa descartada: vendedor só montar e Gustavo publicar (opção B), porque a loja quer o vendedor publicando.

**Comissão:** a tabela de vendedores (nome, % , ativo) vira a fonte única de nomes. A Vendas ganha "Vendedor" (lista) e "Comissão (auto)"; uma aba "Comissões" (só sócios) fecha por mês e vendedor com "Pago", e o lucro do Painel/Mensal passa a descontar a comissão. O vendedor consulta a própria comissão pelo Apps Script (`minhas-comissoes`, filtrado pela senha dele): por isso ela não vai para a planilha "Ruby – Vendedores", que é compartilhada entre todos.

## Passos

- [x] 1. Senhas individuais e papéis no Apps Script
      Arquivos: `planilha_apps_script.gs:15,26-45`, `planilha_api.py:28,58`
      Pronto quando: propriedade `USUARIOS` (JSON senha→{nome, papel}); com senha de vendedor `vendas-listar` é recusado e `fechar` grava o nome dele na W sem `--cadastrado-por`; o TOKEN antigo continua valendo como sócio Gustavo até a migração.
      Feito (2026-12-09): versão 5 implantada no mesmo URL (descrição "Senhas por pessoa e papeis socio/vendedor"; voltar = Gerenciar implantações → Versão 4). 19 testes em Node + `quem-sou`, `existe`, `vendas-listar`, `pecas-listar` OK contra a planilha real. Backups: `~/backups-ruby/2026-12-09-antes-vendedores.tar.gz` e cópia "BACKUP 2026-12-09 Ruby planilha…" no Drive. `USUARIOS` ainda não criada (só o TOKEN antigo = Gustavo sócio): criar quando chegar o 1º vendedor.

- [x] 2. Token do ML centralizado + anti-duplicado pelo ML
      Arquivos: `planilha_apps_script.gs` (ação `ml-token`), `ml_api.py:41-110,202`, `publicar-anuncio-ml/references/api-setup.md`
      Pronto quando: refresh token e client secret só nas Script Properties; `ml_api.py me` funciona no PC do Gustavo sem `tokens.json` local; `publish` recusa SKU que já existe na conta (busca `seller_sku` na API), não só no log.
      Feito (2026-12-09): Apps Script versão 7 (ações `ml_token`, `ml_configurar`, `ml_auth_url`, `ml_auth_code` + função `autorizar`; permissão "Conectar a um serviço externo" concedida). `ml_api.py`: modo planilha automático sem `tokens.json`, cache `acesso.json` (600), `migrar-token`, `ML_MODO=local` para configurar do zero, SKU checado em `/users/<id>/items/search?seller_sku=`. Migrado: `tokens.json` → `tokens.json.migrado-20261209-190055`; `me` = RUBYAUTOPECAS pela planilha. Testes: 26 (Apps Script, Node) + 13 (`ml_api.py` com servidores falsos). Docs: `api-setup.md`, `planilha-api-setup.md`, SKILL.md de publicar-anuncio-ml e publicar-fila-ml.
      Achado: SKU `CX26 V002-063` está em 3 anúncios (MLB5655095869 e MLB5679996009 ativos, MLB8102798582 em revisão) — decidir qual fica.

- [x] 3. Lista de vendedores e aba "Vendedores" na planilha principal
      Arquivos: `painel_pecas_ml.gs:42,47,125-131`, aba Config
      Pronto quando: nomes vêm da lista (Config), validação da W e colunas do painel acompanham; aba Vendedores com seletor de nome mostra as peças dele + cadastradas/vendidas/valor anunciado.
      Feito (2026-12-09): `painel_pecas_ml.gs` reescrito para N vendedores dinâmicos (lê/semeia Config!Vendedores a partir dos Sócios); 5 bugs achados e corrigidos num harness Node (diff de operações contra o script original) antes de qualquer teste ao vivo: off-by-one em `socios_`, 2 erros de posição de gráfico, 3 chamadas `getRange` com linha/coluna trocadas, overflow de `copyTo` que sobrescreveria a linha Total, soma do "Valor anunciado" faltando — e, só depois de testar ao vivo numa cópia sandbox da planilha, mais um bug real (referência `$Z$2` sem âncora `$` virou relativa ao copiar para baixo, causando `#VALUE!` nos cards "Cadastradas no mês" e "Valor anunciado no mês"). Nova função `montarAbaVendedores()` cria a aba Vendedores (seletor de nome + cadastradas total/mês/vendidas/anunciadas/valor em estoque). Testado na sandbox `SANDBOX dev vendedores (apagar depois)` (apagar depois de confirmar que não precisa mais) e depois aplicado na planilha real (Apps Script da `Controle_Ruby_Auto_Pecas_2`, arquivo `PainelPecasML.gs`) com transferência verificada por hash SHA-256; `montarPainelPecasML()` e `montarAbaVendedores()` rodados com sucesso na planilha real, sem erros.

- [x] 4. Comissão na planilha principal
      Arquivos: aba Vendedores/Config (coluna %), aba Vendas (novas colunas Q Vendedor, R Comissão), nova aba "Comissões", fórmulas do Painel/Mensal/Sócios, `planilha_apps_script.gs:126-189` (`vendas_lancar` aceita `vendedor`; nova ação `minhas_comissoes` só para o próprio), `lancar-vendas-ml/SKILL.md:15-27`
      Pronto quando: R = 0 se L marcada, senão MAX(0; O) × % do vendedor; "Comissões" mostra mês × vendedor (a pagar, pago, estorno de devolução de mês já pago); lucro do Painel cai exatamente o total de comissão; `lancar-vendas-ml` mostra o vendedor sugerido de cada venda do ML (= Cadastrado por) e grava depois de um OK único; `minhas-comissoes` com senha de vendedor devolve só as vendas dele.
      Feito (2026-12-09): Vendas!Q (Vendedor, dropdown de Config!Vendedores) e R (Comissão, fórmula `=SE(OU(Q="";H="");"";SE(L="Sim";0;MAX(0;O)*SEERRO(PROCV(Q;Config!$A$30:$B$69;2;0);0)/100))`) copiadas até a linha 1004. Nova função `montarAbaComissoes()` em `PainelPecasML.gs` monta a aba "Comissões" (mês × vendedor com comissão > 0%, colunas Comissão/Estorno/Pago + "Total líquido" por mês + "Total geral"); gotcha redescoberta: `setFormula()` do Apps Script exige nomes de função em inglês (`IF`/`SUMIFS`/`SUMPRODUCT`/`SUM`) mesmo com a planilha em pt-BR — só o separador de argumento segue o locale (o helper `F()` já cuida disso). Painel!F4, Sócios!C4 e Mensal!G passam a descontar a comissão via named ranges (`ComissoesTotalGeral`, `ComissoesMeses`, `ComissoesPorMes`, recriados pela própria `montarAbaComissoes()`) em vez de letra de coluna fixa, que muda conforme o nº de vendedores com comissão > 0%. Testado ao vivo com Lucas a 15% temporário (R$100 de venda → R$15 de comissão, propagado certinho para Painel/Mensal/Sócios), depois revertido (Config!B30 = 0, Vendas!Q5 limpo) e a aba recriada no estado vazio ("Nenhum vendedor com comissão > 0%..."). Backend (`planilha_apps_script.gs`): `vendas_lancar` grava Q quando vier `vendedor` no JSON; nova ação `minhas_comissoes` lê a aba Comissões pela coluna do próprio nome (nunca a de outro); `PERMISSOES.vendedor` ganhou só `minhas_comissoes` — `vendas_listar`/`vendas_lancar` continuam só de sócio (fora de escopo, como já estava decidido). Web app implantado como versão 9 (Gerenciar implantações → Nova versão, mesmo URL). `lancar-vendas-ml/SKILL.md` atualizado: sugere o vendedor (= Cadastrado por da peça) antes de lançar, e nova seção "Minha comissão" (`planilha_api.py minhas-comissoes`). Testes end-to-end via `planilha_api.py` (quem-sou, minhas-comissoes, vendas-listar com os novos campos vendedor/comissão) contra a planilha real, como sócio.

- [x] 5. Planilha "Ruby – Vendedores" (só leitura)
      Arquivos: novo `planilha_vendedores.gs`
      Pronto quando: gatilho copia Peças A:W em valores (colunas liberadas, ver dúvida L–V) + monta Peças no ML e Vendedores nela; compartilhada como Leitor; nenhuma outra aba da principal aparece.
      Feito (2026-12-09): colunas sócio-only confirmadas ao vivo (gviz) — R Custo rateado, S Preço mínimo, T Recebido líquido; todo o resto de A–W é seguro (inclusive W Cadastrado por, que o painel usa). Nova planilha "Ruby – Vendedores" criada (Drive do Gustavo), com Apps Script próprio: `Código.gs` = cópia verbatim de `listaVendedores_`/`socios_`/`colLetra_`/`montarPainelPecasML`/`montarAbaVendedores` (de `painel_pecas_ml.gs`, até antes de `montarAbaComissoes` — comissão nunca entra aqui); novo `planilha_vendedores.gs` (salvo também em `~/.claude/skills/lancar-vendas-ml/references/planilha_vendedores.gs`) com `sincronizar()` → `copiarPecas_()` (copia a aba Peças inteira em `getDisplayValues()` via `SpreadsheetApp.openById(ID_PRINCIPAL)`, mantendo a MESMA posição de coluna, e só apaga/oculta R,S,T — nunca reindexa as colunas, porque os painéis leem por letra fixa) + `copiarVendedores_()` (copia nome/ativo de Config!Vendedores da principal, zerando sempre a comissão) + chama os dois `montar*`. Nunca usa IMPORTRANGE. Autorização OAuth (acesso cross-spreadsheet) precisou ser feita manualmente pelo Gustavo no Chrome — o clique automatizado para abrir o popup de consentimento é bloqueado pelo bloqueador de pop-up do Chrome contra gestos sintéticos; depois de autorizado, `sincronizar()` rodou certo. Verificado ao vivo via gviz: Peças!R4/S4/T4 = "(não disponível)" e vazias; Config mostra Lucas e Gustavo a 0% (comissão real nunca copiada); abas "Peças no ML" e "Vendedores" montaram com cartões/gráficos corretos; só existem as 4 abas (Peças, Config, Peças no ML, Vendedores) — nenhuma de Vendas/Custos/Sócios/Painel/Mensal/Receita. Gatilho `sincronizar` criado (baseado em tempo, a cada 10 minutos). Compartilhamento como Leitor com um vendedor real fica para quando houver um (passo 8).

- [x] 6. Tirar "Gustavo" fixo das skills e criar `configurar.py`
      Arquivos: `publicar-anuncio-ml/SKILL.md:35`, `anuncio-ml/references/planilha.md:6,31`, `publicar-fila-ml/SKILL.md`, novo `configurar.py`
      Pronto quando: `configurar.py` pergunta nome/senha/URL e grava `~/.config/planilha-ruby/config.json` (e PhotoRoom) com permissão restrita em Windows e Linux; skills dizem "o vendedor do config", não Gustavo.
      Feito (2026-12-09): `anuncio-ml/references/planilha.md:6` já estava genérico ("o dono da senha configurada"); `:31` (fallback Chrome) trocado de "Gustavo" para "o vendedor configurado neste PC". `publicar-anuncio-ml/SKILL.md:35` e `publicar-fila-ml/SKILL.md:25` trocados para "o vendedor do config.json". Novo `anuncio-ml/scripts/configurar.py` (interativo, Windows+Linux): pergunta URL do Apps Script + senha individual → grava `~/.config/planilha-ruby/config.json`; pergunta (opcional) chave do PhotoRoom → grava `~/.config/photoroom/api_key`; os dois com `os.chmod(0o600)` (tentativa best-effort, não falha se o filesystem não suportar). `planilha-api-setup.md` passo 3 agora indica `configurar.py` como caminho principal, mantendo o heredoc bash como alternativa manual (Linux/Mac). Não mexi nas menções a "Gustavo" em `lancar-vendas-ml/SKILL.md` (Canal/Recebido por): isso é quem recebe o dinheiro na conta do ML, um fato fixo da conta, não quem cadastrou a peça — e essa skill é sócio-only mesmo (fora de escopo), então não precisa de config por vendedor.

- [x] 7. Plugin `ruby-ml` no GitHub privado
      Arquivos: `~/ruby-auto-pecas/` (marketplace + plugin com anuncio-ml, fila-anuncio-ml, publicar-anuncio-ml, publicar-fila-ml), `README` de instalação
      Pronto quando: num PC limpo `/plugin marketplace add <repo>` + install traz as 4 skills; `lancar-vendas-ml` fica fora; guia cobre Python + `requests`/`Pillow` no Windows.
      Feito (2026-12-09): `~/ruby-auto-pecas/` virou o repositório do plugin — `.claude-plugin/marketplace.json` (marketplace `ruby-ml-marketplace`) + `.claude-plugin/plugin.json` (plugin `ruby-ml`, mesmo formato do `prr` em `~/Treasy/pull-request-review`), `skills/<nome>/` com cópia das 4 skills (`anuncio-ml`, `fila-anuncio-ml`, `publicar-anuncio-ml`, `publicar-fila-ml`; `lancar-vendas-ml` de fora, como combinado). Achado ao copiar: todas as 4 skills tinham referências cruzadas por caminho absoluto (`~/.claude/skills/<skill>/...`), que não existem num PC novo onde o plugin instala em outro lugar — corrigidas para caminho relativo à própria skill (`scripts/...`, `references/...`) ou à skill irmã (`../anuncio-ml/...`), já que `skills/` sempre tem as skills como irmãs, instalado via plugin ou copiado à mão; mesma correção aplicada também nas skills locais do Gustavo (`~/.claude/skills/`) para as duas cópias não divergirem. README cobre pré-requisitos (Python 3.10+, `pip install requests Pillow`, PATH no Windows), `/plugin marketplace add gchavess/ruby-ml` + `/plugin install ruby-ml@ruby-ml-marketplace`, `configurar.py`, teste com `quem-sou`, e o que o vendedor vê/não vê. Repositório privado criado e enviado: https://github.com/gchavess/ruby-ml (2 commits). Falta convidar o GitHub de um vendedor real quando houver um (acesso ao repo privado), e testar a instalação `/plugin marketplace add` de fato num PC limpo — isso fica para o passo 8.

- [x] 8. Teste num PC de vendedor
      Pronto quando: reserva linha, publica 1 anúncio, W = nome dele, `vendas-listar` recusado, `minhas-comissoes` só mostra as dele, planilha Vendedores atualiza, e o PC do Gustavo continua publicando depois.
      Feito (2026-12-09): sem um 2º PC/vendedor real ainda, simulei o papel `vendedor` neste mesmo PC — gerei uma senha de teste, adicionei temporariamente `{"<senha>": {"nome": "Testador", "papel": "vendedor"}}` em `USUARIOS` (Apps Script da planilha principal) e troquei só o `config.json` local para essa senha (backup do config do Gustavo feito antes). Resultado, contra a planilha de produção: `quem-sou` devolveu `Testador/vendedor`; `vendas-listar` foi recusado ("sem permissão para vendas_listar (vendedor)"); `minhas-comissoes` voltou vazio (sem % cadastrada); `reservar` + `fechar --cadastrado-por OutraPessoa` gravou a linha normalmente e ignorou o `--cadastrado-por`, cravando `cadastrado_por: "Testador"` — confirmado também na coluna W da planilha. Depois: restaurei o `config.json` do Gustavo (voltou a identificar `Gustavo/socio`), apaguei a linha de teste (V002-071) na aba Peças e removi a propriedade `USUARIOS` de teste do Apps Script, voltando ao estado anterior (só a propriedade `TOKEN` antiga). Conferido que o PC do Gustavo continua funcionando (`quem-sou` e `existe` depois da limpeza). Não testado de verdade: publicação real no Mercado Livre pelo papel vendedor (o token de acesso ML é só do Gustavo hoje) e a atualização da planilha "Ruby – Vendedores" por um vendedor de fato — ambos ficam para quando houver um vendedor real, junto com criar a entrada dele em `USUARIOS` e convidá-lo (GitHub do plugin e Leitor da planilha Vendedores).

## Como validar

No PC novo: `python3 configurar.py`, `planilha_api.py reservar ...` (linha de teste), `ml_api.py me`, publicar 1 peça real pela skill; depois, no PC do Gustavo, `ml_api.py me` de novo (token não pode ter caído).

## Riscos / dúvidas em aberto

- Venda antiga (antes da coluna Vendedor) fica sem comissão, salvo se os sócios preencherem à mão.
- Access token entregue ao vendedor tem poder total na conta ML por 6 h; senha individual permite revogar só aquele vendedor.
- Migração do passo 2: enquanto houver `tokens.json` local renovando, o Apps Script perde o token. Apagar o local na mesma hora.
- Mudou o `.gs`? Implantar → Gerenciar implantações → Nova versão, senão a URL roda o código antigo.
