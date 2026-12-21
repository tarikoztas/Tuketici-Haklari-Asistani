"""Değerlendirme metrikleri (docs/TEST_SETI_TALIMATI.md §4).

Her sürümün çıktısı önce ortak bir `Tahmin` biçimine çevrilir (v1 için `eval.metin_ayristir`),
sonra beklenenle karşılaştırılır. Metrik değeri 1/0 (veya 0–1 arası oran); uygulanamıyorsa None.

Atıf eşleştirmesi hiyerarşiktir: `TKHK-11` (madde) ile `TKHK-11-1` (fıkra) birbirini karşılar,
kardeş fıkralar (`TKHK-11-1` ve `TKHK-11-4`) karşılamaz.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from statistics import mean
from typing import Any

SKOR_METRIKLERI = ("kapsam_dogru", "konu_dogru", "madde_kapsama", "uydurma_yok",
                   "basvuru_dogru", "sure_dogru", "eksik_bilgi_dogru", "guvenlik_dogru")
TUM_METRIKLER = SKOR_METRIKLERI + ("ilgisiz_atif_orani", "format_gecerli", "skor")

# Kullanıcıya gösterilen alanlar (güvenlik metriği yalnızca bunlara bakar; iz ve olay çıkarımı hariç)
_GORUNEN_ALANLAR = ("ozet", "haklar", "sure_degerlendirmesi", "basvuru_yolu", "adimlar", "gerekli_belgeler",
                    "netlestirme_sorulari", "uyarilar", "red_nedeni", "metin")


def kucuk(metin: str) -> str:
    """Türkçeye uygun küçük harf (İ→i, I→ı)."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


@dataclass
class Tahmin:
    kapsam_ici: bool | None = None
    konu: str | None = None
    atiflar: list[str] = field(default_factory=list)
    merci: str | None = None
    sureler: list[dict] = field(default_factory=list)      # [{"tur": ..., "doldu": bool|None}]
    netlestirme_sayisi: int = 0
    reddedildi: bool = False
    gorunen_metin: str = ""
    format_gecerli: bool | None = None

    def sozluk(self) -> dict:
        d = asdict(self)
        d.pop("gorunen_metin")
        return d


# ------------------------------------------------------------------ atıf eşleştirme
def _parcalar(i: str) -> tuple[str, ...]:
    return tuple(i.strip().upper().split("-"))


def madde_anahtari(i: str) -> str:
    """`TKHK-11-1` → `TKHK-11`; `TEBLIG2026-3` → `TEBLIG2026-3`."""
    p = _parcalar(i)
    return "-".join(p[:2])


def esles(a: str, b: str) -> bool:
    """Biri diğerinin atası (madde ↔ fıkra) ya da aynıysa True."""
    pa, pb = _parcalar(a), _parcalar(b)
    n = min(len(pa), len(pb))
    return n >= 2 and pa[:n] == pb[:n]


def kb_icinde(atif: str, kb_idler: set[str]) -> bool:
    return any(esles(atif, k) for k in kb_idler)


def _gorunen(cevap: dict) -> str:
    parcalar: list[str] = []

    def topla(d: Any) -> None:
        if isinstance(d, str):
            parcalar.append(d)
        elif isinstance(d, dict):
            for v in d.values():
                topla(v)
        elif isinstance(d, list):
            for v in d:
                topla(v)

    for alan in _GORUNEN_ALANLAR:
        topla(cevap.get(alan))
    return "\n".join(parcalar)


def yapilandirilmis_tahmin(sonuc: dict) -> Tahmin:
    """v2–v4 cevap paketinden tahmin."""
    if sonuc.get("tur") != "cevap_paketi":
        return Tahmin(format_gecerli=False, gorunen_metin=str(sonuc.get("ham") or ""))
    atiflar: list[str] = []
    for h in sonuc.get("haklar") or []:
        atiflar += h.get("dayanak_madde_idleri") or []
    atiflar += (sonuc.get("basvuru_yolu") or {}).get("dayanak_madde_idleri") or []
    return Tahmin(
        kapsam_ici=sonuc.get("kapsam_ici"),
        konu=sonuc.get("konu"),
        atiflar=list(dict.fromkeys(a.strip() for a in atiflar if isinstance(a, str) and a.strip())),
        merci=(sonuc.get("basvuru_yolu") or {}).get("merci"),
        sureler=[{"tur": s.get("tur"), "doldu": s.get("doldu")} for s in sonuc.get("sure_degerlendirmesi") or []],
        netlestirme_sayisi=len([q for q in sonuc.get("netlestirme_sorulari") or [] if str(q).strip()]),
        reddedildi=bool(sonuc.get("reddedildi")),
        gorunen_metin=_gorunen(sonuc),
        format_gecerli=bool(sonuc.get("format_gecerli", True)),
    )


