"""Publica no Instagram, como Reels, os vídeos gerados hoje.

Uso (no GitHub Actions, depois de publicar o site com os vídeos):
  python publicar_instagram.py --site https://biacolorim.github.io/tech-tips-theo

Segredo IG_TOKEN (obrigatório) e IG_USER_ID (necessário no login unificado; no login do Instagram é descoberto pelo token).
"""
import argparse
import csv
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

import requests

from src import instagram

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "data" / "instagram_publicados.json"


def esperar_url(url, tentativas=40):
    for _ in range(tentativas):
        try:
            r = requests.head(url, timeout=20, allow_redirects=True)
            if r.status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(15)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--pasta", default=str(ROOT / "output" / date.today().isoformat()))
    args = ap.parse_args()

    user_id, token = os.environ.get("IG_USER_ID", ""), os.environ.get("IG_TOKEN", "")
    if not token:
        print("Instagram não configurado (falta o segredo IG_TOKEN). Pulando publicação.")
        return
    try:
        user_id = instagram.configurar(token, user_id)
    except instagram.InstagramError as e:
        print(f"[erro] {e}")
        sys.exit(1)

    csv_path = Path(args.pasta) / "postagens.csv"
    if not csv_path.exists():
        print("Nenhum vídeo novo para publicar.")
        return
    with open(csv_path, encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))

    feitos = json.loads(LOG.read_text()) if LOG.exists() else []
    ja = {x["arquivo"] for x in feitos}
    restante = instagram.limite_restante(user_id, token)
    if restante is not None:
        print(f"Cota de publicação restante nas últimas 24 h: {restante}")

    erros = 0
    for ln in linhas:
        if ln["arquivo"] in ja:
            continue
        if restante is not None and restante <= 0:
            print("Cota diária do Instagram atingida; o restante fica para a próxima execução.")
            break
        url = f"{args.site.rstrip('/')}/videos/{ln['arquivo']}"
        if not esperar_url(url):
            print(f"[erro] vídeo não ficou disponível em {url}")
            erros += 1
            continue
        try:
            mid = instagram.publicar_reel(user_id, token, url, ln["legenda"])
            print(f"✔ Reel publicado: {ln['produto']} (id {mid})")
            if os.environ.get("IG_STORIES", "true").lower() != "false":
                try:
                    sid = instagram.publicar_story(user_id, token, url)
                    print(f"✔ Story publicado (id {sid})")
                except Exception as e:  # o Story é um extra: falha não derruba o Reel
                    print(f"[aviso] Story não publicado: {e}")
            feitos.insert(0, {"arquivo": ln["arquivo"], "produto": ln["produto"],
                              "media_id": mid, "data": date.today().isoformat()})
            if restante is not None:
                restante -= 1
        except instagram.InstagramError as e:
            print(f"[erro] {ln['produto']}: {e}")
            erros += 1
        time.sleep(20)

    LOG.write_text(json.dumps(feitos[:500], ensure_ascii=False, indent=1))
    if erros and erros == len([l for l in linhas if l["arquivo"] not in ja]):
        sys.exit(1)  # tudo falhou: marca a execução com ❌ para você ver


if __name__ == "__main__":
    main()
