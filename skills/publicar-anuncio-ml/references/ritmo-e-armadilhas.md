# Ritmo humano e armadilhas do formulário

## Ritmo humano (não derrubar a conta)
- Pausas de 1 a 3s entre campos/cliques (`computer wait`, variando) e 3 a 6s após cada "Confirmar"/troca de etapa. Nunca mais de 3 ações encadeadas sem pausa; `browser_batch` só para 2-3 ações curtas e relacionadas.
- Título e campos curtos: `type` normal. Descrição: digitar em 3-4 blocos (cabeçalho, compatibilidade/detalhes, fechamento) com pausa de 2-4s.
- Clicar no campo antes de preencher (sem `form_input` em sequência); rolar com `scroll` até o campo aparecer.
- Fotos: um arquivo por vez, 5-8s entre uploads, esperando a miniatura.
- Compatibilidade: anos um a um com pausa curta; "Selecionar todos" só depois da lista carregar inteira.
- Falhou um clique/campo: esperar 5s, olhar a tela, tentar UMA vez; falhou de novo, avisar o usuário.
- Um anúncio por vez, só quando pedido; pausar alguns minutos entre anúncios; sem rascunhos em paralelo nem várias abas. Não recarregar nem abrir buscas extras no ML sem necessidade.
- **CAPTCHA, "verifique que você é humano", SMS/e-mail de código, aviso de atividade suspeita: PARAR, avisar e esperar o usuário resolver. Nunca tentar contornar.**

## Economia de tokens no formulário
- Preferir `find`/`read_page` (com `filter: interactive`) a screenshot; screenshot só para validar layout, com `scale: 0.4-0.6`.
- Reaproveitar a aba aberta; os `ref_N` mudam após cliques em tabelas/listas: reencontrar com `find`.

## Armadilhas aprendidas
- **Fotos**: `file_upload` só aceita pasta liberada; se recusar, `mcp__ccd_directory__request_directory` com a pasta (o `/add-dir` no terminal não funciona). A primeira enviada vira a capa (arrastar NÃO funciona; para trocar, excluir e reenviar na ordem). Após qualquer exclusão, `find` "Excluir foto buttons" e conferir a contagem (sem duplicadas).
- **Campo com lixo** (ex.: SKU): `triple_click` no ref e redigitar. Posição: abrir o combobox e clicar na opção; o layout desloca, revalidar. OEM vira "chip".
- **IA do ML**: ao confirmar a categoria marca "Novo" e pode CORTAR o título (60/60): sempre rechecar Condição e Título. Gera descrição própria: apagar (ctrl+a, Delete) e digitar o template. Pode sugerir chaves/cilindro "Não": tratar como suposição.
- **Compatibilidade**: a seleção ZERA a cada novo "Buscar" e mudar Marca zera Modelo/Ano/Motor. Fazer UMA busca combinada, "Desmarcar todos" antes de marcar (o contador pode defasar), "Selecionar todos" e desmarcar os indevidos. Filtro Motor "1.6" traz também o THP turbo: filtrar por Versão e conferir a tabela. Mesmo assim o ML pode salvar TODOS: após "Salvar e continuar" conferir "(N) compatibilidades salvas" e remover as indevidas (busca "Thp" → Desmarcar todos → Selecionar todos → Excluir → Confirmar). Sem lado/posição confirmado, não marcar posições.
- **Dropdown de filtros**: clicar na caixa "Buscar" antes de digitar; com o dropdown de Ano aberto, o 1º clique em outro filtro só o fecha.
- **Planilha**: ver `../anuncio-ml/references/planilha.md` (`type` com tabulação não muda de célula; usar `key Tab`; Tab da coluna B pula a cinza C).
