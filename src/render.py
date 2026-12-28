"""Montagem do vídeo vertical 1080x1920 (TikTok / Reels / Shorts) com Pillow + FFmpeg."""
import os
import subprocess
import textwrap
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from . import tts
from .script import texto_escrito as legenda

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).resolve().parent.parent
FONT_CANDIDATES = [
    ROOT / "assets" / "font.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
]
ACCENT = (0, 110, 255)  # azul Tech Tips


def font(size):
    for p in FONT_CANDIDATES:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size)


def load_image(src) -> Image.Image:
    if isinstance(src, Path) or not str(src).startswith("http"):
        return Image.open(src).convert("RGB")
    r = requests.get(src, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return Image.open(BytesIO(r.content)).convert("RGB")


# ---------- camadas ----------
def background_cover(img):
    return ImageOps.fit(img, (W, H), Image.LANCZOS)


def background_product(img):
    """Produto inteiro centralizado sobre um fundo desfocado dele mesmo."""
    bg = ImageOps.fit(img, (W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (20, 20, 20)), 0.35)
    fg = ImageOps.contain(img, (W - 140, int(H * 0.40)), Image.LANCZOS)
    card = Image.new("RGB", (fg.width + 24, fg.height + 24), "white")
    card.paste(fg, (12, 12))
    bg.paste(card, ((W - card.width) // 2, int(H * 0.245)))
    return bg


def _box_text(d, xy, text, f, fill="white", bg=(0, 0, 0, 170), pad=22, anchor="mm", radius=26):
    l, t, r, b = d.textbbox(xy, text, font=f, anchor=anchor)
    d.rounded_rectangle((l - pad, t - pad, r + pad, b + pad), radius=radius, fill=bg)
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def overlay(subtitle, headline=None, price=None, orig=None, disc=None, badges=None, ai_tag=True, nome=None, num=None):
    nome = nome or "Theo"
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # gradiente inferior para leitura
    grad = Image.linear_gradient("L").resize((W, 700))
    ov.paste(Image.new("RGBA", (W, 700), (0, 0, 0, 200)), (0, H - 700), grad)

    if ai_tag:
        _box_text(d, (W - 40, 70), f"{nome} · personagem criado por IA", font(30), anchor="rm",
                  bg=(0, 0, 0, 140), pad=14, radius=16)
    _box_text(d, (40, 70), "#publi", font(30), anchor="lm", bg=(0, 0, 0, 140), pad=14, radius=16)

    if num:  # o número da vitrine fica visível o vídeo todo
        _box_text(d, (W // 2, 137), f"PRODUTO Nº {num} · LINK NO PERFIL", font(34), anchor="mm",
                  bg=ACCENT + (235,), pad=12, radius=14)

    if headline:
        y = 230
        for ln in [w for parte in headline.split("\n") for w in textwrap.wrap(parte, 20)][:3 if headline.count("\n") > 1 else 2]:
            _box_text(d, (W // 2, y), ln, font(70), bg=ACCENT + (235,))
            y += 115
    if price:
        y = int(H * 0.755)
        if orig and disc and disc != "0":
            f = font(52)
            _box_text(d, (W // 2, y - 115), orig, f, fill=(235, 235, 235), bg=(0, 0, 0, 190), pad=12, radius=14)
            l, t, r, b = d.textbbox((W // 2, y - 115), orig, font=f, anchor="mm")
            d.line((l, (t + b) // 2, r, (t + b) // 2), fill=(255, 90, 90), width=6)
            _box_text(d, (W // 2 + (r - l) // 2 + 110, y - 115), f"-{disc}%", font(46),
                      bg=(30, 170, 80, 240), pad=12, radius=14)
        _box_text(d, (W // 2, y), price, font(110), bg=ACCENT + (240,), pad=26)
    if badges:
        y = int(H * 0.72)
        for bdg in badges:
            _box_text(d, (W // 2, y), bdg, font(60), bg=(255, 255, 255, 235), fill=(20, 20, 20))
            y += 120

    if subtitle:
        lines = textwrap.wrap(subtitle, 28)[:5]
        y = H - 130 - (len(lines) - 1) * 70
        for ln in lines:
            f = font(58)
            d.text((W // 2, y), ln, font=f, fill="white", anchor="mm", stroke_width=6, stroke_fill="black")
            y += 70
    return ov


# ---------- cenas ----------
def render_scene(bg: Image.Image, ov: Image.Image, audio: Path, dur: float, out: Path, zoom_in=True):
    work = out.parent
    bg_p, ov_p = work / (out.stem + "_bg.jpg"), work / (out.stem + "_ov.png")
    bg.resize((W * 2, H * 2), Image.LANCZOS).save(bg_p, quality=92)
    ov.save(ov_p)
    frames = int((dur + 0.35) * FPS)
    z = "min(zoom+0.0009,1.12)" if zoom_in else "if(eq(on,0),1.12,max(zoom-0.0009,1.0))"
    vf = (f"[0:v]zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:"
          f"s={W}x{H}:fps={FPS}[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(bg_p), "-loop", "1", "-i", str(ov_p),
        "-i", str(audio), "-filter_complex", vf, "-map", "[v]", "-map", "2:a",
        "-af", "apad", "-t", f"{frames / FPS:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", str(out)], check=True)
    bg_p.unlink(missing_ok=True)
    ov_p.unlink(missing_ok=True)


def baixar_video(url, destino: Path) -> Path | None:
    """Baixa o vídeo oficial do anúncio (se houver). Devolve None se falhar."""
    if not url:
        return None
    try:
        if not str(url).startswith("http"):
            return Path(url) if Path(url).exists() else None
        with requests.get(url, stream=True, timeout=60, headers={"User-Agent": "Mozilla/5.0"}) as r:
            r.raise_for_status()
            total = 0
            with open(destino, "wb") as f:
                for parte in r.iter_content(1 << 20):
                    total += len(parte)
                    if total > 80 * (1 << 20):
                        raise RuntimeError("vídeo grande demais")
                    f.write(parte)
        return destino if tts.duration(destino) > 2 else None
    except Exception as e:
        print(f"[render] vídeo do produto ignorado: {e}")
        return None


def render_scene_video(video: Path, inicio: float, ov: Image.Image, audio: Path, dur: float, out: Path):
    """Cena com o vídeo do produto: fundo desfocado + vídeo centralizado + textos por cima."""
    ov_p = out.parent / (out.stem + "_ov.png")
    ov.save(ov_p)
    t = dur + 0.35
    vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=20:4,"
          f"eq=brightness=-0.12[bg];"
          f"[0:v]scale={W - 60}:{int(H * 0.62)}:force_original_aspect_ratio=decrease:force_divisible_by=2[fg];"
          f"[bg][fg]overlay=(W-w)/2:(H-h)/2-90[v0];[v0][1:v]overlay=0:0,fps={FPS},format=yuv420p[v]")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-ss", f"{inicio:.2f}", "-i", str(video),
        "-loop", "1", "-i", str(ov_p), "-i", str(audio), "-filter_complex", vf,
        "-map", "[v]", "-map", "2:a", "-af", "apad", "-t", f"{t:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", str(out)], check=True)
    ov_p.unlink(missing_ok=True)


def make_video(product: dict, script: dict, persona_imgs: list, out_mp4: Path, voice=tts.VOICES[0]):
    work = out_mp4.parent / f"_work_{product['id']}"
    work.mkdir(parents=True, exist_ok=True)

    prod_imgs = []
    for src in product["images"]:
        try:
            prod_imgs.append(load_image(src))
        except Exception as e:
            print(f"[render] imagem ignorada: {e}")
    if not prod_imgs:
        raise RuntimeError("produto sem imagens")
    pimg = [load_image(p) for p in persona_imgs] if persona_imgs else []

    def P(i):
        return prod_imgs[i % len(prod_imgs)]

    lines = script["lines"]
    video = baixar_video(product.get("video"), work / "produto.mp4")
    vdur = tts.duration(video) if video else 0
    trechos = [min(1.0, vdur * 0.1), vdur * 0.45, vdur * 0.7]  # pontos diferentes do vídeo

    # cada cena: (fundo ou ("video", início), textos, fala)
    scenes = []
    # 1. GANCHO: o produto aparece logo de cara (vídeo em uso, se houver) + frase forte
    scenes.append((("video", trechos[0]) if video else background_product(P(0)),
                   dict(headline=script.get("hook_screen", "ACHADINHO DO DIA")), lines[0]))
    # 2. o Theo se apresenta e diz o nome do produto
    scenes.append((background_cover(pimg[0]) if pimg else background_product(P(0)),
                   dict(headline=script["name"]), lines[1]))
    # 3+. preço e prova social
    for ln in lines[2:-1]:
        if ln == script.get("dica"):
            foto = pimg[1] if len(pimg) >= 3 else None
            scenes.append((background_cover(foto) if foto else background_product(P(2)),
                           dict(headline="DICA DO THEO"), ln))
        elif "R$" in ln:
            scenes.append((background_product(P(1)), dict(price=script["price"], orig=script["orig"],
                                                         disc=script["disc"]), ln))
        else:
            badges = []
            if script["sold"]:
                badges.append(f"{int(script['sold']):,} vendidos".replace(",", "."))
            if script["rating"]:
                badges.append(f"{script['rating']}% aprovação")
            scenes.append((("video", trechos[1]) if video else background_product(P(2)), dict(badges=badges), ln))
    # último: CTA com a apresentadora
    scenes.append((background_cover(pimg[-1]) if pimg else background_product(P(3)),
                   dict(headline=script.get("cta_screen", "LINK NA BIO")), lines[-1]))

    parts = []
    for i, (bg, kw, text) in enumerate(scenes):
        if i < len(scenes) - 1:  # na última cena o número já está no título grande
            kw["num"] = script.get("num")
        audio = work / f"a{i}.mp3"
        dur = tts.speak(text, audio, voice=voice)
        part = work / f"s{i}.mp4"
        if isinstance(bg, tuple):
            render_scene_video(video, bg[1], overlay(legenda(text), nome=script.get('persona_nome'), **kw), audio, dur, part)
        else:
            render_scene(bg, overlay(legenda(text), nome=script.get('persona_nome'), **kw), audio, dur, part, zoom_in=(i % 2 == 0))
        parts.append(part)

    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    concat = work / "concat.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(concat)], check=True)

    music = ROOT / "assets" / "music.mp3"
    if music.exists():
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(concat), "-stream_loop", "-1", "-i", str(music),
            "-filter_complex", "[1:a]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out_mp4)],
            check=True)
    else:
        concat.replace(out_mp4)
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    return out_mp4
