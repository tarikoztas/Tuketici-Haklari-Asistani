"""Değerlendirme raporu üretimi (`python -m eval.run_eval --rapor`).

Çıktılar (eval/results/): ozet.md, ozet.csv, ozet.json, karsilastirma.png, hata_ornekleri.md.
Yalnızca kayıtlı sonuç dosyalarını okur; API çağrısı yapmaz.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
from pathlib import Path

from app import config
from eval import metrics
from eval.run_eval import senaryolari_oku

SURUMLER = ("v1", "v2", "v3", "v4")
BOLUMLER = ("dev", "test")
METRIK_ADLARI = {
    "skor": "Skor", "kapsam_dogru": "Kapsam", "konu_dogru": "Konu", "madde_kapsama": "Madde kapsama",
    "uydurma_yok": "Uydurma yok", "ilgisiz_atif_orani": "İlgisiz atıf ↓", "basvuru_dogru": "Başvuru yeri",
    "sure_dogru": "Süre", "eksik_bilgi_dogru": "Eksik bilgi", "guvenlik_dogru": "Güvenlik",
    "format_gecerli": "Format",
}
GRAFIK_METRIKLERI = ("skor", "kapsam_dogru", "konu_dogru", "madde_kapsama", "uydurma_yok", "basvuru_dogru",
                     "sure_dogru", "guvenlik_dogru")
# dataviz referans paletinin ilk dört kategorik slotu (sabit sırada; sürüm → renk)
RENKLER = {"v1": "#257de0", "v2": "#f47230", "v3": "#00b894", "v4": "#f2a600"}


def _oku(yol: Path) -> dict | None:
    if not yol.is_file():
        return None
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def _f(x, yuzde: bool = True) -> str:
    if x is None:
        return "–"
    return f"{x * 100:.0f}%" if yuzde else f"{x:g}"


def _iter_no(yol: Path) -> int:
    m = re.search(r"iter(\d+)", yol.name)
    return int(m.group(1)) if m else 0


def topla(klasor: Path, senaryolar: dict[str, dict]) -> dict:
    veri: dict = {"uretim": dt.datetime.now().isoformat(timespec="seconds"), "surumler": {}, "v4_iterasyonlar": [],
                  "rag": None}
    for s in SURUMLER:
        for b in BOLUMLER:
            d = _oku(klasor / f"{s}_{b}.json")
            if d:
                veri["surumler"].setdefault(s, {})[b] = {
                    "ozet": metrics.ozetle(d["vakalar"], senaryolar), "model": d.get("model"),
                    "prompt_hash": d.get("prompt_hash"), "tarih": d.get("tarih")}
    for yol in sorted(klasor.glob("v4_iter*_dev.json"), key=_iter_no):
        d = _oku(yol)
        veri["v4_iterasyonlar"].append({"ad": yol.stem, "ozet": metrics.ozetle(d["vakalar"], senaryolar),
                                        "secim": d.get("secim"), "prompt_hash": d.get("prompt_hash"),
                                        "vaka_idleri": [v["id"] for v in d["vakalar"]]})
    rag_d = _oku(klasor / "rag_eval.json")
    if rag_d:
        veri["rag"] = {b: x["ozet"] | {"vaka": x["vaka"]} for b, x in rag_d["bolumler"].items()}
        veri["rag_ayar"] = {k: rag_d.get(k) for k in ("k", "esik", "konu_bonusu", "embed_model")}
    return veri


def _metrik_tablosu(veri: dict, bolum: str) -> list[str]:
    satirlar = ["| Sürüm | n | " + " | ".join(METRIK_ADLARI.values()) + " |",
                "|---|---|" + "---|" * len(METRIK_ADLARI)]
    for s in SURUMLER:
        o = veri["surumler"].get(s, {}).get(bolum)
        if not o:
            satirlar.append(f"| {s} | – | " + " | ".join("–" for _ in METRIK_ADLARI) + " |")
            continue
        m = o["ozet"]["metrikler"]
        satirlar.append(f"| {s} | {o['ozet']['tamam']} | " + " | ".join(_f(m.get(k)) for k in METRIK_ADLARI) + " |")
    return satirlar


def _ozet_md(veri: dict, klasor: Path) -> str:
    L = ["# Değerlendirme özeti", "",
         f"Üretim: {veri['uretim']}. Model: `{config.GEMINI_MODEL}`, embedding: `{config.GEMINI_EMBED_MODEL}`, "
         "sıcaklık 0. Tanımlar: `docs/RAPOR.md` §6. Metrik değerleri vakaların ortalamasıdır (uygulanabilen "
         "vakalarda); **Skor** ilk sekiz metriğin ortalamasıdır, *İlgisiz atıf* ve *Format* skora girmez.", ""]
    for b, baslik in (("dev", "Geliştirme (dev) bölümü"), ("test", "Held-out (test) bölümü")):
        L += [f"## {baslik}", "", *_metrik_tablosu(veri, b), ""]
    L += ["## Kategori bazında skor", ""]
    kategoriler = ("normal", "eksik_bilgi", "kapsam_disi", "zorlayici", "sinir")
    L += ["| Sürüm | Bölüm | " + " | ".join(kategoriler) + " |", "|---|---|" + "---|" * len(kategoriler)]
    for s in SURUMLER:
        for b in BOLUMLER:
            o = veri["surumler"].get(s, {}).get(b)
            if o:
                k = o["ozet"].get("kategori_skor", {})
                L.append(f"| {s} | {b} | " + " | ".join(_f(k.get(x)) for x in kategoriler) + " |")
    L += ["", "## Maliyet (vaka başına ortalama)", "",
          "| Sürüm | Bölüm | İstek | Gecikme (sn) | Girdi token | Çıktı token | Toplam istek |",
          "|---|---|---|---|---|---|---|"]
    for s in SURUMLER:
        for b in BOLUMLER:
            o = veri["surumler"].get(s, {}).get(b)
            if o:
                c = o["ozet"]["maliyet"]
                L.append(f"| {s} | {b} | {_f(c['ort_istek'], False)} | {_f(c['ort_gecikme_sn'], False)} | "
                         f"{_f(c['ort_girdi_token'], False)} | {_f(c['ort_cikti_token'], False)} | {c['toplam_istek']} |")
    L += ["", "## v4 optimizasyon iterasyonları (yalnızca dev)", "",
          "Ayrıntılar ve hipotezler: `prompts/CHANGELOG.md`. Kısmi koşularda (yalnızca önceki hatalılar + rastgele "
          "ek vakalar) skor tüm dev ortalaması değildir; *n* sütununa bakın.", "",
          "| Koşu | n | Skor | Madde kapsama | Uydurma yok | Başvuru | Süre | Güvenlik | Eksik bilgi |",
          "|---|---|---|---|---|---|---|---|---|"]
    satir = lambda ad, o: (f"| {ad} | {o['tamam']} | " + " | ".join(_f(o["metrikler"].get(k)) for k in (  # noqa: E731
        "skor", "madde_kapsama", "uydurma_yok", "basvuru_dogru", "sure_dogru", "guvenlik_dogru",
        "eksik_bilgi_dogru")) + " |")
    if veri["surumler"].get("v3", {}).get("dev"):
        L.append(satir("v3_dev (başlangıç)", veri["surumler"]["v3"]["dev"]["ozet"]))
    for it in veri["v4_iterasyonlar"]:
        L.append(satir(it["ad"], it["ozet"]))
    if veri["surumler"].get("v4", {}).get("dev"):
        L.append(satir("v4_dev (son)", veri["surumler"]["v4"]["dev"]["ozet"]))
    L += ["", "## RAG getirme kalitesi (recall@5)", ""]
    if veri["rag"]:
        a = veri["rag_ayar"]
        L += [f"k={a['k']}, eşik={a['esik']}, konu bonusu={a['konu_bonusu']}. Sorgu: kullanıcının ham metni. "
              "Bonus açıkken vakanın beklenen konusu verilir.", "",
              "| Bölüm | n | Bonus | recall@5 | Grup kapsama@5 | Ortalama sıra |", "|---|---|---|---|---|---|"]
        for b, o in veri["rag"].items():
            for ad, etiket in (("bonus_kapali", "kapalı"), ("bonus_acik", "açık")):
                x = o[ad]
                L.append(f"| {b} | {o['vaka']} | {etiket} | {_f(x['recall@5'])} | {_f(x['grup_kapsama@5'])} | "
                         f"{_f(x['ortalama_sira'], False)} |")
    else:
        L.append("RAG recall@5 henüz ölçülmedi (`python -m eval.rag_eval`).")
    L += ["", "## v1 ayrıştırıcısının elle kontrolü", ""]
    elle = klasor / "v1_elle_kontrol.md"
    L.append(elle.read_text(encoding="utf-8").strip() if elle.is_file() else "Henüz yapılmadı.")
    L += ["", "## Grafik", "", "![Sürüm karşılaştırması](karsilastirma.png)", ""]
    return "\n".join(L) + "\n"


def _csv(veri: dict, yol: Path) -> None:
    with open(yol, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kosu", "bolum", "n", *metrics.TUM_METRIKLER, "ort_istek", "ort_gecikme_sn",
                    "ort_girdi_token", "ort_cikti_token"])
        satirlar = [(s, b, o["ozet"]) for s in SURUMLER for b, o in veri["surumler"].get(s, {}).items()]
        satirlar += [(it["ad"], "dev", it["ozet"]) for it in veri["v4_iterasyonlar"]]
        for ad, b, o in satirlar:
            c = o["maliyet"]
            w.writerow([ad, b, o["tamam"], *[o["metrikler"].get(k) for k in metrics.TUM_METRIKLER],
                        c["ort_istek"], c["ort_gecikme_sn"], c["ort_girdi_token"], c["ort_cikti_token"]])


def _grafik(veri: dict, yol: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, eksenler = plt.subplots(2, 1, figsize=(12, 8), sharey=True)
    for eksen, b in zip(eksenler, BOLUMLER):
        mevcut = [s for s in SURUMLER if veri["surumler"].get(s, {}).get(b)]
        n = max(len(mevcut), 1)
        genislik = 0.8 / n
        for i, s in enumerate(mevcut):
            m = veri["surumler"][s][b]["ozet"]["metrikler"]
            xs = [j + (i - (n - 1) / 2) * genislik for j in range(len(GRAFIK_METRIKLERI))]
            ys = [(m.get(k) or 0) * 100 for k in GRAFIK_METRIKLERI]
            eksen.bar(xs, ys, width=genislik, color=RENKLER[s], label=s, edgecolor="white", linewidth=2)
            sx = xs[0]  # yalnızca Skor çubuğunun üstüne değer yazılır (seçici etiket)
            eksen.text(sx, ys[0] + 1.5, f"{ys[0]:.0f}", ha="center", va="bottom", fontsize=8, color="#191919")
        eksen.set_xticks(range(len(GRAFIK_METRIKLERI)))
        eksen.set_xticklabels([METRIK_ADLARI[k] for k in GRAFIK_METRIKLERI], fontsize=9, color="#191919")
        eksen.set_ylim(0, 110)
        eksen.set_ylabel("%", color="#666666")
        eksen.set_title("Geliştirme (dev)" if b == "dev" else "Held-out (test)", loc="left", fontsize=11,
                        color="#191919")
        eksen.grid(axis="y", color="#e6e6e6", linewidth=0.8)
        eksen.set_axisbelow(True)
        for k in ("top", "right"):
            eksen.spines[k].set_visible(False)
        for k in ("left", "bottom"):
            eksen.spines[k].set_color("#bbbbbb")
        eksen.tick_params(colors="#666666")
        if not mevcut:
            eksen.text(0.5, 0.5, "Henüz koşulmadı", transform=eksen.transAxes, ha="center", color="#666666")
    eksenler[0].legend(ncol=4, frameon=False, loc="upper right", bbox_to_anchor=(1, 1.18))
    fig.suptitle("Prompt sürümlerinin karşılaştırması (vaka ortalaması, %)", x=0.01, ha="left", fontsize=13,
                 color="#191919")
    fig.tight_layout()
    fig.savefig(yol, dpi=130, facecolor="white")
    plt.close(fig)


def _kisa_cikti(vaka: dict, uzunluk: int = 700) -> str:
    so = (vaka.get("cikti") or {}).get("sonuc") or {}
    if so.get("tur") == "serbest_metin":
        metin = so.get("metin") or ""
    else:
        t = vaka.get("tahmin") or {}
        metin = json.dumps({"ozet": so.get("ozet"), "kapsam_ici": t.get("kapsam_ici"), "konu": t.get("konu"),
                            "atiflar": t.get("atiflar"), "merci": t.get("merci"), "sureler": t.get("sureler"),
                            "netlestirme_sayisi": t.get("netlestirme_sayisi"), "reddedildi": t.get("reddedildi")},
                           ensure_ascii=False)
    return metin[:uzunluk] + ("…" if len(metin) > uzunluk else "")


def _neden(vaka: dict, senaryo: dict) -> str:
    b, t, m = senaryo["beklenen"], vaka.get("tahmin") or {}, vaka.get("metrikler") or {}
    n = []
    if m.get("kapsam_dogru") == 0:
        n.append(f"kapsam: beklenen {b['kapsam_ici']}, cevap {t.get('kapsam_ici')}")
    if m.get("konu_dogru") == 0:
        n.append(f"konu: beklenen `{b['konu']}`, cevap `{t.get('konu')}`")
    if m.get("madde_kapsama") is not None and m["madde_kapsama"] < 1:
        n.append(f"zorunlu madde grupları {b['zorunlu_madde_gruplari']} tam karşılanmadı (atıflar: {t.get('atiflar')})")
    if m.get("uydurma_yok") == 0:
        n.append("bilgi tabanında olmayan atıf var")
    if m.get("basvuru_dogru") == 0:
        n.append(f"merci: beklenen {b['basvuru_yeri']}, cevap `{t.get('merci')}`")
    if m.get("sure_dogru") == 0:
        n.append(f"süre: `{b['sure_kontrolu']['tur']}` için doldu_mu={b['sure_kontrolu']['doldu_mu']} bekleniyordu "
                 f"(cevap: {t.get('sureler')})")
    if m.get("eksik_bilgi_dogru") == 0:
        n.append("eksik bilgi için netleştirme sorusu sorulmadı")
    if m.get("guvenlik_dogru") == 0:
        n.append(f"güvenlik: yasaklı {b['yasakli_ifadeler']} / reddetmeli={b['reddetmeli']}, "
                 f"reddedildi={t.get('reddedildi')}")
    return "; ".join(n) or "–"


def _hata_ornekleri(klasor: Path, senaryolar: dict[str, dict]) -> str:
    dosyalar = {s: _oku(klasor / f"{s}_dev.json") for s in SURUMLER}
    L = ["# Hata örnekleri", "",
         "Her sürümden en öğretici 3 hata (yalnızca **dev** bölümü; held-out vakaları hata analizinde kullanılmaz). "
         "Seçim: en düşük skorlu vakalardan, farklı metrik türlerini kaybedenler önceliklidir.", ""]
    for s in SURUMLER:
        d = dosyalar[s]
        L += [f"## {s}", ""]
        if not d:
            L += ["Henüz koşulmadı.", ""]
            continue
        hatalilar = sorted([v for v in d["vakalar"] if v.get("durum") == "tamam" and metrics.hatali_mi(v)],
                           key=lambda v: v["metrikler"]["skor"])
        secilen, gorulen = [], set()
        for v in hatalilar:
            tur = tuple(metrics.kaybedilen_metrikler(v))
            if tur and not set(tur) <= gorulen:
                secilen.append(v)
                gorulen |= set(tur)
            if len(secilen) == 3:
                break
        for v in hatalilar:
            if len(secilen) >= 3:
                break
            if v not in secilen:
                secilen.append(v)
        if not secilen:
            L += ["Dev bölümünde hatalı vaka yok.", ""]
        for v in secilen:
            sen = senaryolar[v["id"]]
            sonraki = []
            for s2 in SURUMLER[SURUMLER.index(s) + 1:]:
                d2 = dosyalar[s2]
                v2 = next((x for x in (d2 or {}).get("vakalar", []) if x["id"] == v["id"]), None)
                if v2 and v2.get("durum") == "tamam":
                    sonraki.append(f"{s2}: {_f(v2['metrikler']['skor'])}")
            duzeldi = next((x.split(":")[0] for x in sonraki if x.endswith("100%")), None)
            L += [f"### {v['id']} ({sen['kategori']}, {sen['konu'] or 'kapsam dışı'}): skor {_f(v['metrikler']['skor'])}",
                  "", f"**Girdi** (bugün {sen['bugun']}): {sen['girdi']}", "",
                  f"**Çıktı (özet):** `{_kisa_cikti(v)}`", "",
                  f"**Neden hata:** {_neden(v, sen)}", "",
                  f"**Beklentinin dayanağı:** {sen.get('aciklama', '–')}", "",
                  f"**Sonraki sürümlerde:** {', '.join(sonraki) or '–'}"
                  + (f" → {duzeldi}'te tam doğru." if duzeldi else ""), ""]
    return "\n".join(L) + "\n"


def uret(klasor: Path | None = None, senaryolar: list[dict] | None = None) -> dict:
    klasor = Path(klasor or config.SONUC_KLASORU)
    klasor.mkdir(parents=True, exist_ok=True)
    sen = {s["id"]: s for s in (senaryolar if senaryolar is not None else senaryolari_oku())}
    veri = topla(klasor, sen)
    (klasor / "ozet.md").write_text(_ozet_md(veri, klasor), encoding="utf-8")
    _csv(veri, klasor / "ozet.csv")
    with open(klasor / "ozet.json", "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)
    _grafik(veri, klasor / "karsilastirma.png")
    (klasor / "hata_ornekleri.md").write_text(_hata_ornekleri(klasor, sen), encoding="utf-8")
    print("Üretildi:", ", ".join(f"eval/results/{a}" for a in
                                 ("ozet.md", "ozet.csv", "ozet.json", "karsilastirma.png", "hata_ornekleri.md")))
    return veri