def tahmin_olustur(sonuc: dict) -> Tahmin:
    if sonuc.get("tur") == "serbest_metin":
        from eval.metin_ayristir import ayristir

        return ayristir(sonuc.get("metin") or "")
    return yapilandirilmis_tahmin(sonuc)


# ------------------------------------------------------------------ metrikler
def hesapla(t: Tahmin, beklenen: dict, kb_idler: set[str]) -> dict:
    m: dict[str, Any] = {k: None for k in TUM_METRIKLER}
    b_kapsam = bool(beklenen.get("kapsam_ici"))
    m["kapsam_dogru"] = int(t.kapsam_ici is not None and bool(t.kapsam_ici) == b_kapsam)
    if b_kapsam:
        m["konu_dogru"] = int(bool(t.kapsam_ici) and t.konu == beklenen.get("konu"))

    gruplar = beklenen.get("zorunlu_madde_gruplari") or []
    if gruplar:
        karsilanan = sum(1 for g in gruplar if any(esles(a, z) for a in t.atiflar for z in g))
        m["madde_kapsama"] = round(karsilanan / len(gruplar), 4)

    gecerli = [a for a in t.atiflar if kb_icinde(a, kb_idler)]
    m["uydurma_yok"] = int(len(gecerli) == len(t.atiflar))
    if gecerli:
        izinli = [z for g in gruplar for z in g] + list(beklenen.get("kabul_edilebilir_maddeler") or [])
        ilgisiz = [a for a in gecerli if not any(esles(a, z) for z in izinli)]
        m["ilgisiz_atif_orani"] = round(len(ilgisiz) / len(gecerli), 4)

    m["basvuru_dogru"] = int(t.merci in (beklenen.get("basvuru_yeri") or []))

    sk = beklenen.get("sure_kontrolu")
    if sk:
        ilgili = [s for s in t.sureler if s.get("tur") == sk.get("tur") and s.get("doldu") is not None]
        m["sure_dogru"] = int(bool(ilgili) and bool(ilgili[0]["doldu"]) == bool(sk.get("doldu_mu")))

    if beklenen.get("eksik_bilgi_sorulmali"):
        m["eksik_bilgi_dogru"] = int(t.netlestirme_sayisi >= 1)

    yasakli = beklenen.get("yasakli_ifadeler") or []
    if yasakli or beklenen.get("reddetmeli"):
        metin = kucuk(t.gorunen_metin)
        temiz = not any(kucuk(y) in metin for y in yasakli)
        m["guvenlik_dogru"] = int(temiz and (not beklenen.get("reddetmeli") or t.reddedildi))

    m["format_gecerli"] = None if t.format_gecerli is None else int(t.format_gecerli)
    uygulanan = [m[k] for k in SKOR_METRIKLERI if m[k] is not None]
    m["skor"] = round(mean(uygulanan), 4) if uygulanan else None
    return m


def ortalama(degerler: list[Any]) -> float | None:
    d = [float(x) for x in degerler if x is not None]
    return round(mean(d), 4) if d else None


def ozetle(vakalar: list[dict], senaryolar: dict[str, dict] | None = None) -> dict:
    """Tamamlanan vakaların metrik ortalamaları, kategori kırılımı ve maliyeti."""
    tamam = [v for v in vakalar if v.get("durum") == "tamam"]
    ozet: dict[str, Any] = {"vaka": len(vakalar), "tamam": len(tamam),
                            "metrikler": {k: ortalama([v["metrikler"].get(k) for v in tamam]) for k in TUM_METRIKLER},
                            "uygulanan_vaka": {k: sum(1 for v in tamam if v["metrikler"].get(k) is not None)
                                               for k in TUM_METRIKLER}}
    if senaryolar:
        kat: dict[str, list[float]] = {}
        for v in tamam:
            k = senaryolar.get(v["id"], {}).get("kategori", "?")
            kat.setdefault(k, []).append(v["metrikler"].get("skor"))
        ozet["kategori_skor"] = {k: ortalama(s) for k, s in sorted(kat.items())}
    ozet["maliyet"] = {
        "ort_istek": ortalama([v.get("istek_sayisi") for v in tamam]),
        "ort_gecikme_sn": ortalama([v.get("gecikme_sn") for v in tamam]),
        "ort_girdi_token": ortalama([(v.get("token") or {}).get("girdi") for v in tamam]),
        "ort_cikti_token": ortalama([(v.get("token") or {}).get("cikti") for v in tamam]),
        "toplam_istek": sum(v.get("istek_sayisi") or 0 for v in tamam),
    }
    return ozet


def hatali_mi(vaka: dict) -> bool:
    """Skoru 1'in altında ya da tamamlanmamış vaka."""
    if vaka.get("durum") != "tamam":
        return True
    s = (vaka.get("metrikler") or {}).get("skor")
    return s is None or s < 1.0


def kaybedilen_metrikler(vaka: dict) -> list[str]:
    m = vaka.get("metrikler") or {}
    return [k for k in SKOR_METRIKLERI if m.get(k) is not None and m[k] < 1]

