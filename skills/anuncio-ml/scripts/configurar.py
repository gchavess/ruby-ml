#!/usr/bin/env python3
"""Configuração interativa de um PC novo (vendedor ou sócio) para as skills do ML
da Ruby Auto Peças. Funciona em Windows e Linux. Não precisa editar nada à mão.

Grava:
  ~/.config/planilha-ruby/config.json   {"url": ..., "token": "<senha individual>"}
    usado por planilha_api.py e ml_api.py (modo planilha) para reservar/fechar
    peça, consultar a própria comissão e obter o access token do ML.
  ~/.config/photoroom/api_key           chave do PhotoRoom (texto puro)
    usada por tratar_fotos.py para remover o fundo das fotos.

Os dois arquivos ficam com permissão restrita ao dono (0o600) nos dois sistemas.
Nada é impresso de volta na tela depois de gravado.

Uso: python3 configurar.py
"""
import json
import os
import stat
import sys
from pathlib import Path

PLANILHA_CFG = Path.home() / ".config" / "planilha-ruby" / "config.json"
PHOTOROOM_CFG = Path.home() / ".config" / "photoroom" / "api_key"


def restringir(caminho: Path) -> None:
    """0o600 (só o dono lê/escreve), em Windows e Linux."""
    try:
        os.chmod(caminho, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass  # sistema de arquivos sem suporte a isso (raro); segue em frente


def perguntar(rotulo: str, obrigatorio: bool = True, segredo: bool = False) -> str:
    import getpass
    ler = getpass.getpass if segredo else input
    while True:
        valor = ler(f"{rotulo}: ").strip()
        if valor or not obrigatorio:
            return valor
        print("  (não pode ficar em branco)")


def configurar_planilha() -> None:
    print("\n== Planilha (reservar/fechar peça, comissão, token do ML) ==")
    if PLANILHA_CFG.exists():
        atual = json.loads(PLANILHA_CFG.read_text())
        print(f"Já existe uma configuração em {PLANILHA_CFG} (url: {atual.get('url', '?')[:50]}...).")
        if perguntar("Sobrescrever? (s/N)", obrigatorio=False).lower() != "s":
            print("Mantido como estava.")
            return
    print("Pergunte ao responsável pela planilha (sócio) o URL do Apps Script (termina em /exec)")
    print("e a sua senha individual (uma por pessoa, nunca compartilhada).")
    url = perguntar("URL do Apps Script (/exec)")
    token = perguntar("Sua senha individual", segredo=True)
    PLANILHA_CFG.parent.mkdir(parents=True, exist_ok=True)
    PLANILHA_CFG.write_text(json.dumps({"url": url, "token": token}, ensure_ascii=False, indent=1))
    restringir(PLANILHA_CFG)
    print(f"Gravado em {PLANILHA_CFG}.")


def configurar_photoroom() -> None:
    print("\n== PhotoRoom (remoção de fundo das fotos) ==")
    if PHOTOROOM_CFG.exists():
        print(f"Já existe uma chave em {PHOTOROOM_CFG}.")
        if perguntar("Sobrescrever? (s/N)", obrigatorio=False).lower() != "s":
            print("Mantida como estava.")
            return
    print("Peça a chave da conta PhotoRoom da loja a um sócio (ou crie uma em")
    print("https://www.photoroom.com/api se for testar sozinho).")
    chave = perguntar("Chave da API do PhotoRoom", obrigatorio=False, segredo=True)
    if not chave:
        print("Pulado (pode configurar depois rodando este script de novo).")
        return
    PHOTOROOM_CFG.parent.mkdir(parents=True, exist_ok=True)
    PHOTOROOM_CFG.write_text(chave)
    restringir(PHOTOROOM_CFG)
    print(f"Gravado em {PHOTOROOM_CFG}.")


def main() -> int:
    print("Configuração da Ruby Auto Peças para este computador.")
    configurar_planilha()
    configurar_photoroom()
    print("\nPronto. Teste com:")
    print("  python3 planilha_api.py quem-sou")
    return 0


if __name__ == "__main__":
    sys.exit(main())
