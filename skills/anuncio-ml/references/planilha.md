# Planilha de controle (reserva de linha e fechamento)

## PREFERIR A API (sem navegador)
Com `~/.config/planilha-ruby/config.json` configurado (ver `planilha-api-setup.md`), usar `scripts/planilha_api.py` em vez do Chrome:
- **Reservar (seção A):** `planilha_api.py reservar --veiculo V002 --peca "<provisório>" --categoria <lista fixa> --estado Bom --localizacao CX12`. O script calcula o código (maior do veículo em todas as linhas + 1), grava na primeira linha vazia sob trava, não toca na coluna C e devolve o que gravou e a linha de cima. Veículo novo: `V00N` (cria `V00N-001`; conferir o ID na aba Veículos antes). Checar no retorno: código, peça, CX; informar "Linha reservada: V00N-00M (linha X)".
- **Fechar (seção B):** `planilha_api.py fechar --codigo V00N-00M --peca "<título final>" --preco <valor> --link <permalink>`; mostrar o que voltou em `gravado` e `cadastrado_por` (coluna W: o dono da senha configurada; sócio registrando outra pessoa: `--cadastrado-por Lucas`). Código duplicado ou inexistente = erro: parar e avisar.
- **Conferir antes de publicar (B.1):** `planilha_api.py existe --codigo V00N-00M` deve devolver exatamente 1 linha.
- Sem o `config.json` ou com erro de rede: avisar o usuário; só usar o procedimento do Chrome abaixo se ele pedir.

Tudo abaixo é o procedimento antigo pelo Chrome (fallback), útil também para saber as regras de cada coluna.

Planilha: Google Sheets `Controle_Ruby_Auto_Pecas_2` (existem duas com esse nome: usar a de `modifiedTime` mais recente via `search_files`, `title contains 'Controle_Ruby_Auto_Pecas'`), aba **Peças**, em aba nova do Chrome da extensão (sem fechar as outras). O `read_file_content` do Drive só devolve 3 linhas: não serve.

## A. Reservar a linha (anuncio-ml, ANTES de pesquisar)
O código só é do anúncio depois de gravado: calcular sem gravar já causou colisão.

1. **Ler o estado real**: `fetch('https://docs.google.com/spreadsheets/d/<ID>/gviz/tq?tqx=out:csv&sheet=Pe%C3%A7as&range=A1:K400')` via `javascript_tool` na aba da planilha. Achar a ÚLTIMA linha com QUALQUER célula preenchida em A:K e a primeira vazia depois dela. Linha incompleta, sem código ou com colunas deslocadas conta como ocupada: nunca sobrescrever nem reaproveitar. Se algo parecer inconsistente (linha sem código, código repetido, dado na coluna errada), parar e avisar antes de gravar.
2. **Próximo código** = maior número do veículo (ex.: `V002-`) em TODAS as linhas (não vêm em ordem) + 1; conferir que o novo não aparece em nenhuma célula. Veículo novo: `V00N-001`, conferindo o ID na aba Veículos.
3. **Gravar** na primeira linha vazia. Antes de digitar, screenshot (`scale 0.5`) e achar a linha vazia pela tela (Name box `A<linha>`): o gviz pode vir sem código em linhas recém-digitadas e a numeração dele difere da tela (~3). Clicar na célula, `type`, `key Tab` entre colunas (`type` com tabulação NÃO muda de célula; a coluna C Veículo é fórmula cinza, não digitar nela):
   - **A Código**: o calculado. **B ID Veículo**: V001 = Versa 2016 LPZ9J74, V002 = Peugeot 308 2013 (outro carro: perguntar).
   - **D Peça**: provisório (peça + modelo + OEM). **E Categoria**: lista fixa (Motor, Câmbio, Suspensão, Freios, Direção, Arrefecimento, Escapamento, Lataria, Elétrica, Iluminação, Interior, Vidros, Rodas/Pneus, Outros; sem "Ar-condicionado": usar a mais próxima e avisar). **F Estado**: Bom (Regular se houver avaria visível).
   - **G Localização**: o CX. **H Data**: hoje, dd/mm/aaaa. **I Preço** e **J/K links**: em branco.
4. **Reler** pelo mesmo `fetch`: código, peça e CX nas colunas certas, linha de cima intacta, código sem duplicata (e sem destaque vermelho na tela). Se duplicou: Escape, limpar só o que você digitou e usar o próximo livre. Se C (fórmula) não preencheu, avisar o usuário.
5. Informar no pacote: "Linha reservada na planilha: V00N-00M (linha X)".

Se o usuário trocar o código (ex.: "é 023"), corrigir linha da planilha, SKU e linha CX da descrição (e, se já publicado, SKU e descrição no ML).

## B. Fechar a linha (publicar-anuncio-ml, DEPOIS do anúncio no ar)
Não criar linha nem calcular código: localizar pelo código do SKU e completar.
1. Antes do "pode publicar" (no resumo): `fetch` gviz confirmando que a linha existe e o código não está duplicado. Senão, parar e avisar.
2. Depois de publicar, preencher SOMENTE as células brancas, uma por vez: **Peça** (título final), **Preço** (o do usuário), **K Link Mercado Livre** e **W Cadastrado por** (o vendedor configurado neste PC, se vazia). Outros links só se o usuário tiver; Shopee/Facebook/OLX em branco. Corrigir Categoria/Estado/Localização/Data se errados ou vazios.
3. Clicar, esperar 1-2s, digitar, Tab/Enter. Listas suspensas: abrir e clicar na opção.
4. Reler com `fetch` e mostrar os valores gravados (e que nenhuma fórmula cinza mudou). Se a estrutura mudou (colunas novas/renomeadas), parar e perguntar.
5. Não dizer "pronto" sem isso gravado e conferido.
