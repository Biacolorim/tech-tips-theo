"""TikTok: envia cada vídeo como RASCUNHO para a caixa de entrada do app
(Content Posting API — Upload). A publicação final é feita por você no app,
como exigem as regras do TikTok (revisão humana antes de cada post).

Segredos: TT_CLIENT_KEY, TT_CLIENT_SECRET, TT_REFRESH_TOKEN.
"""
import math
import os

import requests

API = "https://open.tiktokapis.com/v2"
MB = 1024 * 1024


class TikTokError(RuntimeError):
    pass


def _json(r):
    try:
        d = r.json()
    except ValueError:
        raise TikTokError(f"resposta inválida ({r.status_code}): {r.text[:200]}")
    err = d.get("error") or {}
    if isinstance(err, dict) and err.get("code") not in (None, "ok"):
        raise TikTokError(f"{err.get('code')}: {err.get('message')}")
    if "error" in d and isinstance(d["error"], str):
        raise TikTokError(f"{d['error']}: {d.get('error_description', '')}")
    return d


def trocar_codigo(client_key, client_secret, code, redirect_uri):
    """Primeira conexão: troca o código da tela de autorização pelos tokens."""
    r = requests.post(f"{API}/oauth/token/", timeout=30,
                      headers={"Content-Type": "application/x-www-form-urlencoded"},
                      data={"client_key": client_key, "client_secret": client_secret, "code": code,
                            "grant_type": "authorization_code", "redirect_uri": redirect_uri})
    return _json(r)


def renovar(client_key, client_secret, refresh_token):
    """Devolve (access_token, refresh_token). O refresh token pode mudar."""
    r = requests.post(f"{API}/oauth/token/", timeout=30,
                      headers={"Content-Type": "application/x-www-form-urlencoded"},
                      data={"client_key": client_key, "client_secret": client_secret,
                            "grant_type": "refresh_token", "refresh_token": refresh_token})
    d = _json(r)
    if "access_token" not in d:
        raise TikTokError(f"não foi possível renovar o acesso: {d}")
    return d["access_token"], d.get("refresh_token") or refresh_token


def _plano_chunks(tamanho):
    if tamanho <= 64 * MB:
        return tamanho, 1
    chunk = 10 * MB
    return chunk, math.floor(tamanho / chunk)  # o último pedaço leva o resto


def enviar_rascunho(token, caminho):
    tamanho = os.path.getsize(caminho)
    chunk, total = _plano_chunks(tamanho)
    d = _json(requests.post(
        f"{API}/post/publish/inbox/video/init/", timeout=60,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"},
        json={"source_info": {"source": "FILE_UPLOAD", "video_size": tamanho,
                              "chunk_size": chunk, "total_chunk_count": total}}))
    publish_id, upload_url = d["data"]["publish_id"], d["data"]["upload_url"]

    with open(caminho, "rb") as f:
        for i in range(total):
            ini = i * chunk
            fim = tamanho - 1 if i == total - 1 else ini + chunk - 1
            f.seek(ini)
            parte = f.read(fim - ini + 1)
            r = requests.put(upload_url, data=parte, timeout=300,
                             headers={"Content-Type": "video/mp4",
                                      "Content-Range": f"bytes {ini}-{fim}/{tamanho}"})
            if r.status_code not in (200, 201, 206):
                raise TikTokError(f"envio do arquivo falhou ({r.status_code}): {r.text[:200]}")
    return publish_id


def status(token, publish_id):
    d = _json(requests.post(f"{API}/post/publish/status/fetch/", timeout=30,
                            headers={"Authorization": f"Bearer {token}",
                                     "Content-Type": "application/json; charset=UTF-8"},
                            json={"publish_id": publish_id}))
    return (d.get("data") or {}).get("status")
