"""Publicação automática de Reels no Instagram (API oficial, login do Instagram).

Requisitos: conta profissional (Criador ou Empresa), um app na Meta for Developers
com o produto "Instagram" e um token de acesso de longa duração
(permissões instagram_business_basic e instagram_business_content_publish).
O vídeo precisa estar num endereço público (usamos o GitHub Pages do projeto).
"""
import os
import time

import requests

VER = os.environ.get("IG_API_VERSION", "v26.0")
HOSTS = ["https://graph.instagram.com", "https://graph.facebook.com"]  # login do Instagram / login unificado
API = f"{HOSTS[0]}/{VER}"


class InstagramError(RuntimeError):
    pass


def _check(r):
    try:
        data = r.json()
    except ValueError:
        r.raise_for_status()
        raise InstagramError(r.text[:300])
    if "error" in data:
        e = data["error"]
        raise InstagramError(f"{e.get('message')} (code {e.get('code')}, sub {e.get('error_subcode')})")
    return data


def publicar_story(user_id, token, video_url, espera_max=600):
    """Publica o mesmo vídeo como Story (Stories não têm legenda pela API)."""
    cont = _check(requests.post(f"{API}/{user_id}/media", timeout=60, data={
        "media_type": "STORIES", "video_url": video_url, "access_token": token}))
    cid = cont["id"]
    inicio = time.time()
    while True:
        st = _check(requests.get(f"{API}/{cid}", params={"fields": "status_code,status",
                                                          "access_token": token}, timeout=30))
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise InstagramError(f"story: processamento falhou: {st.get('status')}")
        if time.time() - inicio > espera_max:
            raise InstagramError("story: tempo esgotado")
        time.sleep(15)
    return _check(requests.post(f"{API}/{user_id}/media_publish", timeout=60,
                                data={"creation_id": cid, "access_token": token}))["id"]


def publicar_reel(user_id, token, video_url, legenda, ia=True, espera_max=600):
    """Cria o contêiner, espera o Instagram processar o vídeo e publica.
    Devolve o ID da mídia publicada."""
    params = {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": legenda[:2200],
        "share_to_feed": "true",
        "access_token": token,
    }
    if ia:
        params["is_ai_generated"] = "true"  # rótulo "Informações de IA" do Instagram
    try:
        cont = _check(requests.post(f"{API}/{user_id}/media", data=params, timeout=60))
    except InstagramError as e:
        if ia and "is_ai_generated" in str(e):
            params.pop("is_ai_generated")
            cont = _check(requests.post(f"{API}/{user_id}/media", data=params, timeout=60))
        else:
            raise
    cid = cont["id"]

    inicio = time.time()
    while True:
        st = _check(requests.get(f"{API}/{cid}", params={"fields": "status_code,status",
                                                          "access_token": token}, timeout=30))
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise InstagramError(f"processamento falhou: {st.get('status')}")
        if time.time() - inicio > espera_max:
            raise InstagramError("tempo esgotado esperando o Instagram processar o vídeo")
        time.sleep(15)

    pub = _check(requests.post(f"{API}/{user_id}/media_publish",
                               data={"creation_id": cid, "access_token": token}, timeout=60))
    return pub["id"]


def configurar(token, user_id=""):
    """Descobre qual servidor aceita o token (login do Instagram ou login unificado)
    e devolve o ID da conta do Instagram."""
    global API
    erros = []
    for host in HOSTS:
        base = f"{host}/{VER}"
        try:
            if user_id:
                d = _check(requests.get(f"{base}/{user_id}", params={"fields": "username",
                                        "access_token": token}, timeout=30))
                uid = user_id
            else:
                d = _check(requests.get(f"{base}/me", params={"fields": "user_id,username",
                                        "access_token": token}, timeout=30))
                uid = d.get("user_id")
                if not uid:
                    raise InstagramError("token não é de conta do Instagram; defina IG_USER_ID")
            API = base
            print(f"[instagram] conectado como @{d.get('username')} via {host}")
            return uid
        except (InstagramError, requests.RequestException) as e:
            erros.append(f"{host}: {e}")
    raise InstagramError("token não aceito. " + " | ".join(erros))


def limite_restante(user_id, token):
    try:
        d = _check(requests.get(f"{API}/{user_id}/content_publishing_limit",
                                params={"fields": "quota_usage,config", "access_token": token}, timeout=30))
        item = (d.get("data") or [{}])[0]
        total = (item.get("config") or {}).get("quota_total")
        usado = item.get("quota_usage")
        return (total - usado) if total is not None and usado is not None else None
    except Exception:
        return None


def renovar_token(token):
    """Renova o token de longa duração (válido por mais 60 dias).
    Só funciona com token com mais de 24 h. Devolve o novo token ou None."""
    try:
        d = _check(requests.get("https://graph.instagram.com/refresh_access_token",
                                params={"grant_type": "ig_refresh_token", "access_token": token},
                                timeout=30))
        return d.get("access_token")
    except Exception as e:
        print(f"[instagram] renovação do token não feita: {e}")
        return None
