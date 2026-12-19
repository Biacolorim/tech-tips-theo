"""Narração gratuita com vozes neurais da Microsoft (edge-tts)."""
import asyncio
import subprocess
from pathlib import Path

VOICES = ["pt-BR-FranciscaNeural", "pt-BR-ThalitaNeural"]


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(out.stdout.strip() or 0)


def _silence(path: Path, seconds: float):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=24000:cl=mono", "-t", f"{seconds:.2f}", "-q:a", "9", str(path)], check=True)


def speak(text: str, path: Path, voice=VOICES[0], rate="+8%") -> float:
    try:
        import edge_tts
        asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(path)))
        d = duration(path)
        if d > 0:
            return d
    except Exception as e:  # sem rede / falha temporária
        print(f"[tts] falhou ({e.__class__.__name__}); usando silêncio")
    secs = max(1.8, len(text.split()) / 2.6)
    _silence(path, secs)
    return secs
