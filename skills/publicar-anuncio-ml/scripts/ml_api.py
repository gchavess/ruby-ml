#!/usr/bin/env python3
"""Cliente mínimo da API oficial do Mercado Livre (Ruby Auto Peças).

Substitui a publicação pelo navegador (os termos do site proíbem sistemas
automatizados no painel logado; a API é o canal oficial).

Dois modos de obter o token (escolhido sozinho):
  planilha (padrão)  sem tokens.json local: pede o access token ao Apps Script da planilha
                     (~/.config/planilha-ruby/config.json, senha individual). Client secret e
                     refresh token ficam só lá; vários PCs/vendedores usam a mesma conta sem se derrubar.
  local (antigo)     com ~/.config/ml-api/tokens.json: renova aqui. Só para migrar (migrar-token).

Arquivos (nunca impressos, permissão 600), em ~/.config/ml-api/:
  acesso.json      cache do access token vindo da planilha (vale ~6 h; sem refresh token)
  config.json, client_secret, tokens.json, state   só no modo local (antigo)
  publicados.log   uma linha por anúncio criado (item, SKU, título)

Comandos:
  auth-url                     imprime o link para autorizar o app na conta da loja (sócio)
  auth-code                    lê a URL de retorno (stdin) e autoriza (no modo planilha, a troca é feita lá)
  migrar-token                 modo local -> planilha: envia credenciais + refresh token ao Apps Script
                               (sem imprimir nada) e aposenta o tokens.json local. Uma vez, no PC do sócio.
  me                           dados da conta + tag user_product_seller (define o formato de publicação)
  pictures ARQ...              envia fotos (ordem preservada) e imprime os picture ids em JSON
  validate PAYLOAD.json        valida o anúncio SEM criar nada
  publish PAYLOAD.json --yes   cria o anúncio (recusa SKU que já existe na conta do ML; --force ignora)
  description ITEM TEXTO.txt   grava a descrição (texto puro)
  compat ITEM COMPAT.json      grava compatibilidades de veículos
  flex ITEM                    ativa Envios Flex no anúncio
  get ITEM                     lê o anúncio
  api METODO CAMINHO [ARQ.json] chamada livre (GET/POST/PUT) para o que faltar

Saída: JSON em stdout. Código 0 = ok, 1 = erro da API (o corpo vem no JSON),
2 = uso/configuração (falta config, token, etc.).
"""
import argparse
import json
import os
import secrets
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests

DIR = Path.home() / ".config" / "ml-api"
F_CONFIG, F_SECRET, F_TOKENS = DIR / "config.json", DIR / "client_secret", DIR / "tokens.json"
F_STATE, F_LOG, F_ACESSO = DIR / "state", DIR / "publicados.log", DIR / "acesso.json"
F_PLANILHA = Path.home() / ".config" / "planilha-ruby" / "config.json"
API = os.environ.get("ML_API_URL", "https://api.mercadolibre.com")
AUTH = os.environ.get("ML_AUTH_URL", "https://auth.mercadolivre.com.br/authorization")
SITE = "MLB"


class Uso(Exception):
    pass


def out(obj, code=0):
    print(json.dumps(obj, ensure_ascii=False, indent=1))
    return code


