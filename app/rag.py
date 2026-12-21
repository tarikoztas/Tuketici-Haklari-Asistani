"""Bilgi tabanı üzerinde embedding tabanlı arama (RAG).

- Kayıt birimi: `data/bilgi_tabani/maddeler.json`'daki bir madde ya da fıkra grubu.
- Embedding metni: başlık + özet + metin.
- Önbellek: `data/bilgi_tabani/embeddings.npz`. Bilgi tabanının hash'i, model adı ya da
  vektör boyutu değişirse embedding'ler yeniden üretilir.
- Skor: kosinüs benzerliği + kaydın konuları arasında olay konusu varsa `RAG_KONU_BONUSU`.
  İlk `RAG_K` kayıt alınır, `RAG_ESIK` altındakiler atılır.

Komut satırı:
    python -m app.rag --indeksle
    python -m app.rag --ara "kargo hasarlı geldi" [--konu internet_alisverisi]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from app import config
from app.llm import istemci


@dataclass
class Sonuc:
    id: str
    skor: float
    benzerlik: float
    bonus: float
    kayit: dict

    def ozet(self) -> dict:
        return {
            "id": self.id,
            "skor": round(self.skor, 4),
            "benzerlik": round(self.benzerlik, 4),
            "bonus": round(self.bonus, 2),
            "baslik": self.kayit.get("baslik", ""),
        }


@lru_cache(maxsize=4)
def _kayitlari_oku(yol: str, degisim: float) -> tuple[list[dict], str]:
    ham = Path(yol).read_bytes()
    return json.loads(ham.decode("utf-8")), hashlib.sha256(ham).hexdigest()


def bilgi_tabani(yol: Path | None = None) -> list[dict]:
    """Bilgi tabanı kayıtlarını döndürür (dosya değişirse yeniden okunur)."""
    yol = Path(yol or config.BILGI_TABANI)
    return _kayitlari_oku(str(yol), yol.stat().st_mtime)[0]


def kayit_sozlugu() -> dict[str, dict]:
    return {k["id"]: k for k in bilgi_tabani()}


def embedding_metni(kayit: dict) -> str:
    return f"{kayit['baslik']}\n{kayit['ozet']}\n{kayit['metin']}"


def _normalize(matris: np.ndarray) -> np.ndarray:
    normlar = np.linalg.norm(matris, axis=-1, keepdims=True)
    normlar[normlar == 0] = 1.0
    return matris / normlar


class Indeks:
    """Bellekteki vektör indeksi (vektör veritabanı yok, numpy yeterli)."""

    def __init__(self, kayitlar: list[dict], vektorler: np.ndarray) -> None:
        self.kayitlar = kayitlar
        self.vektorler = _normalize(np.asarray(vektorler, dtype=np.float32))

    def ara(self, sorgu: str, konu: str | None = None, k: int | None = None,
            esik: float | None = None) -> list[Sonuc]:
        return self.sirala(self.sorgu_vektoru(sorgu), konu=konu, k=k, esik=esik)

    @staticmethod
    def sorgu_vektoru(sorgu: str) -> np.ndarray:
        return _normalize(np.asarray(istemci().embed([sorgu], gorev="RETRIEVAL_QUERY")[0], dtype=np.float32))

    def sirala(self, sorgu_v: np.ndarray, konu: str | None = None, k: int | None = None,
               esik: float | None = None) -> list[Sonuc]:
        """Önceden hesaplanmış sorgu vektörüyle sıralama (değerlendirmede aynı sorgu tekrar embed edilmez)."""
        k = config.RAG_K if k is None else k
        esik = config.RAG_ESIK if esik is None else esik
        benzerlikler = self.vektorler @ sorgu_v
        sonuclar = []
        for kayit, b in zip(self.kayitlar, benzerlikler):
            bonus = config.RAG_KONU_BONUSU if konu and konu in kayit.get("konular", []) else 0.0
            sonuclar.append(Sonuc(kayit["id"], float(b) + bonus, float(b), bonus, kayit))
        sonuclar.sort(key=lambda s: s.skor, reverse=True)
        return [s for s in sonuclar[:k] if s.skor >= esik]


def _onbellek_anahtari(kb_hash: str, mock: bool) -> dict:
    return {
        "kb_hash": kb_hash,
        "model": "mock" if mock else config.GEMINI_EMBED_MODEL,
        "boyut": config.EMBED_BOYUT,
    }


def indeksle(zorla: bool = False, yol: Path | None = None) -> Indeks:
    """Embedding'leri önbellekten yükler ya da üretip kaydeder."""
    yol = Path(yol or config.BILGI_TABANI)
    kayitlar, kb_hash = _kayitlari_oku(str(yol), yol.stat().st_mtime)
    c = istemci()
    anahtar = _onbellek_anahtari(kb_hash, c.mock)
    onbellek = config.EMBEDDING_ONBELLEK
    if not c.mock and not zorla and onbellek.is_file():
        with np.load(onbellek, allow_pickle=False) as veri:
            meta = json.loads(str(veri["meta"]))
            if meta == anahtar and list(veri["idler"]) == [k["id"] for k in kayitlar]:
                return Indeks(kayitlar, veri["vektorler"])
    vektorler = np.asarray(c.embed([embedding_metni(k) for k in kayitlar], gorev="RETRIEVAL_DOCUMENT"),
                           dtype=np.float32)
    if not c.mock:  # sahte vektörler gerçek önbelleğin üzerine yazılmaz
        np.savez_compressed(onbellek, vektorler=vektorler,
                            idler=np.array([k["id"] for k in kayitlar]),
                            meta=np.array(json.dumps(anahtar)))
    return Indeks(kayitlar, vektorler)


