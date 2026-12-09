#!/usr/bin/env python3
"""Trata fotos brutas de peças para o Mercado Livre (Ruby Auto Peças).

Para cada foto: remove o fundo na API do PhotoRoom (Remove Background,
POST /v1/segment), recorta na peça, centraliza num fundo branco no tamanho
padrão da loja (1500x2000) e salva JPG numerado na ordem recebida.

Uso:
  tratar_fotos.py --saida PASTA [--manter 2,5] FOTO1 FOTO2 ...
  tratar_fotos.py --saldo

  --manter   posições (1 = primeira foto) que NÃO passam pela API: vão como
             estão (close do código gravado, etiqueta, detalhe que ocupa o
             quadro inteiro). Não gastam crédito.
  --margem   respiro em volta da peça, fração do quadro (padrão 0.04).
  --tamanho  LxA do quadro final (padrão 1500x2000).
  --sandbox  usa a chave em modo sandbox (grátis, sai com marca d'água; só teste).
  --refazer  ignora o cache e trata tudo de novo (gasta crédito de novo).
  --motor    photoroom (padrão, paga por foto) ou local (rembg, grátis e
             offline, sem limite mensal; qualidade abaixo do PhotoRoom em
             peça com muitos vãos/fios finos — conferir sempre o resultado).

Chave: variável PHOTOROOM_API_KEY ou arquivo ~/.config/photoroom/api_key.
A chave nunca é impressa. Com --motor local não precisa de chave nem de
internet depois da primeira vez (baixa um modelo de ~180MB uma única vez).

Saída (stdout): JSON com, por foto, origem, arquivo final, modo
(tratada | mantida | cache) e avisos. Código de saída 0 = todas ok,
1 = alguma falhou (o JSON diz qual), 2 = erro de uso/configuração.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from PIL import Image, ImageOps

MODELO_LOCAL = "isnet-general-use"
_sessao_local = None
_trava_local = threading.Lock()

SEGMENT_URL = os.environ.get("PHOTOROOM_SEGMENT_URL", "https://sdk.photoroom.com/v1/segment")
ACCOUNT_URL = os.environ.get("PHOTOROOM_ACCOUNT_URL", "https://image-api.photoroom.com/v2/account")
ARQ_CHAVE = Path.home() / ".config" / "photoroom" / "api_key"
CACHE = ".tratamento.json"
LADO_MAX_ENVIO = 6000  # limite da API no lado maior
EXT_DIRETAS = {".jpg", ".jpeg", ".png", ".webp"}  # o ML aceita sem conversão
ALFA_MIN = 16  # abaixo disso o pixel conta como fundo


class Falha(Exception):
    pass


def ler_chave(sandbox):
    chave = os.environ.get("PHOTOROOM_API_KEY", "").strip()
    if not chave and ARQ_CHAVE.exists():
        chave = ARQ_CHAVE.read_text().strip()
    if not chave:
        raise Falha(
            f"Chave do PhotoRoom não configurada. Criar em https://www.photoroom.com/api "
            f"e salvar em {ARQ_CHAVE} (só a chave, uma linha)."
        )
    if sandbox and not chave.startswith("sandbox_"):
        chave = "sandbox_" + chave
    return chave


def sha1(caminho):
    h = hashlib.sha1()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def preparar_envio(caminho):
    """Devolve (bytes, nome, tamanho_original|None). Corrige rotação EXIF e
    reduz fotos acima do limite; o resto vai byte a byte."""
    try:
        im = Image.open(caminho)
        im.load()
    except Exception:
        # HEIC e afins: o Pillow não abre, mas a API aceita. Vai como está.
        return Path(caminho).read_bytes(), Path(caminho).name, None
    orient = im.getexif().get(0x0112, 1)
    grande = max(im.size) > LADO_MAX_ENVIO
    if orient == 1 and not grande and Path(caminho).suffix.lower() in EXT_DIRETAS:
        return Path(caminho).read_bytes(), Path(caminho).name, im.size
    im = ImageOps.exif_transpose(im)
    if grande:
        im.thumbnail((LADO_MAX_ENVIO, LADO_MAX_ENVIO), Image.LANCZOS)
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=95)
    return buf.getvalue(), Path(caminho).stem + ".jpg", im.size


def remover_fundo(caminho, chave):
    dados, nome, tam = preparar_envio(caminho)
    ultimo = None
    for tentativa in range(4):
        try:
            r = requests.post(
                SEGMENT_URL,
                headers={"x-api-key": chave, "Accept": "image/png, application/json"},
                files={"image_file": (nome, dados)},
                data={"format": "png", "channels": "rgba", "size": "full"},
                timeout=120,
            )
        except requests.RequestException as e:
            ultimo = f"rede: {type(e).__name__}"
            time.sleep(2 * (tentativa + 1))
            continue
        if r.status_code == 200:
            return Image.open(io.BytesIO(r.content)).convert("RGBA"), tam
        if r.status_code == 402:
            raise Falha("PhotoRoom: sem créditos (402). Conferir o plano em https://www.photoroom.com/api")
        if r.status_code in (401, 403):
            raise Falha("PhotoRoom: chave recusada (403). Conferir a chave salva.")
        if r.status_code == 429 or r.status_code >= 500:
            ultimo = f"HTTP {r.status_code}"
            time.sleep(3 * (tentativa + 1))
            continue
        raise Falha(f"PhotoRoom: HTTP {r.status_code}: {r.text[:200]}")
    raise Falha(f"PhotoRoom não respondeu depois de 4 tentativas ({ultimo}).")


def remover_fundo_local(caminho):
    """Mesma ideia, mas offline: modelo de código aberto (rembg) rodando na
    máquina. Sem custo, sem limite, mas borda sai pior em peça com vãos/fios
    finos (ex.: chicote) — por isso a conferência foto a foto é obrigatória."""
    global _sessao_local
    try:
        from rembg import new_session, remove
    except ImportError:
        raise Falha(
            "Motor local (rembg) não instalado. Rodar: pip3 install --user 'rembg[cpu]'"
        )
    with _trava_local:
        if _sessao_local is None:
            _sessao_local = new_session(MODELO_LOCAL)
    dados, _, tam = preparar_envio(caminho)
    try:
        saida = remove(dados, session=_sessao_local)
    except Exception as e:
        raise Falha(f"rembg falhou: {type(e).__name__}: {e}")
    return Image.open(io.BytesIO(saida)).convert("RGBA"), tam


def compor(recorte, tam_original, quadro, margem):
    """Recorta na peça, centraliza no quadro branco. Devolve (imagem, avisos)."""
    avisos = []
    alfa = recorte.getchannel("A").point(lambda v: 255 if v >= ALFA_MIN else 0)
    caixa = alfa.getbbox()
    if not caixa:
        raise Falha("o recorte voltou vazio (a API não achou a peça).")
    L, A = recorte.size
    e, t, d, b = caixa
    visiveis = sum(alfa.histogram()[255:]) / float(L * A)
    if visiveis < 0.02:
        avisos.append(f"peça ocupa só {visiveis:.1%} da foto: conferir se o recorte pegou a peça certa")
    if visiveis > 0.97:
        avisos.append("quase nada foi removido: a foto pode não ter fundo para tirar (usar --manter?)")
    lados = [n for n, enc in (("esquerda", e <= 1), ("topo", t <= 1), ("direita", d >= L - 1), ("base", b >= A - 1)) if enc]
    if lados:
        avisos.append("peça encosta na borda da foto original (" + ", ".join(lados) + "): pode estar cortada")

    peca = recorte.crop(caixa)
    ql, qa = quadro
    area_l, area_a = ql * (1 - 2 * margem), qa * (1 - 2 * margem)
    escala = min(area_l / peca.width, area_a / peca.height)
    if escala > 1.5:
        avisos.append(f"peça pequena na foto, ampliada {escala:.1f}x: pode perder nitidez")
    novo = (max(1, round(peca.width * escala)), max(1, round(peca.height * escala)))
    peca = peca.resize(novo, Image.LANCZOS)
    fundo = Image.new("RGB", quadro, (255, 255, 255))
    fundo.paste(peca, ((ql - novo[0]) // 2, (qa - novo[1]) // 2), peca)
    return fundo, avisos


def copiar_mantida(origem, destino_base):
    """Foto que não passa pela API. Só converte se o ML não aceitar o formato."""
    ext = Path(origem).suffix.lower()
    if ext in EXT_DIRETAS:
        destino = destino_base.with_suffix(".jpg" if ext == ".jpeg" else ext)
        shutil.copyfile(origem, destino)
        return destino
    try:
        try:
            import pillow_heif  # type: ignore

            pillow_heif.register_heif_opener()
        except ImportError:
            pass
        im = ImageOps.exif_transpose(Image.open(origem)).convert("RGB")
    except Exception:
        raise Falha(f"formato {ext} não abre aqui e o ML não aceita: pedir a foto em JPG.")
    destino = destino_base.with_suffix(".jpg")
    im.save(destino, "JPEG", quality=95)
    return destino


def tratar_uma(n, origem, saida, manter, chave, quadro, margem, cache, refazer, motor):
    item = {"n": n, "origem": str(origem), "arquivo": None, "modo": None, "avisos": [], "erro": None}
    try:
        if not Path(origem).is_file():
            raise Falha("arquivo não encontrado.")
        modo = "mantida" if manter else ("tratada" if motor == "photoroom" else "tratada-local")
        assinatura = f"{sha1(origem)}|{modo}|{quadro[0]}x{quadro[1]}|{margem}"
        antigo = cache.get(str(n))
        if not refazer and antigo and antigo.get("assinatura") == assinatura and Path(antigo["arquivo"]).is_file():
            item.update(arquivo=antigo["arquivo"], modo="cache", avisos=antigo.get("avisos", []))
            return item, antigo
        base = Path(saida) / str(n)
        for velho in Path(saida).glob(f"{n}.*"):
            velho.unlink()
        if manter:
            destino = copiar_mantida(origem, base)
        else:
            if motor == "photoroom":
                recorte, tam = remover_fundo(origem, chave)
            else:
                recorte, tam = remover_fundo_local(origem)
                item["avisos"].append("tratada com motor local (rembg): conferir borda com mais atenção que o normal")
            final, avisos_compor = compor(recorte, tam, quadro, margem)
            item["avisos"].extend(avisos_compor)
            destino = base.with_suffix(".jpg")
            final.save(destino, "JPEG", quality=93, subsampling=0, optimize=True)
        item.update(arquivo=str(destino), modo=modo)
        return item, {"assinatura": assinatura, "arquivo": str(destino), "origem": str(origem), "avisos": item["avisos"]}
    except Falha as e:
        item["erro"] = str(e)
        return item, None


def saldo(chave):
    r = requests.get(ACCOUNT_URL, headers={"x-api-key": chave}, timeout=30)
    if r.status_code != 200:
        raise Falha(f"PhotoRoom: HTTP {r.status_code} ao consultar o saldo.")
    return r.json()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("fotos", nargs="*")
    p.add_argument("--saida")
    p.add_argument("--manter", default="")
    p.add_argument("--margem", type=float, default=0.04)
    p.add_argument("--tamanho", default="1500x2000")
    p.add_argument("--sandbox", action="store_true")
    p.add_argument("--refazer", action="store_true")
    p.add_argument("--saldo", action="store_true")
    p.add_argument("--motor", choices=["photoroom", "local"], default="photoroom")
    a = p.parse_args()

    try:
        if a.saldo:
            print(json.dumps(saldo(ler_chave(a.sandbox)), ensure_ascii=False))
            return 0
        if not a.fotos or not a.saida:
            p.error("informar --saida e ao menos uma foto")
        if not 0 <= a.margem < 0.4:
            p.error("--margem deve ficar entre 0 e 0.4")
        try:
            quadro = tuple(int(v) for v in a.tamanho.lower().split("x"))
            assert len(quadro) == 2 and min(quadro) >= 500
        except (ValueError, AssertionError):
            p.error("--tamanho no formato LxA, ex.: 1500x2000")
        manter = {int(v) for v in a.manter.replace(" ", "").split(",") if v}
        fora = [m for m in manter if not 1 <= m <= len(a.fotos)]
        if fora:
            p.error(f"--manter fora do intervalo 1..{len(a.fotos)}: {fora}")
        precisa_motor = len(manter) < len(a.fotos)
        chave = ler_chave(a.sandbox) if precisa_motor and a.motor == "photoroom" else None
    except Falha as e:
        print(json.dumps({"erro": str(e)}, ensure_ascii=False))
        return 2

    saida = Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    arq_cache = saida / CACHE
    cache = json.loads(arq_cache.read_text()) if arq_cache.exists() else {}

    def tarefa(par):
        n, foto = par
        return tratar_uma(n, foto, saida, n in manter, chave, quadro, a.margem, cache, a.refazer, a.motor)

    # Motor local: sequencial (um modelo de ~180MB carregado na memória; rodar
    # em paralelo só gastaria RAM/CPU à toa numa máquina comum).
    workers = 1 if a.motor == "local" else 3
    with ThreadPoolExecutor(max_workers=workers) as pool:
        resultados = list(pool.map(tarefa, enumerate(a.fotos, start=1)))

    novo_cache = {}
    for item, reg in resultados:
        if reg:
            novo_cache[str(item["n"])] = reg
    arq_cache.write_text(json.dumps(novo_cache, ensure_ascii=False, indent=1))

    itens = [item for item, _ in resultados]
    resumo = {
        "saida": str(saida),
        "fotos": [i["arquivo"] for i in itens],
        "creditos_usados": sum(1 for i in itens if i["modo"] == "tratada"),
        "tratadas_local": sum(1 for i in itens if i["modo"] == "tratada-local"),
        "itens": itens,
    }
    print(json.dumps(resumo, ensure_ascii=False, indent=1))
    return 1 if any(i["erro"] for i in itens) else 0


if __name__ == "__main__":
    sys.exit(main())
