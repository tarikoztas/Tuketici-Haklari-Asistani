"""RAG getirme kalitesi (docs/TEST_SETI_TALIMATI.md §4). LLM çağrısı yok, yalnızca embedding.

Her vaka için kullanıcının ham metni sorgu olarak kullanılır ve şunlar ölçülür:
- recall@5: zorunlu madde gruplarından en az birinin ilk 5'te bulunduğu vaka oranı,
- grup_kapsama@5: ilk 5'te karşılanan zorunlu grup oranının ortalaması,
- ortalama_sira: ilk eşleşen zorunlu maddenin tüm sıralamadaki ortalama sırası (1 = en iyi).
Konu bonusu açık ve kapalı karşılaştırılır. Bonus açıkken vakanın beklenen konusu verilir (olay
çıkarımının konuyu doğru bulduğu varsayımı); bu, bonusun en iyi durumdaki katkısını gösterir.

  python -m eval.rag_eval            # dev ve test
  python -m eval.rag_eval --bolum dev
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from statistics import mean

from app import config, rag
from app.llm import istemci
from eval.metrics import esles
from eval.run_eval import kaydet, senaryolari_oku, sonuc_yolu


def _olc(siralama: list[str], gruplar: list[list[str]], k: int) -> dict:
    ilk_k = siralama[:k]
    karsilanan = [any(esles(a, z) for a in ilk_k for z in g) for g in gruplar]
    siralar = [i + 1 for i, a in enumerate(siralama) if any(esles(a, z) for g in gruplar for z in g)]
    return {"isabet": int(any(karsilanan)), "grup_kapsama": sum(karsilanan) / len(gruplar),
            "ilk_sira": siralar[0] if siralar else None}


def degerlendir(bolumler: tuple[str, ...] = ("dev", "test"), k: int | None = None) -> dict:
    k = k or config.RAG_K
    ind = rag.indeks()
    sonuc: dict = {"tarih": dt.datetime.now().isoformat(timespec="seconds"),
                   "embed_model": "mock" if istemci().mock else config.GEMINI_EMBED_MODEL,
                   "k": k, "esik": config.RAG_ESIK, "konu_bonusu": config.RAG_KONU_BONUSU, "bolumler": {}}
    for bolum in bolumler:
        vakalar = []
        for s in senaryolari_oku():
            gruplar = s["beklenen"].get("zorunlu_madde_gruplari") or []
            if s["bolum"] != bolum or not gruplar:
                continue
            v = ind.sorgu_vektoru(s["girdi"])
            kayit = {"id": s["id"], "kategori": s["kategori"]}
            for ad, konu in (("bonus_kapali", None), ("bonus_acik", s["beklenen"].get("konu"))):
                tum = [r.id for r in ind.sirala(v, konu=konu, k=len(ind.kayitlar), esik=-1.0)]
                esikli = [r.id for r in ind.sirala(v, konu=konu, k=k)]
                o = _olc(tum, gruplar, k)
                o.update(_olc(esikli, gruplar, k) | {"ilk_sira": o["ilk_sira"]})
                o["ilk5"] = esikli
                kayit[ad] = o
            vakalar.append(kayit)
        ozet = {}
        for ad in ("bonus_kapali", "bonus_acik"):
            siralar = [v[ad]["ilk_sira"] for v in vakalar if v[ad]["ilk_sira"]]
            ozet[ad] = {"recall@5": round(mean(v[ad]["isabet"] for v in vakalar), 4) if vakalar else None,
                        "grup_kapsama@5": round(mean(v[ad]["grup_kapsama"] for v in vakalar), 4) if vakalar else None,
                        "ortalama_sira": round(mean(siralar), 2) if siralar else None}
        sonuc["bolumler"][bolum] = {"vaka": len(vakalar), "ozet": ozet, "vakalar": vakalar}
    return sonuc


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="RAG recall@5 değerlendirmesi")
    p.add_argument("--bolum", choices=("dev", "test"), nargs="*", default=["dev", "test"])
    p.add_argument("-k", type=int, default=None)
    a = p.parse_args(argv)
    sonuc = degerlendir(tuple(a.bolum), a.k)
    kaydet(sonuc_yolu("rag_eval"), sonuc)
    for bolum, b in sonuc["bolumler"].items():
        print(f"{bolum} ({b['vaka']} vaka):")
        for ad, o in b["ozet"].items():
            print(f"  {ad:13s} recall@5={o['recall@5']}  grup_kapsama@5={o['grup_kapsama@5']}  "
                  f"ortalama_sira={o['ortalama_sira']}")
    print("Embedding isteği:", istemci().sayac.embed_istek)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
