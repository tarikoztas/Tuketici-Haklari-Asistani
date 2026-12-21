"""v2: rol + few-shot + yapılandırılmış çıktı, tek çağrı (RAG ve araç yok)."""
from __future__ import annotations

import datetime as dt

from pydantic import ValidationError

from app import prompts
from app.pipeline.ortak import Iz, bugun_coz, kullanici_blogu, uyari_ekle
from app.schemas import TekCagriCevabi

SURUM = "v2"
ACIKLAMA = "Rol + few-shot + JSON şeması; tek çağrı, maddeler modelin kendi bilgisinden."


def analiz_et(metin: str, bugun: dt.date | str | None = None) -> dict:
    bugun = bugun_coz(bugun)
    iz = Iz(SURUM)
    sistem = prompts.birlestir(SURUM, "system", "few_shot")
    with iz.adim("yapilandirilmis_cevap") as k:
        y = iz.c.uret(sistem, f"Bugün: {bugun.isoformat()}\n{kullanici_blogu(metin)}", sema=TekCagriCevabi, adim="v2")
        try:
            cevap = TekCagriCevabi.model_validate(y.json).model_dump()
            k["format_gecerli"] = True
        except ValidationError as e:
            k["format_gecerli"] = False
            k["hata"] = str(e)[:300]
            cevap = None
    if cevap is None:
        sonuc = {"tur": "hatali", "ham": y.metin, "format_gecerli": False, "uyarilar": uyari_ekle([])}
    else:
        cevap["uyarilar"] = uyari_ekle(cevap.get("uyarilar"))
        sonuc = {"tur": "cevap_paketi", **cevap, "format_gecerli": True}
    return {"sonuc": sonuc, "iz": iz.sozluk()}
