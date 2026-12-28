"""Publica no YouTube, como Shorts, os vídeos gerados hoje.

Segredos: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. Sem eles, só avisa e sai.
"""
import argparse
import csv
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

from src import youtube

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "data" / "youtube_publicados.json"
_dono, _, _repo = os.environ.get("GITHUB_REPOSITORY", "Biacolorim/tech-tips-theo").partition("/")
VITRINE = os.environ.get("VITRINE_URL") or f"https://{_dono.lower()}.github.io/{_repo}/"


def compre_ja(ln):
    if not ln.get("num"):
        return f"🛒 Compre já: toque na foto do canal e abra o link do perfil\n🛍️ {VITRINE}"
    return (f"🛒 Compre já: toque na foto do canal, abra o link do perfil e procure o produto nº {ln['num']}\n"
            f"🛍️ {VITRINE}?p={ln['num']}")


def montar(ln):
    produto = ln["produto"]
    loja = ln.get("loja") or "AliExpress"
    titulo = f"{produto} ⚡ Achado tech {loja} #Shorts"
    if len(titulo) > 100:
        titulo = f"{produto[:70].rstrip()} ⚡ #Shorts"
    legenda = (ln.get("legenda") or "").replace("🔗 Link na bio / comentários", "").strip()
    # nos Shorts os links do texto não são clicáveis; o do perfil do canal é
    legenda = re.sub(r"🛒 Compre já: link no perfil, produto nº \d+\n*", "", legenda)
    descricao = (f"{compre_ja(ln)}\n🔗 Link do produto: {ln['link_afiliado']}\n\n{legenda}")
    tags = ["tecnologia", "gadgets", "tech tips", loja.lower(), f"achados {loja.lower()}",
            "dicas de tecnologia", "shorts"] + produto.lower().split()[:5]
    return titulo, descricao, tags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", default=str(ROOT / "output" / date.today().isoformat()))
    args = ap.parse_args()

    cid, sec, rt = (os.environ.get(k, "") for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    if not (cid and sec and rt):
        print("YouTube não configurado (YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN). Pulando.")
        return
    pasta = Path(args.pasta)
    csv_path = pasta / "postagens.csv"
    if not csv_path.exists():
        print("Nenhum vídeo novo para publicar.")
        return
    with open(csv_path, encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))

    feitos = json.loads(LOG.read_text()) if LOG.exists() else []
    ja = {x["arquivo"] for x in feitos}
    try:
        token = youtube.access_token(cid, sec, rt)
    except youtube.YouTubeError as e:
        print(f"[erro] {e}")
        sys.exit(1)

    pendentes = [l for l in linhas if l.get("arquivo") and l["arquivo"].endswith(".mp4") and l["arquivo"] not in ja]
    erros = 0
    for ln in pendentes:
        titulo, descricao, tags = montar(ln)
        try:
            vid, priv = youtube.enviar_short(token, pasta / ln["arquivo"], titulo, descricao, tags)
            print(f"✔ Short publicado ({priv}): https://youtube.com/shorts/{vid}  {ln['produto']}")
            try:
                youtube.comentar(token, vid,
                                 f"{compre_ja(ln)}\n"
                                 f"👉 Se inscreva para ver uma dica de tecnologia todo dia!")
                print("✔ Comentário com o link publicado")
            except youtube.YouTubeError as e:  # extra: não derruba o Short
                print(f"[aviso] Comentário não publicado: {e}")
            feitos.insert(0, {"arquivo": ln["arquivo"], "produto": ln["produto"], "video_id": vid,
                              "privacidade": priv, "num": int(ln.get("num") or 0), "data": date.today().isoformat()})
        except youtube.YouTubeError as e:
            print(f"[erro] {ln['produto']}: {e}")
            erros += 1

    LOG.write_text(json.dumps(feitos[:500], ensure_ascii=False, indent=1))
    if pendentes and erros == len(pendentes):
        sys.exit(1)


if __name__ == "__main__":
    main()
