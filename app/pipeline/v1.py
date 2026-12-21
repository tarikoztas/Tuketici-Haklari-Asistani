"""v1: zero-shot, tek çağrı, serbest metin (temel çizgi)."""
from __future__ import annotations

import datetime as dt

from app import prompts
from app.pipeline.ortak import Iz, bugun_coz, uyari_ekle

SURUM = "v1"
ACIKLAMA = "Zero-shot: tek cümlelik sistem promptu, serbest metin cevap (temel çizgi)."


def analiz_et(metin: str, bugun: dt.date | str | None = None) -> dict:
    bugun = bugun_coz(bugun)
    iz = Iz(SURUM)
    with iz.adim("serbest_cevap") as k:
        y = iz.c.uret(prompts.yukle(SURUM, "system"), f"Bugün: {bugun.isoformat()}\n\n{metin.strip()}", adim="v1")
        k["cikti_karakter"] = len(y.metin)
    sonuc = {
        "tur": "serbest_metin",
        "metin": y.metin,
        "uyarilar": uyari_ekle([]),
        "format_gecerli": None,
    }
    return {"sonuc": sonuc, "iz": iz.sozluk()}
