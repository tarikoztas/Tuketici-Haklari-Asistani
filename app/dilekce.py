"""Tüketici hakem heyeti başvuru dilekçesi taslağı.

Gizlilik: kullanıcının kişisel bilgileri (ad, adres, T.C. kimlik no, telefon, sipariş no…) LLM'e
gönderilmez. Model yalnızca yer tutuculu bir taslak üretir; taslak kodla denetlenir
(uydurma numara/tarih/isim/adres yok) ve kişisel bilgiler en son kodla yerleştirilir.
"""
from __future__ import annotations

import json
import re

from pydantic import ValidationError

from app import prompts, validators
from app.llm import istemci
from app.pipeline.ortak import json_metin, kullanici_blogu
from app.schemas import DilekceTaslagi

# form alanı → dilekçedeki yer tutucu
ALANLAR = {
    "ad_soyad": "[Ad Soyad]",
    "tc_kimlik_no": "[T.C. Kimlik No]",
    "adres": "[Adres]",
    "telefon": "[Telefon]",
    "satici_adi": "[Satıcı Unvanı]",
    "satici_adresi": "[Satıcı Adresi]",
    "siparis_no": "[Sipariş No]",
    "il_ilce": "[İl/İlçe]",
    "tarih": "[Tarih]",
}


class DilekceHatasi(ValueError):
    """Analiz dilekçeye uygun değil (kapsam dışı, reddedilmiş istek…)."""


def _analiz_ozeti(analiz: dict) -> dict:
    """LLM'e gidecek, kişisel bilgi içermeyen analiz özeti."""
    olay = dict(analiz.get("olay") or {})
    tutar = olay.get("tutar_tl")
    if isinstance(tutar, float) and tutar.is_integer():
        olay["tutar_tl"] = int(tutar)
    return {
        "konu": analiz.get("konu"),
        "ozet": analiz.get("ozet"),
        "olay": {k: olay.get(k) for k in ("urun_veya_hizmet", "satin_alma_kanali", "teslim_tarihi",
                                          "tutar_tl", "sorun_ozeti", "kullanici_talebi") if olay.get(k) is not None},
        "haklar": [{"hak": h.get("hak"), "dayanak_madde_idleri": h.get("dayanak_madde_idleri")}
                   for h in analiz.get("haklar") or []],
        "sure_degerlendirmesi": [s.get("sonuc_metni") for s in analiz.get("sure_degerlendirmesi") or []],
        "basvuru_yolu": (analiz.get("basvuru_yolu") or {}).get("merci"),
        "gerekli_belgeler": analiz.get("gerekli_belgeler") or [],
    }


def yer_tutuculari_doldur(metin: str, bilgiler: dict | None) -> str:
    for alan, tutucu in ALANLAR.items():
        deger = (bilgiler or {}).get(alan)
        if isinstance(deger, str) and deger.strip():
            metin = metin.replace(tutucu, deger.strip())
    return metin


def dilekce_uret(analiz: dict, kullanici_bilgileri: dict | None = None, metin: str = "") -> dict:
    """Analiz sonucundan dilekçe taslağı üretir. Dönüş: {taslak, hatalar, istek_sayisi}."""
    if analiz.get("reddedildi"):
        raise DilekceHatasi("Bu istek uygunsuz bulunduğu için dilekçe hazırlanamaz.")
    if analiz.get("kapsam_ici") is False:
        raise DilekceHatasi("Durum tüketici hakem heyetinin kapsamında görünmediği için dilekçe hazırlanamaz.")
    if (analiz.get("basvuru_yolu") or {}).get("merci") == "tuketici_mahkemesi":
        raise DilekceHatasi("Uyuşmazlık değeri hakem heyeti sınırının üstünde; tüketici mahkemesi ve "
                            "arabuluculuk için bir avukata danışmanız önerilir.")
    c = istemci()
    bas = c.sayac.istek
    ozet = _analiz_ozeti(analiz)
    icerik = f"<analiz>{json_metin(ozet)}</analiz>\n{kullanici_blogu(metin or '')}"
    sistem = prompts.yukle("dilekce", "system")
    kaynak = json.dumps(ozet, ensure_ascii=False) + "\n" + (metin or "")

    taslak, hatalar = None, []
    for deneme in range(2):
        y = c.uret(sistem, icerik, sema=DilekceTaslagi, adim="dilekce")
        try:
            taslak = DilekceTaslagi.model_validate(y.json).model_dump()
        except ValidationError:
            taslak, hatalar = None, [validators.DogrulamaHatasi("format", "Taslak şemaya uymadı.")]
            continue
        hatalar = validators.dilekce_dogrula(taslak["metin"], kaynak)
        if not hatalar:
            break
        icerik += ("\n<hatalar>" + json_metin([h.sozluk() for h in hatalar]) +
                   "</hatalar>\nBu hataları düzelt: uydurma bilgileri kaldırıp yer tutucu kullan.")
    if taslak is None:
        raise DilekceHatasi("Dilekçe taslağı oluşturulamadı, lütfen tekrar deneyin.")
    if hatalar:  # ikinci denemede de uydurma kaldıysa ilgili değerler yer tutucuyla değiştirilir
        for h in hatalar:
            if h.tur in ("uydurma_numara", "uydurma_kimlik_no", "uydurma_tarih") and h.alan:
                taslak["metin"] = taslak["metin"].replace(h.alan, "[Kontrol Edilecek Bilgi]")
            elif h.tur == "uydurma_kisisel_bilgi":
                taslak["metin"] = re.sub(rf"^(\s*{re.escape(h.alan)}\s*:).*$", rf"\1 [{h.alan}]",
                                         taslak["metin"], flags=re.M)
    taslak["metin"] = yer_tutuculari_doldur(taslak["metin"], kullanici_bilgileri)
    taslak["baslik"] = yer_tutuculari_doldur(taslak["baslik"], kullanici_bilgileri)
    taslak["eksik_alanlar"] = validators.yer_tutucular(taslak["metin"])
    return {"taslak": taslak, "hatalar": [h.sozluk() for h in hatalar], "istek_sayisi": c.sayac.istek - bas}
