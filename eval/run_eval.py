"""Değerlendirme betiği (docs/TEST_SETI_TALIMATI.md §3).

Örnekler:
  python -m eval.run_eval --surum v3 --bolum dev
  python -m eval.run_eval --surum all --bolum test --held-out-onay      # en sonda, bir kez
  python -m eval.run_eval --surum v4 --bolum dev --cikti v4_iter1_dev
  python -m eval.run_eval --surum v4 --bolum dev --sadece-hatalilar eval/results/v4_iter1_dev.json --ek-rastgele 5 --cikti v4_iter2_dev
  python -m eval.run_eval --rapor

Davranış:
- Her vaka bittiği anda sonuç dosyasına yazılır; yeniden çalıştırınca tamamlananlar atlanır (`--yeniden` zorlar).
- Prompt dosyaları değiştiyse (prompt_hash farklı) eski sonuçlarla karışmasın diye durur.
- Günlük kota bittiğinde o ana kadarki sonuçlar kayıtlıdır; betik devam komutunu yazar ve 3 koduyla çıkar.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import time
from pathlib import Path

from app import config, prompts, rag
from app.llm import KotaBittiHatasi, istemci
from app.pipeline import SURUMLER, analiz_et
from eval import metrics

KOTA_CIKIS_KODU = 3
BOLUMLER = ("dev", "test")


def senaryolari_oku(yol: Path | None = None) -> list[dict]:
    with open(yol or config.SENARYOLAR, encoding="utf-8") as f:
        return json.load(f)["senaryolar"]


def sonuc_yolu(ad: str, klasor: Path | None = None) -> Path:
    return Path(klasor or config.SONUC_KLASORU) / f"{ad}.json"


def kaydet(yol: Path, veri: dict) -> None:
    """Yarıda kesilmeye karşı geçici dosyaya yazıp yer değiştirir."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_suffix(".json.tmp")
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)
    os.replace(gecici, yol)


def _ciktiyi_kucult(sonuc: dict, iz: dict) -> dict:
    """Sonuç dosyasına yazılacak çıktı: cevap + izin özeti (ham metinler korunur)."""
    return {
        "sonuc": {k: v for k, v in sonuc.items() if k != "maddeler"},
        "iz": {
            "adimlar": [{k: v for k, v in a.items() if k != "cikti"} for a in iz.get("adimlar", [])],
            "getirilen_maddeler": [g["id"] for g in iz.get("getirilen_maddeler", [])],
            "arac_cagrilari": iz.get("arac_cagrilari", []),
            "dogrulama_hatalari": iz.get("dogrulama_hatalari", []),
        },
    }


def vaka_degerlendir(surum: str, senaryo: dict, kb_idler: set[str]) -> dict:
    bas = time.monotonic()
    r = analiz_et(senaryo["girdi"], surum=surum, bugun=senaryo["bugun"])
    sure = round(time.monotonic() - bas, 2)
    tahmin = metrics.tahmin_olustur(r["sonuc"])
    return {
        "id": senaryo["id"],
        "durum": "tamam",
        "cikti": _ciktiyi_kucult(r["sonuc"], r["iz"]),
        "tahmin": tahmin.sozluk(),
        "atiflar": tahmin.atiflar,
        "metrikler": metrics.hesapla(tahmin, senaryo["beklenen"], kb_idler),
        "istek_sayisi": r["iz"]["istek_sayisi"],
        "gecikme_sn": sure,
        "token": r["iz"]["token"],
    }


def yeniden_puanla(veri: dict, senaryolar: list[dict]) -> dict:
    """Kayıtlı çıktılardan metrikleri yeniden hesaplar (API çağrısı yok). Ayrıştırıcı/metrik düzeltmeleri için."""
    kb_idler = set(rag.kayit_sozlugu())
    sen = {s["id"]: s for s in senaryolar}
    for v in veri.get("vakalar", []):
        if v.get("durum") != "tamam" or v["id"] not in sen:
            continue
        t = metrics.tahmin_olustur(v["cikti"]["sonuc"])
        v["tahmin"], v["atiflar"] = t.sozluk(), t.atiflar
        v["metrikler"] = metrics.hesapla(t, sen[v["id"]]["beklenen"], kb_idler)
    veri["ozet"] = metrics.ozetle(veri.get("vakalar", []), sen)
    return veri


