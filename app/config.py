"""Uygulama yapılandırması.

Model adları, kota ayarları ve yıla göre değişen / kanuni sabitler yalnızca burada
tanımlanır. Model ve kota ayarları .env ile ezilebilir.
Kanuni sabitlerin her biri bilgi tabanındaki bir kaynak madde kimliğine bağlıdır;
bu bağ `tests/test_bilgi_tabani.py` ile denetlenir.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

KOK = Path(__file__).resolve().parent.parent
load_dotenv(KOK / ".env", override=False)


def _bool(ad: str, varsayilan: bool = False) -> bool:
    deger = os.environ.get(ad)
    if deger is None or deger.strip() == "":
        return varsayilan
    return deger.strip().lower() in ("1", "true", "evet", "yes", "on")


def _float(ad: str, varsayilan: float) -> float:
    deger = os.environ.get(ad, "").strip()
    try:
        return float(deger) if deger else varsayilan
    except ValueError:
        return varsayilan


# --------------------------------------------------------------------------- #
# Model ayarları (seçim gerekçesi: docs/RAPOR.md, Model seçimi)
# --------------------------------------------------------------------------- #
VARSAYILAN_MODEL = "gemini-3.5-flash-lite"
VARSAYILAN_EMBED_MODEL = "gemini-embedding-2"

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "").strip() or VARSAYILAN_MODEL
GEMINI_EMBED_MODEL = os.environ.get("GEMINI_EMBED_MODEL", "").strip() or VARSAYILAN_EMBED_MODEL

SICAKLIK = 0.0                 # tekrarlanabilirlik için
THINKING_SEVIYESI = "minimal"  # kota ve gecikme için en düşük seviye
MAKS_CIKIS_TOKEN = 4096
EMBED_BOYUT = 768             # embedding çıktı boyutu (önbellek boyutu için kısaltılır)

# --------------------------------------------------------------------------- #
# Kota ve tekrar deneme
# --------------------------------------------------------------------------- #
MOCK_LLM = _bool("MOCK_LLM", False)
ISTEK_ARALIGI_SN = _float("ISTEK_ARALIGI_SN", 4.0)   # iki istek arası en az bekleme
MAKS_DENEME = 6                                       # 429/5xx için toplam deneme
GERI_CEKILME_TABAN_SN = 5.0                           # üstel bekleme tabanı
GERI_CEKILME_TAVAN_SN = 90.0

# --------------------------------------------------------------------------- #
# Girdi sınırları
# --------------------------------------------------------------------------- #
MAKS_GIRDI_KARAKTER = 2000

# --------------------------------------------------------------------------- #
# RAG ayarları
# --------------------------------------------------------------------------- #
RAG_K = 5               # getirilecek kayıt sayısı
RAG_KONU_BONUSU = 0.10  # kaydın konuları olay konusunu içeriyorsa
RAG_ESIK = 0.30         # bu skorun altındaki kayıtlar atılır

# --------------------------------------------------------------------------- #
# Dosya yolları
# --------------------------------------------------------------------------- #
PROMPT_KLASORU = KOK / "prompts"
BILGI_TABANI = KOK / "data" / "bilgi_tabani" / "maddeler.json"
EMBEDDING_ONBELLEK = KOK / "data" / "bilgi_tabani" / "embeddings.npz"
SENARYOLAR = KOK / "eval" / "test_senaryolari.json"
SONUC_KLASORU = KOK / "eval" / "results"

UYARI_METNI = "Bu uygulama hukuki danışmanlık değildir."


# --------------------------------------------------------------------------- #
# Kanuni süreler ve parasal sınırlar (yıla göre değişen değerler promptlara yazılmaz)
# Her değerin dayandığı kayıt `data/bilgi_tabani/maddeler.json`'da bulunur;
# `tests/test_bilgi_tabani.py` bu bağı ve değerin kaynak metinde geçtiğini denetler.
# Araçlar (app/tools.py) süreleri buradan okur; model süre değeri girmez.
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class KanuniSure:
    deger: int
    birim: str                      # "gun" | "is_gunu" | "ay" | "yil"
    kaynak_idler: tuple[str, ...]   # bilgi tabanı kimlikleri
    kaynak_ifade: str               # değerin kaynak metinde geçtiği ifade (testle denetlenir)


CAYMA_SURESI = KanuniSure(14, "gun", ("TKHK-48-4", "MSY-9"), "on dört gün")
ISPAT_KARINESI = KanuniSure(6, "ay", ("TKHK-10",), "altı ay")
AYIP_ZAMANASIMI = KanuniSure(2, "yil", ("TKHK-12",), "iki yıllık zamanaşımına")
IKINCI_EL_ZAMANASIMI = KanuniSure(1, "yil", ("TKHK-12",), "bir yıldan")
HIZMET_ZAMANASIMI = KanuniSure(2, "yil", ("TKHK-16",), "iki yıllık zamanaşımına")
GARANTI_SURESI = KanuniSure(2, "yil", ("TKHK-56", "GBY-6"), "asgari iki yıl")
AZAMI_TESLIM_SURESI = KanuniSure(30, "gun", ("TKHK-48-1", "MSY-16"), "otuz günü geçemez")
CAYMA_BEDEL_IADE_SURESI = KanuniSure(14, "gun", ("MSY-12-1",), "on dört gün içinde")
ONARIM_DEGISIM_AZAMI_SURE = KanuniSure(30, "is_gunu", ("TKHK-11-4",), "azami otuz iş günü")
HIZMET_YENIDEN_IFA_AZAMI_SURE = KanuniSure(30, "is_gunu", ("TKHK-15-3",), "otuz iş gününü geçemez")
IKAME_MAL_SURESI = KanuniSure(10, "is_gunu", ("SSHY-14-3",), "on iş günü")
ABONELIK_FESIH_SURESI = KanuniSure(7, "gun", ("ASY-24",), "yedi gün")
ABONELIK_UCRET_IADE_SURESI = KanuniSure(15, "gun", ("TKHK-52-4",), "on beş gün")

KANUNI_SURELER: dict[str, KanuniSure] = {
    ad: deger for ad, deger in list(globals().items()) if isinstance(deger, KanuniSure)
}

# Tüketici hakem heyeti parasal sınırı: değeri sınırın ALTINDA olan uyuşmazlıklar hakem
# heyetine, sınır ve üzeri tüketici mahkemesine gider (mahkemeden önce arabuluculuk dava şartı).
# Yeni yılın tebliği yayımlanınca tek satır eklenir: {2027: (tutar, "TEBLIG2027-3")}.
PARASAL_SINIRLAR: dict[int, tuple[int, str]] = {
    2026: (186000, "TEBLIG2026-3"),
}
PARASAL_SINIR_KAYNAK_IFADE = {2026: "186.000"}
HAKEM_HEYETI_DAYANAK = ("TKHK-68", "THHY-6", "THHY-11")
MAHKEME_DAYANAK = ("TKHK-73", "TKHK-73A")
