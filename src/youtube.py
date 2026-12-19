"""Publicação automática de Shorts no YouTube (YouTube Data API v3).

Credenciais (segredos do GitHub): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
— obtidas uma vez no Google Cloud + OAuth Playground (escopo youtube.upload).
"""
import json
import os

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"


class YouTubeError(RuntimeError):
    pass


def access_token(client_id, client_secret, refresh_token):
    r = requests.post(TOKEN_URL, data={"client_id": client_id, "client_secret": client_secret,
                                       "refresh_token": refresh_token,
                                       "grant_type": "refresh_token"}, timeout=30)
    d = r.json()
    if "access_token" not in d:
        raise YouTubeError(f"não foi possível obter acesso: {d.get('error')} {d.get('error_description', '')}")
    return d["access_token"]


def enviar_short(token, caminho, titulo, descricao, tags=None, ia=True, categoria="28"):
    """Envia o vídeo como público. Vertical e com menos de 3 min vira Short sozinho."""
    meta = {
        "snippet": {
            "title": titulo[:100],
            "description": descricao[:4900],
            "tags": (tags or [])[:15],
            "categoryId": categoria,  # 28 = Ciência e tecnologia
            "defaultLanguage": "pt-BR",
            "defaultAudioLanguage": "pt-BR",
        },
        "status": {
            "privacyStatus": os.environ.get("YT_PRIVACIDADE", "public"),
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": bool(ia),  # aviso oficial de conteúdo sintético/IA
        },
    }
    tamanho = os.path.getsize(caminho)
    ini = requests.post(
        UPLOAD_URL, params={"uploadType": "resumable", "part": "snippet,status"},
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(tamanho)},
        data=json.dumps(meta), timeout=60)
    if ini.status_code != 200 or "Location" not in ini.headers:
        raise YouTubeError(f"início do envio falhou ({ini.status_code}): {ini.text[:300]}")
    with open(caminho, "rb") as f:
        up = requests.put(ini.headers["Location"], data=f,
                          headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4",
                                   "Content-Length": str(tamanho)}, timeout=600)
    if up.status_code not in (200, 201):
        raise YouTubeError(f"envio falhou ({up.status_code}): {up.text[:300]}")
    d = up.json()
    return d["id"], d.get("status", {}).get("privacyStatus")


def comentar(token, video_id, texto):
    """Publica o primeiro comentário (precisa do escopo youtube.force-ssl).
    A API não permite fixar comentários: fixe pelo app se quiser."""
    r = requests.post("https://www.googleapis.com/youtube/v3/commentThreads", params={"part": "snippet"},
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                      data=json.dumps({"snippet": {"videoId": video_id,
                                                   "topLevelComment": {"snippet": {"textOriginal": texto}}}}),
                      timeout=30)
    if r.status_code not in (200, 201):
        raise YouTubeError(f"comentário falhou ({r.status_code}): {r.text[:250]}")
    return r.json()["id"]