def vaka_secimi(senaryolar: list[dict], bolum: str, sadece_hatalilar: str | None, ek_rastgele: int,
                ids: list[str] | None, tohum: int = 42) -> list[dict]:
    secim = [s for s in senaryolar if s["bolum"] == bolum]
    if ids:
        secim = [s for s in secim if s["id"] in ids]
    if sadece_hatalilar:
        with open(sadece_hatalilar, encoding="utf-8") as f:
            onceki = json.load(f)
        hatali = {v["id"] for v in onceki.get("vakalar", []) if metrics.hatali_mi(v)}
        digerleri = [s for s in secim if s["id"] not in hatali]
        ek = {s["id"] for s in random.Random(tohum).sample(digerleri, min(ek_rastgele, len(digerleri)))}
        secim = [s for s in secim if s["id"] in hatali or s["id"] in ek]
    return secim


def kos(surum: str, bolum: str, *, ad: str | None = None, yeniden: bool = False,
        sadece_hatalilar: str | None = None, ek_rastgele: int = 0, ids: list[str] | None = None,
        klasor: Path | None = None, senaryolar: list[dict] | None = None) -> int:
    """Bir sürümü bir bölümde koşar. Dönüş: çıkış kodu (0 tamam, 3 kota bitti)."""
    senaryolar = senaryolar if senaryolar is not None else senaryolari_oku()
    ad = ad or f"{surum}_{bolum}"
    yol = sonuc_yolu(ad, klasor)
    p_hash = prompts.surum_hash(surum)
    c = istemci()
    model = "mock" if c.mock else config.GEMINI_MODEL
    if yol.is_file() and not yeniden:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
        if veri.get("prompt_hash") != p_hash:
            print(f"HATA: {yol.name} farklı bir prompt sürümüyle (hash {veri.get('prompt_hash')}) üretilmiş; "
                  f"şimdiki hash {p_hash}. Yeni bir --cikti adı verin ya da --yeniden kullanın.")
            return 2
    else:
        veri = {"surum": surum, "bolum": bolum, "model": model, "embed_model": config.GEMINI_EMBED_MODEL,
                "tarih": dt.datetime.now().isoformat(timespec="seconds"), "prompt_hash": p_hash,
                "secim": {"sadece_hatalilar": sadece_hatalilar, "ek_rastgele": ek_rastgele, "ids": ids},
                "vakalar": []}
    secim = vaka_secimi(senaryolar, bolum, sadece_hatalilar, ek_rastgele, ids)
    tamamlanan = {v["id"] for v in veri["vakalar"] if v.get("durum") == "tamam"}
    kb_idler = set(rag.kayit_sozlugu())
    sen_sozluk = {s["id"]: s for s in senaryolar}
    kalan = [s for s in secim if s["id"] not in tamamlanan]
    print(f"{ad}: {len(secim)} vaka, {len(tamamlanan & {s['id'] for s in secim})} tamamlanmış, {len(kalan)} kalan")
    for i, s in enumerate(kalan, 1):
        try:
            vaka = vaka_degerlendir(surum, s, kb_idler)
        except KotaBittiHatasi as e:
            veri["ozet"] = metrics.ozetle(veri["vakalar"], sen_sozluk)
            kaydet(yol, veri)
            komut = f"python -m eval.run_eval --surum {surum} --bolum {bolum}"
            if ad != f"{surum}_{bolum}":
                komut += f" --cikti {ad}"
            if sadece_hatalilar:
                komut += f" --sadece-hatalilar {sadece_hatalilar} --ek-rastgele {ek_rastgele}"
            print(f"\nGÜNLÜK KOTA BİTTİ ({e}). {len(veri['vakalar'])} vaka kaydedildi: {yol}\n"
                  f"Kota yenilenince devam etmek için: {komut}")
            return KOTA_CIKIS_KODU
        except Exception as e:  # noqa: BLE001 — bir vakanın hatası koşuyu durdurmaz, kaydedilir
            vaka = {"id": s["id"], "durum": "hata", "hata": f"{type(e).__name__}: {e}"[:500]}
        veri["vakalar"] = [v for v in veri["vakalar"] if v["id"] != s["id"]] + [vaka]
        veri["vakalar"].sort(key=lambda v: v["id"])
        veri["ozet"] = metrics.ozetle(veri["vakalar"], sen_sozluk)
        kaydet(yol, veri)
        skor = (vaka.get("metrikler") or {}).get("skor")
        print(f"  [{i}/{len(kalan)}] {s['id']} {vaka['durum']} skor={skor} istek={vaka.get('istek_sayisi')}")
    o = veri.get("ozet") or metrics.ozetle(veri["vakalar"], sen_sozluk)
    print(f"{ad}: tamam={o['tamam']}/{o['vaka']} ortalama skor={o['metrikler']['skor']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Tüketici Hakları Asistanı değerlendirmesi")
    p.add_argument("--surum", help="v1 | v2 | v3 | v4 | all")
    p.add_argument("--bolum", choices=BOLUMLER, default="dev")
    p.add_argument("--cikti", help="sonuç dosyası adı (uzantısız), ör. v4_iter1_dev")
    p.add_argument("--yeniden", action="store_true", help="tamamlanmış vakaları da yeniden koş")
    p.add_argument("--sadece-hatalilar", help="önceki sonuç dosyasındaki hatalı vakaları koş")
    p.add_argument("--ek-rastgele", type=int, default=0, help="hatalılara ek rastgele dev vakası sayısı")
    p.add_argument("--id", nargs="*", help="yalnızca bu vaka kimlikleri")
    p.add_argument("--held-out-onay", action="store_true",
                   help="test bölümü koşusu için zorunlu onay (held-out en sonda bir kez koşulur)")
    p.add_argument("--rapor", action="store_true", help="ozet.md / ozet.csv / ozet.json / grafik üret")
    p.add_argument("--yeniden-puanla", action="store_true",
                   help="eval/results altındaki tüm koşuların metriklerini kayıtlı çıktılardan yeniden hesapla")
    a = p.parse_args(argv)
    if a.yeniden_puanla:
        senaryolar = senaryolari_oku()
        for yol in sorted(config.SONUC_KLASORU.glob("v*_*.json")):
            with open(yol, encoding="utf-8") as f:
                veri = json.load(f)
            kaydet(yol, yeniden_puanla(veri, senaryolar))
            print(f"{yol.name}: skor={veri['ozet']['metrikler']['skor']}")
        if not a.rapor:
            return 0
    if a.rapor:
        from eval import rapor

        rapor.uret()
        return 0
    if not a.surum:
        p.error("--surum ya da --rapor gerekli")
    if a.bolum == "test" and not a.held_out_onay:
        print("Held-out (test) bölümü yalnızca en sonda, tüm sürümler için bir kez koşulur (CLAUDE.md kural 5).\n"
              "Bilerek koşuyorsanız --held-out-onay ekleyin.")
        return 2
    if a.sadece_hatalilar and a.bolum != "dev":
        p.error("--sadece-hatalilar yalnızca dev bölümünde kullanılabilir")
    surumler = list(SURUMLER) if a.surum == "all" else [a.surum]
    for s in surumler:
        if s not in SURUMLER:
            p.error(f"bilinmeyen sürüm: {s}")
        if a.cikti and len(surumler) > 1:
            p.error("--cikti tek sürümle kullanılır")
        kod = kos(s, a.bolum, ad=a.cikti, yeniden=a.yeniden, sadece_hatalilar=a.sadece_hatalilar,
                  ek_rastgele=a.ek_rastgele, ids=a.id)
        if kod:
            return kod
    print("Sayaç:", istemci().sayac.kopya())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
