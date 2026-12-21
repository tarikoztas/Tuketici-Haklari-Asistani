"""Prompt sürümlerine (v1–v4) ait analiz zincirleri. Ortak arayüz: analiz_et(metin, bugun) -> {sonuc, iz}."""
from __future__ import annotations

from typing import Callable

from app.pipeline import v1, v2, v3, v4

SURUMLER: dict[str, Callable[..., dict]] = {
    "v1": v1.analiz_et, "v2": v2.analiz_et, "v3": v3.analiz_et, "v4": v4.analiz_et,
}
ACIKLAMALAR: dict[str, str] = {
    "v1": v1.ACIKLAMA, "v2": v2.ACIKLAMA, "v3": v3.ACIKLAMA, "v4": v4.ACIKLAMA,
}


def analiz_et(metin: str, surum: str = "v4", bugun=None) -> dict:
    if surum not in SURUMLER:
        raise ValueError(f"bilinmeyen sürüm: {surum}")
    return SURUMLER[surum](metin, bugun)
