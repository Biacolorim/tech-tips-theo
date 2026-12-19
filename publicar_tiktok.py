"""Envia os vídeos de hoje como rascunho para o TikTok do Theo.
Depois é só abrir a notificação no app, colar a legenda e publicar.

Segredos: TT_CLIENT_KEY, TT_CLIENT_SECRET, TT_REFRESH_TOKEN (e GH_PAT para
guardar o refresh token novo quando o TikTok trocar). Sem eles, só avisa e sai.
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

from src import tiktok

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "data" / "tiktok_enviados.json"


def salvar_refresh(novo):
    if not os.environ.get("GH_TOKEN"):
        print("[aviso] o TikTok trocou o refresh token, mas não há GH_PAT para guardá-lo. "
              "Crie o segredo GH_PAT (veja o README) para a conexão não expirar.")
        return
    print(f"::add-mask::{novo}")
    r = subprocess.run(["gh", "secret", "set", "TT_REFRESH_TOKEN", "--body", novo,
                        "--repo", os.environ.get("GITHUB_REPOSITORY", "")],
                       capture_output=True, text=True)
    print("Refresh token do TikTok atualizado." if r.returncode == 0
          else f"[aviso] não consegui salvar o refresh token: {r.stderr.strip()[:200]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", default=str(ROOT / "output" / date.today().isoformat()))
    args = ap.parse_args()

    ck, cs, rt = (os.environ.get(k, "") for k in ("TT_CLIENT_KEY", "TT_CLIENT_SECRET", "TT_REFRESH_TOKEN"))
    if not (ck and cs and rt):
        print("TikTok não configurado (TT_CLIENT_KEY / TT_CLIENT_SECRET / TT_REFRESH_TOKEN). Pulando.")
        return
    pasta = Path(args.pasta)
    csv_path = pasta / "postagens.csv"
    if not csv_path.exists():
        print("Nenhum vídeo novo para enviar.")
        return
    with open(csv_path, encoding="utf-8-sig") as f:
        linhas = [l for l in csv.DictReader(f, delimiter=";") if (l.get("arquivo") or "").endswith(".mp4")]

    try:
        token, novo_rt = tiktok.renovar(ck, cs, rt)
    except tiktok.TikTokError as e:
        print(f"[erro] {e}")
        sys.exit(1)
    if novo_rt != rt:
        salvar_refresh(novo_rt)

    feitos = json.loads(LOG.read_text()) if LOG.exists() else []
    ja = {x["arquivo"] for x in feitos}
    pendentes = [l for l in linhas if l["arquivo"] not in ja]
    erros = 0
    for ln in pendentes:
        try:
            pid = tiktok.enviar_rascunho(token, pasta / ln["arquivo"])
            st = None
            for _ in range(12):
                time.sleep(10)
                st = tiktok.status(token, pid)
                if st in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE", "FAILED"):
                    break
            if st == "FAILED":
                raise tiktok.TikTokError("o TikTok recusou o vídeo (status FAILED)")
            print(f"✔ Rascunho enviado ao TikTok ({st}): {ln['produto']}")
            feitos.insert(0, {"arquivo": ln["arquivo"], "produto": ln["produto"], "publish_id": pid,
                              "status": st, "data": date.today().isoformat()})
        except tiktok.TikTokError as e:
            print(f"[erro] {ln['produto']}: {e}")
            erros += 1

    LOG.write_text(json.dumps(feitos[:500], ensure_ascii=False, indent=1))
    if pendentes and erros == len(pendentes):
        sys.exit(1)


if __name__ == "__main__":
    main()