def gravar_600(caminho, texto):
    DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(DIR, 0o700)
    tmp = caminho.with_suffix(caminho.suffix + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(texto)
    os.replace(tmp, caminho)  # atômico: refresh token é de uso único, não pode se perder


def config():
    if not F_CONFIG.exists() or not F_SECRET.exists():
        raise Uso(
            f"Faltam {F_CONFIG} (client_id e redirect_uri) e/ou {F_SECRET} (chave secreta). "
            "Criar o app no DevCenter e salvar você mesmo; ver references/api-setup.md."
        )
    for f in (F_CONFIG, F_SECRET):
        os.chmod(f, 0o600)  # a chave é sua e só sua: corrige se foi criada com permissão aberta
    c = json.loads(F_CONFIG.read_text())
    if not c.get("client_id") or not str(c.get("redirect_uri", "")).startswith("https://"):
        raise Uso("config.json precisa de client_id e redirect_uri começando com https://")
    c["client_secret"] = F_SECRET.read_text().strip()
    return c


def pedir_token(corpo):
    r = requests.post(f"{API}/oauth/token", data=corpo, headers={"Accept": "application/json"}, timeout=60)
    if r.status_code != 200:
        raise Uso(f"ML recusou o token (HTTP {r.status_code}): {r.text[:300]}")
    t = r.json()
    t["obtido_em"] = int(time.time())
    gravar_600(F_TOKENS, json.dumps(t))
    return t


def modo():
    forcado = os.environ.get("ML_MODO", "").strip().lower()  # só para configurar do zero (ML_MODO=local)
    if forcado in ("local", "planilha"):
        return forcado
    return "local" if F_TOKENS.exists() else "planilha"


def planilha(corpo):
    """Chama o Apps Script da planilha com a senha individual. Nunca imprime a senha."""
    if not F_PLANILHA.exists():
        raise Uso(f"Falta {F_PLANILHA} (url + senha individual). Ver anuncio-ml/references/planilha-api-setup.md.")
    c = json.loads(F_PLANILHA.read_text())
    try:
        r = requests.post(c["url"], json={**corpo, "token": c["token"]}, timeout=90, allow_redirects=True)
        d = r.json()
    except (requests.RequestException, ValueError) as e:
        raise Uso(f"falha ao falar com o script da planilha: {type(e).__name__}")
    if not d.get("ok"):
        raise Uso(f"planilha recusou ({corpo.get('acao')}): {d.get('erro')}")
    return d


def acesso_planilha(forcar=False):
    if not forcar and F_ACESSO.exists():
        a = json.loads(F_ACESSO.read_text())
        if time.time() < a.get("expira_em", 0) - 300:
            return a
    d = planilha({"acao": "ml_token"})
    a = {"access_token": d["access_token"], "expira_em": d["expira_em"], "user_id": d.get("user_id")}
    gravar_600(F_ACESSO, json.dumps(a))
    return a


def token_valido(forcar=False):
    if modo() == "planilha":
        return acesso_planilha(forcar)["access_token"]
    t = json.loads(F_TOKENS.read_text())
    if time.time() < t["obtido_em"] + t.get("expires_in", 21600) - 300:
        return t["access_token"]
    c = config()
    novo = pedir_token(
        {"grant_type": "refresh_token", "client_id": c["client_id"], "client_secret": c["client_secret"], "refresh_token": t["refresh_token"]}
    )
    return novo["access_token"]


def chamar(metodo, caminho, json_corpo=None, arquivos=None, tentativas=4):
    h = {"Authorization": f"Bearer {token_valido()}", "Accept": "application/json"}
    renovado = False
    for i in range(tentativas):
        r = requests.request(metodo, f"{API}{caminho}", headers=h, json=json_corpo, files=arquivos, timeout=120)
        if r.status_code == 401 and modo() == "planilha" and not renovado:
            # cache local velho (token renovado por outro PC antes do prazo): pede de novo, uma vez
            h["Authorization"] = f"Bearer {token_valido(forcar=True)}"
            renovado = True
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(3 * (i + 1))  # limite por minuto: espaçar, nunca insistir em rajada
            continue
        break
    try:
        corpo = r.json() if r.text else {}
    except ValueError:
        corpo = {"texto": r.text[:500]}
    time.sleep(0.4)
    return r.status_code, corpo


def sku_do_payload(p):
    for a in p.get("attributes", []):
        if a.get("id") == "SELLER_SKU":
            return a.get("value_name")
    return None


def id_usuario():
    if modo() == "planilha":
        uid = acesso_planilha().get("user_id")
        if uid:
            return uid
    st, u = chamar("GET", "/users/me")
    if st != 200:
        raise Uso(f"não consegui ler a conta (HTTP {st})")
    return u["id"]


def itens_com_sku(sku):
    """Anúncios da conta com esse SKU (qualquer status). Falha = recusa: sem checagem, não publica."""
    from urllib.parse import quote

    st, r = chamar("GET", f"/users/{id_usuario()}/items/search?seller_sku={quote(sku)}")
    if st != 200:
        raise Uso(f"não consegui checar SKU repetido no ML (HTTP {st}); tente de novo ou use --force sabendo o risco")
    return list(r.get("results") or [])


def cmd_migrar_token(_):
    if modo() != "local":
        raise Uso("Não há tokens.json local: este PC já usa o token da planilha (nada a migrar).")
    c = config()
    t = json.loads(F_TOKENS.read_text())
    d = planilha({"acao": "ml_configurar", "client_id": c["client_id"], "client_secret": c["client_secret"],
                  "redirect_uri": c["redirect_uri"], "refresh_token": t["refresh_token"]})
    # o refresh token local já foi gasto pela planilha: aposentar para este PC não renovar mais aqui
    destino = F_TOKENS.with_name("tokens.json.migrado-" + time.strftime("%Y%m%d-%H%M%S"))
    os.replace(F_TOKENS, destino)
    F_ACESSO.unlink(missing_ok=True)
    return out({"migrado": True, "user_id": d.get("user_id"), "tokens_local_aposentado": destino.name, "modo_agora": modo()})


def cmd_auth_url(_):
    if modo() == "planilha":
        return out({"abrir_no_navegador_logado_na_conta_da_loja": planilha({"acao": "ml_auth_url"})["url"]})
    c = config()
    estado = secrets.token_urlsafe(24)
    gravar_600(F_STATE, estado)
    from urllib.parse import urlencode

    q = urlencode({"response_type": "code", "client_id": c["client_id"], "redirect_uri": c["redirect_uri"], "state": estado})
    return out({"abrir_no_navegador_logado_na_conta_da_loja": f"{AUTH}?{q}"})


def cmd_auth_code(_):
    c = config()
    url = input("Cole aqui a URL completa para a qual o ML redirecionou (com ?code=...): ").strip()
    q = parse_qs(urlparse(url).query)
    if "code" not in q:
        raise Uso("A URL não tem ?code=")
    if modo() == "planilha":
        planilha({"acao": "ml_auth_code", "code": q["code"][0], "state": q.get("state", [None])[0]})
        F_ACESSO.unlink(missing_ok=True)
        return cmd_me(None)
    esperado = F_STATE.read_text().strip() if F_STATE.exists() else None
    if not esperado or q.get("state", [None])[0] != esperado:
        raise Uso("state ausente ou diferente do gerado por auth-url: recusado (proteção anti-CSRF). Rodar auth-url de novo.")
    pedir_token(
        {"grant_type": "authorization_code", "client_id": c["client_id"], "client_secret": c["client_secret"], "code": q["code"][0], "redirect_uri": c["redirect_uri"]}
    )
    F_STATE.unlink(missing_ok=True)
    return cmd_me(None)


def cmd_me(_):
    s, u = chamar("GET", "/users/me")
    if s != 200:
        return out({"http": s, "erro": u}, 1)
    resumo = {k: u.get(k) for k in ("id", "nickname", "site_id", "tags", "status")}
    resumo["modelo_user_products"] = "user_product_seller" in (u.get("tags") or [])
    return out(resumo)


def cmd_pictures(a):
    ids = []
    for arq in a.arquivos:
        p = Path(arq)
        if not p.is_file():
            raise Uso(f"foto não encontrada: {arq}")
        tipo = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
        # bytes (não o handle): se der 429 e o envio for repetido, o corpo continua inteiro
        s, r = chamar("POST", "/pictures/items/upload", arquivos={"file": (p.name, p.read_bytes(), tipo)})
        if s not in (200, 201):
            return out({"http": s, "foto": arq, "erro": r, "enviadas_antes": ids}, 1)
        ids.append(r["id"])
    return out({"picture_ids": ids})


def carregar(arq):
    return json.loads(Path(arq).read_text())


def cmd_validate(a):
    s, r = chamar("POST", "/items/validate", json_corpo=carregar(a.payload))
    causas = r.get("cause", []) if isinstance(r, dict) else []
    erros = [c for c in causas if c.get("type") == "error"]
    avisos = [c for c in causas if c.get("type") != "error"]
    # Na conta da loja o validate devolve HTTP 400 mesmo quando a única causa é o aviso
    # "shipping.lost_me1_by_user" (conta sem ME1, normal). Só `type: error` reprova.
    ok = s in (200, 204) or (s == 400 and causas and not erros)
    return out({"http": s, "valido": bool(ok), "erros": erros, "avisos": [f"{c.get('code')}: {c.get('message')}" for c in avisos], "resposta": None if ok else r}, 0 if ok else 1)


def cmd_publish(a):
    if not a.yes:
        raise Uso("publish cria um anúncio de verdade. Só rodar com --yes depois da autorização do usuário.")
    p = carregar(a.payload)
    sku = sku_do_payload(p)
    if sku and not a.force:
        if F_LOG.exists():
            for linha in F_LOG.read_text().splitlines():
                if linha.split("\t")[1:2] == [sku]:
                    raise Uso(f"SKU {sku} já publicado ({linha.split(chr(9))[0]}). Anúncio duplicado é moderado pelo ML; use --force só se for intencional.")
        ja = itens_com_sku(sku)  # na conta inteira: pega o que outro PC/vendedor publicou
        if ja:
            raise Uso(f"SKU {sku} já existe na conta do ML ({', '.join(ja)}). Anúncio duplicado é moderado pelo ML; use --force só se for intencional.")
    s, r = chamar("POST", "/items", json_corpo=p)
    if s not in (200, 201):
        return out({"http": s, "erro": r}, 1)
    DIR.mkdir(parents=True, exist_ok=True)
    with open(F_LOG, "a") as f:
        f.write(f"{r.get('id')}\t{sku}\t{r.get('title') or p.get('family_name')}\t{r.get('permalink')}\n")
    return out({"http": s, "id": r.get("id"), "permalink": r.get("permalink"), "status": r.get("status"), "sub_status": r.get("sub_status"), "title": r.get("title"), "tags": r.get("tags")})


def cmd_description(a):
    texto = Path(a.texto).read_text()
    s, r = chamar("POST", f"/items/{a.item}/description", json_corpo={"plain_text": texto})
    return out({"http": s, "resposta": r}, 0 if s in (200, 201) else 1)


def cmd_compat(a):
    s, r = chamar("POST", f"/items/{a.item}/compatibilities", json_corpo=carregar(a.arquivo))
    return out({"http": s, "resposta": r}, 0 if s in (200, 201) else 1)


def cmd_flex(a):
    s, r = chamar("POST", f"/flex/sites/{SITE}/items/{a.item}/v2")
    return out({"http": s, "resposta": r}, 0 if s in (200, 201, 204) else 1)


def cmd_get(a):
    s, r = chamar("GET", f"/items/{a.item}")
    return out({"http": s, "resposta": r}, 0 if s == 200 else 1)


def cmd_api(a):
    corpo = carregar(a.arquivo) if a.arquivo else None
    if a.metodo.upper() not in ("GET", "POST", "PUT"):
        raise Uso("só GET/POST/PUT (DELETE de anúncio é decisão do usuário, fora do script)")
    s, r = chamar(a.metodo.upper(), a.caminho, json_corpo=corpo)
    return out({"http": s, "resposta": r}, 0 if 200 <= s < 300 else 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth-url").set_defaults(f=cmd_auth_url)
    sub.add_parser("auth-code").set_defaults(f=cmd_auth_code)
    sub.add_parser("me").set_defaults(f=cmd_me)
    sub.add_parser("migrar-token").set_defaults(f=cmd_migrar_token)
    x = sub.add_parser("pictures"); x.add_argument("arquivos", nargs="+"); x.set_defaults(f=cmd_pictures)
    x = sub.add_parser("validate"); x.add_argument("payload"); x.set_defaults(f=cmd_validate)
    x = sub.add_parser("publish"); x.add_argument("payload"); x.add_argument("--yes", action="store_true"); x.add_argument("--force", action="store_true"); x.set_defaults(f=cmd_publish)
    x = sub.add_parser("description"); x.add_argument("item"); x.add_argument("texto"); x.set_defaults(f=cmd_description)
    x = sub.add_parser("compat"); x.add_argument("item"); x.add_argument("arquivo"); x.set_defaults(f=cmd_compat)
    x = sub.add_parser("flex"); x.add_argument("item"); x.set_defaults(f=cmd_flex)
    x = sub.add_parser("get"); x.add_argument("item"); x.set_defaults(f=cmd_get)
    x = sub.add_parser("api"); x.add_argument("metodo"); x.add_argument("caminho"); x.add_argument("arquivo", nargs="?"); x.set_defaults(f=cmd_api)
    a = p.parse_args()
    try:
        return a.f(a)
    except Uso as e:
        return out({"erro": str(e)}, 2)
    except requests.RequestException as e:
        return out({"erro": f"rede: {type(e).__name__}"}, 1)


if __name__ == "__main__":
    sys.exit(main())
