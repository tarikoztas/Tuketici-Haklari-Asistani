"""Uygulama yapılandırması.

Model adları, kota ayarları ve yıla göre değişen / kanuni sabitler yalnızca burada
tanımlanır (CLAUDE.md kural 2). Model ve kota ayarları .env ile ezilebilir.
Kanuni sabitlerin her biri bilgi tabanındaki bir kaynak madde kimliğine bağlıdır;
bu bağ `tests/test_bilgi_tabani.py` ile denetlenir.
"""
from __future__ import annotations

import os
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
# Model ayarları (seçim gerekçesi: docs/MODEL_SECIMI.md)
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
# Dosya yolları
# --------------------------------------------------------------------------- #
PROMPT_KLASORU = KOK / "prompts"
BILGI_TABANI = KOK / "data" / "bilgi_tabani" / "maddeler.json"
EMBEDDING_ONBELLEK = KOK / "data" / "bilgi_tabani" / "embeddings.npz"
SENARYOLAR = KOK / "eval" / "test_senaryolari.json"
SONUC_KLASORU = KOK / "eval" / "results"

UYARI_METNI = "Bu uygulama hukuki danışmanlık değildir."
