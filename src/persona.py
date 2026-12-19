"""Fotos do apresentador virtual Theo (personagem criado por IA).

As fotos ficam na pasta persona/. Fotos com "gancho" no nome abrem o vídeo
e fotos com "cta" no nome fecham (chamada para seguir / link na bio).
Para trocar ou acrescentar fotos, basta subir novas imagens nessa pasta.
"""
import random
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

# Só um apresentador neste projeto. Voz masculina neural gratuita (edge-tts).
PERSONAS = {
    "theo": dict(nome="Theo", pasta="persona", voz="pt-BR-AntonioNeural", artigo="o"),
}
PADRAO = "theo"


def de_produto(titulo: str) -> str:
    return PADRAO


def get_images(n: int, seed: int = 0, cache_dir: Path | None = None, api_key: str = "",
               persona: str = PADRAO) -> list[Path]:
    cfg = PERSONAS.get(persona, PERSONAS[PADRAO])
    pasta = ROOT_DIR / cfg["pasta"]
    local = sorted(p for p in pasta.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    if not local:
        print("[persona] pasta persona/ vazia: vídeo sairá sem o Theo")
        return []
    rnd = random.Random()
    hook = [p for p in local if "gancho" in p.stem.lower()] or local
    cta = [p for p in local if "cta" in p.stem.lower()] or local
    first = rnd.choice(hook)
    last = rnd.choice([p for p in cta if p != first] or cta)
    neutras = [p for p in local if "gancho" not in p.stem.lower() and "cta" not in p.stem.lower()]
    middle = [rnd.choice(neutras or [p for p in local if p not in (first, last)] or local)
              for _ in range(max(0, n - 2))]
    return ([first] + middle + [last])[:n] if n > 1 else [first]