_INDEKS: Indeks | None = None
_INDEKS_KILIDI = threading.Lock()


def indeks() -> Indeks:
    """Süreç genelindeki indeks (ilk çağrıda yüklenir)."""
    global _INDEKS
    with _INDEKS_KILIDI:
        if _INDEKS is None:
            _INDEKS = indeksle()
        return _INDEKS


def indeksi_sifirla() -> None:
    global _INDEKS
    with _INDEKS_KILIDI:
        _INDEKS = None


def ara(sorgu: str, konu: str | None = None, k: int | None = None, esik: float | None = None) -> list[Sonuc]:
    return indeks().ara(sorgu, konu=konu, k=k, esik=esik)


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Bilgi tabanı indeksleme ve arama")
    ap.add_argument("--indeksle", action="store_true", help="embedding önbelleğini (yeniden) üret")
    ap.add_argument("--ara", metavar="SORGU", help="sorguya en yakın kayıtları listele")
    ap.add_argument("--konu", help="olay konusu (eşleşen kayıtlara bonus verilir)")
    ap.add_argument("-k", type=int, default=None, help="döndürülecek kayıt sayısı")
    ap.add_argument("--esik", type=float, default=None, help="en düşük skor")
    a = ap.parse_args(argv)
    if not a.indeksle and not a.ara:
        ap.print_help()
        return 1
    if a.indeksle:
        ix = indeksle(zorla=True)
        print(f"{len(ix.kayitlar)} kayıt indekslendi → {config.EMBEDDING_ONBELLEK.name} "
              f"(model: {'mock' if istemci().mock else config.GEMINI_EMBED_MODEL}, boyut: {ix.vektorler.shape[1]})")
    if a.ara:
        print(f"Sorgu: {a.ara}" + (f" | konu: {a.konu}" if a.konu else ""))
        for i, s in enumerate(ara(a.ara, konu=a.konu, k=a.k, esik=a.esik), 1):
            print(f"{i}. {s.id:<14} skor={s.skor:.3f} (benzerlik={s.benzerlik:.3f}, bonus={s.bonus:.2f})  {s.kayit['baslik']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
