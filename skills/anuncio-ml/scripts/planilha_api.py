#!/usr/bin/env python3
"""Reserva e fecha a linha da planilha Controle_Ruby_Auto_Pecas_2 por API
(Apps Script da própria planilha), sem abrir navegador.

Config (você cria; nunca impressa): ~/.config/planilha-ruby/config.json
  {"url": "https://script.google.com/macros/s/.../exec", "token": "<sua senha individual>"}
  Cada pessoa tem a própria senha (USUARIOS no Apps Script); o script sabe quem é pela senha.
Setup: references/planilha-api-setup.md.

Comandos:
  reservar --veiculo V002 --peca "Peça provisória" [--categoria Outros] [--estado Bom] [--localizacao CX12]
  fechar   --codigo V002-052 [--peca "Título final"] [--preco 89.9] [--link https://...] [--cadastrado-por Nome]
           (com --link, grava quem cadastrou na coluna W "Cadastrado por" se estiver vazia: o dono da senha;
            --cadastrado-por só vale para sócio; vendedor é sempre ele mesmo)
  existe   --codigo V002-052
  quem-sou                           nome e papel (socio/vendedor) da senha configurada
  vendas-listar                      linhas da aba Vendas (só leitura)
  pecas-listar                       código, veículo, peça e link de todas as peças (só leitura)
  vendas-lancar --arquivo linhas.json  grava vendas na aba Vendas (skill lancar-vendas-ml; cada linha pode
                                      trazer "vendedor"; vendedor só lança com vendedor = ele mesmo)
  minhas-comissoes                   comissão por mês (comissão/estorno/pago) de quem está logado

Saída: JSON. Código 0 = ok; 1 = o script da planilha recusou (ver "erro"); 2 = config/uso.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import requests

CFG = Path.home() / ".config" / "planilha-ruby" / "config.json"


def out(o, code=0):
    print(json.dumps(o, ensure_ascii=False, indent=1))
    return code


def chamar(corpo):
    if not CFG.exists():
        return out({"erro": f"Falta {CFG} ({{url, token}}). Ver references/planilha-api-setup.md."}, 2)
    os.chmod(CFG, 0o600)
    c = json.loads(CFG.read_text())
    try:
        r = requests.post(c["url"], json={**corpo, "token": c["token"]}, timeout=60, allow_redirects=True)
        d = r.json()
    except (requests.RequestException, ValueError) as e:
        return out({"erro": f"falha ao falar com o script da planilha: {type(e).__name__}"}, 1)
    return out(d, 0 if d.get("ok") else 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("reservar")
    x.add_argument("--veiculo", required=True); x.add_argument("--peca", required=True)
    x.add_argument("--categoria"); x.add_argument("--estado"); x.add_argument("--localizacao")
    x = s.add_parser("fechar")
    x.add_argument("--codigo", required=True); x.add_argument("--peca"); x.add_argument("--preco", type=float); x.add_argument("--link")
    x.add_argument("--categoria"); x.add_argument("--estado"); x.add_argument("--localizacao")
    x.add_argument("--cadastrado-por")
    x = s.add_parser("existe"); x.add_argument("--codigo", required=True)
    s.add_parser("quem-sou")
    s.add_parser("vendas-listar"); s.add_parser("pecas-listar"); s.add_parser("minhas-comissoes")
    x = s.add_parser("vendas-lancar"); x.add_argument("--arquivo", required=True)
    a = p.parse_args()
    if a.cmd == "vendas-lancar":
        corpo = {"linhas": json.loads(Path(a.arquivo).read_text())}
    else:
        corpo = {k: v for k, v in vars(a).items() if k != "cmd" and v is not None}
    corpo["acao"] = a.cmd.replace("-", "_")
    return chamar(corpo)


if __name__ == "__main__":
    sys.exit(main())
