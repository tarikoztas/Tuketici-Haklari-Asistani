"""v3: prompt zinciri (olay çıkarımı → kapsam kapısı → RAG → araçla hesaplama → cevap → doğrulama)."""
from __future__ import annotations

import datetime as dt

from app.pipeline.zincir import Zincir, ZincirAyarlari

SURUM = "v3"
ACIKLAMA = "Zincir + RAG + tool calling: maddeler bilgi tabanından, süreler araçlardan; kodla doğrulama."

_ZINCIR = Zincir(ZincirAyarlari(surum=SURUM))


def analiz_et(metin: str, bugun: dt.date | str | None = None) -> dict:
    return _ZINCIR.analiz_et(metin, bugun)
