#!/usr/bin/env python3
"""Salva em disco as fotos que o usuário anexou direto na conversa.

Foto colada/anexada no chat chega só como imagem, sem caminho de arquivo, e o
tratar_fotos.py precisa de arquivo. Este script lê o transcrito da sessão
atual (~/.claude/projects/<projeto>/<sessao>.jsonl) e grava os anexos, na
ordem em que foram enviados, como anexo-01.jpg, anexo-02.jpg...

Uso:
  extrair_anexos.py --saida PASTA [--mensagens N | --todas] [--sessao ID]

  (padrão)      anexos da ÚLTIMA mensagem do usuário que tem foto
  --mensagens N anexos das últimas N mensagens com foto (peça mandada em partes)
  --todas       todos os anexos da sessão
  --sessao ID   id da sessão (é o penúltimo trecho do caminho do scratchpad);
                sem isso usa o transcrito mais recente do projeto atual.
  --projeto DIR pasta do projeto em ~/.claude/projects (só para teste).

Saída (stdout): JSON com a lista de arquivos, tamanho em pixels e de qual
mensagem veio cada um. Código 2 = não achou transcrito ou anexo.

O formato do transcrito é interno do app e pode mudar: se este script não
achar nada, pedir ao usuário o caminho da pasta/arquivos das fotos.
"""
import argparse
import base64
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


def achar_transcrito(projeto, sessao):
    base = Path(projeto) if projeto else Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.getcwd())
    if sessao:
        arq = base / f"{sessao}.jsonl"
        return arq if arq.is_file() else None
    arqs = sorted(base.glob("*.jsonl"), key=lambda a: a.stat().st_mtime)
    return arqs[-1] if arqs else None


def mensagens_com_foto(arq):
    """Lista de mensagens do usuário; cada uma é a lista de (media_type, bytes)."""
    msgs = []
    with open(arq, encoding="utf-8", errors="replace") as f:
        for linha in f:
            try:
                o = json.loads(linha)
            except ValueError:
                continue
            if o.get("type") != "user":
                continue
            conteudo = (o.get("message") or {}).get("content")
            if not isinstance(conteudo, list):
                continue
            fotos = []
            for bloco in conteudo:  # só o nível de cima: imagem dentro de tool_result não é anexo
                if isinstance(bloco, dict) and bloco.get("type") == "image":
                    fonte = bloco.get("source") or {}
                    if fonte.get("type") == "base64" and fonte.get("data"):
                        fotos.append((fonte.get("media_type", "image/jpeg"), base64.b64decode(fonte["data"])))
            if fotos:
                msgs.append(fotos)
    return msgs


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--saida", required=True)
    p.add_argument("--mensagens", type=int, default=1)
    p.add_argument("--todas", action="store_true")
    p.add_argument("--sessao")
    p.add_argument("--projeto")
    a = p.parse_args()

    arq = achar_transcrito(a.projeto, a.sessao)
    if not arq:
        print(json.dumps({"erro": "transcrito da sessão não encontrado; pedir o caminho das fotos ao usuário."}, ensure_ascii=False))
        return 2
    msgs = mensagens_com_foto(arq)
    if not msgs:
        print(json.dumps({"erro": "nenhuma foto anexada nesta sessão; pedir o caminho das fotos ao usuário."}, ensure_ascii=False))
        return 2
    escolhidas = msgs if a.todas else msgs[-max(1, a.mensagens):]
    primeira_msg = len(msgs) - len(escolhidas) + 1

    saida = Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    for velho in saida.glob("anexo-*"):
        velho.unlink()

    itens, vistos, n = [], set(), 0
    for i, fotos in enumerate(escolhidas):
        for tipo, dados in fotos:
            marca = hashlib.sha1(dados).hexdigest()
            if marca in vistos:  # mesma foto mandada duas vezes
                continue
            vistos.add(marca)
            n += 1
            destino = saida / f"anexo-{n:02d}{EXT.get(tipo, '.jpg')}"
            destino.write_bytes(dados)
            item = {"n": n, "arquivo": str(destino), "mensagem": primeira_msg + i, "kb": round(len(dados) / 1024)}
            try:
                from PIL import Image

                item["pixels"] = "x".join(str(v) for v in Image.open(io.BytesIO(dados)).size)
            except Exception:
                pass
            itens.append(item)

    print(json.dumps({"saida": str(saida), "fotos": [i["arquivo"] for i in itens], "itens": itens}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
