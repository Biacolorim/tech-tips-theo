"""Renova o token do Instagram (vale 60 dias) e guarda o novo no segredo IG_TOKEN.

Roda sozinho toda semana pelo GitHub Actions (renovar-token-instagram.yml).
Precisa do segredo GH_PAT (token do GitHub com permissão de escrever segredos).
"""
import os
import subprocess
import sys

from src import instagram


def main():
    token = os.environ.get("IG_TOKEN", "")
    if not token:
        print("IG_TOKEN não configurado. Nada a renovar.")
        return
    novo = instagram.renovar_token(token)
    if not novo:
        sys.exit("Não foi possível renovar o token (veja a mensagem acima).")
    print(f"::add-mask::{novo}")
    if not os.environ.get("GH_TOKEN"):
        sys.exit("Token renovado, mas falta o segredo GH_PAT para salvá-lo no GitHub.")
    r = subprocess.run(["gh", "secret", "set", "IG_TOKEN", "--body", novo,
                        "--repo", os.environ.get("GITHUB_REPOSITORY", "")], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"Não consegui salvar o token novo: {r.stderr.strip()[:200]}")
    print("Token do Instagram renovado por mais 60 dias.")


if __name__ == "__main__":
    main()
