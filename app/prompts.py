"""Prompt dosyalarını okur (CLAUDE.md kural 3: promptlar kodda değil `prompts/<sürüm>/` altında).

Her dosyanın başındaki `<!-- ... -->` yorum bloğu (amaç, teknikler, sürüm notu) insanlar içindir;
modele gönderilmeden önce çıkarılır.
"""
from __future__ import annotations

import hashlib
import re
from functools import lru_cache
from pathlib import Path

from app import config

_YORUM = re.compile(r"\A\s*<!--.*?-->\s*", re.DOTALL)


@lru_cache(maxsize=64)
def _oku(yol: str, degisim: float) -> str:
    metin = Path(yol).read_text(encoding="utf-8")
    return _YORUM.sub("", metin, count=1).strip()


def yukle(surum: str, ad: str) -> str:
    """`prompts/<surum>/<ad>.md` dosyasını yorum bloğu çıkarılmış olarak döndürür."""
    yol = config.PROMPT_KLASORU / surum / f"{ad}.md"
    if not yol.is_file():
        raise FileNotFoundError(f"prompt bulunamadı: {yol.relative_to(config.KOK)}")
    return _oku(str(yol), yol.stat().st_mtime)


def birlestir(surum: str, *adlar: str) -> str:
    return "\n\n".join(yukle(surum, a) for a in adlar)


def surum_hash(surum: str) -> str:
    """Bir sürümün tüm prompt dosyalarının içerik hash'i (değerlendirme kayıtları için)."""
    h = hashlib.sha256()
    for yol in sorted((config.PROMPT_KLASORU / surum).glob("*.md")):
        h.update(yol.name.encode())
        h.update(yol.read_bytes())
    return h.hexdigest()[:12]
