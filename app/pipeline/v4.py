"""v4: optimizasyon sürümü. Başlangıçta v3 ile aynıdır; iterasyonlar dev hatalarına göre yapılır.

Optimizasyon iterasyonları ve ölçümleri: prompts/CHANGELOG.md.
"""
from __future__ import annotations

import datetime as dt

from app.pipeline.zincir import Zincir, ZincirAyarlari

SURUM = "v4"
ACIKLAMA = "v3 + dev hata analizine dayalı, ölçülerek yapılan iyileştirmeler."

AYARLAR = ZincirAyarlari(surum=SURUM, arac_dayanaklari=True,  # iter 1
                         oz_duzeltme=True)       # iter 2
_ZINCIR = Zincir(AYARLAR)


def analiz_et(metin: str, bugun: dt.date | str | None = None) -> dict:
    return _ZINCIR.analiz_et(metin, bugun)
