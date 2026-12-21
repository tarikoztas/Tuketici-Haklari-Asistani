#!/usr/bin/env python3
"""Teslim kontrolü.

Yönergedeki teslim şartlarını (kod, promptlar, test sonuçları, rapor, README)
ve proje kurallarını (sızıntı yok, .env commit yok, commit'lerde imza yok…) denetler.

Çalıştırma:  python scripts/teslim_kontrol.py
Çıkış kodu:  0 = hiç KALDI yok, 1 = en az bir KALDI var.

ÖNEMLİ: Bu betik kontrolleri geçmek için gevşetilmez (CLAUDE.md kural 11).
Bir kontrol hatalı görünüyorsa Tarık'a sorulur.
Yalnızca standart kütüphane kullanır.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

try:  # Windows konsolunda Türkçe karakterler için
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover
    pass

KOK = Path(__file__).resolve().parent.parent
REPO_ADI = "tarikoztas/Tuketici-Haklari-Asistani"

SURUMLER = ["v1", "v2", "v3", "v4"]
BOLUMLER = ["dev", "test"]
KONULAR = [
    "ayipli_mal", "internet_alisverisi", "garanti_tamir", "ayipli_hizmet",
    "basvuru_yolu", "fiyat_farki", "abonelik", "haksiz_sart",
]
KB_ETIKETLERI = KONULAR + ["kapsam"]
KATEGORI_ALT_SINIR = {"normal": 24, "eksik_bilgi": 5, "kapsam_disi": 5, "zorlayici": 4, "sinir": 4}
TEKNIKLER = {
    "Zero-shot": [r"zero[\s-]?shot"],
    "Few-shot": [r"few[\s-]?shot"],
    "Role prompting": [r"role[\s-]?prompt", r"rol\s+(verme|istemi|prompt)"],
    "Structured output": [r"structured[\s-]?output", r"yapılandırılmış\s+çıktı"],
    "Prompt chaining": [r"prompt[\s-]?chain", r"zincir"],
    "RAG": [r"\bRAG\b", r"retrieval[\s-]?augmented"],
    "Tool calling": [r"tool[\s-]?calling", r"function[\s-]?calling", r"araç\s+çağır"],
}
ZORUNLU_DOSYALAR = [
    "README.md", "CLAUDE.md", "GOAL.md", "requirements.txt", ".env.example", ".gitignore",
    ".claude/settings.json",
    "app/__init__.py", "app/main.py", "app/config.py", "app/llm.py", "app/rag.py",
    "app/tools.py", "app/validators.py", "app/schemas.py", "app/dilekce.py",
    "static/index.html", "static/sonuclar.html",
    "prompts/CHANGELOG.md",
    "data/bilgi_tabani/maddeler.json", "data/bilgi_tabani/KAYNAKLAR.md",
    "eval/test_senaryolari.json", "eval/run_eval.py", "eval/metrics.py", "eval/rag_eval.py",
    "eval/results/ozet.md", "eval/results/ozet.json", "eval/results/karsilastirma.png",
    "eval/results/hata_ornekleri.md",
    "docs/YONERGE.md", "docs/PROJE_PLANI.md", "docs/MODEL_SECIMI.md", "docs/RAPOR.md",
    "docs/SOZLU_HAZIRLIK.md", "docs/TESLIM_EPOSTASI.md", "docs/TARIK_YAPACAKLAR.md",
    "scripts/teslim_kontrol.py", "scripts/anahtar_kontrol.py",
]
YER_TUTUCU = re.compile(r"\b(TODO|TBD|FIXME|XXX)\b|\[doldur|lorem ipsum", re.IGNORECASE)
API_ANAHTARI = re.compile(r"AIza[0-9A-Za-z_\-]{30,}")
YASAK_COMMIT = re.compile(
    r"co-authored-by|noreply@anthropic\.com|generated with|claude-session|🤖", re.IGNORECASE
)

sonuclar: list[tuple[str, str, str]] = []


def gec(baslik: str, detay: str = "") -> None:
    sonuclar.append(("GEÇTİ", baslik, detay))


def kal(baslik: str, detay: str = "") -> None:
    sonuclar.append(("KALDI", baslik, detay))


def uyar(baslik: str, detay: str = "") -> None:
    sonuclar.append(("UYARI", baslik, detay))


def oku(yol: str) -> str | None:
    p = KOK / yol
    if not p.is_file():
        return None
    return p.read_text(encoding="utf-8", errors="replace")


def oku_json(yol: str):
    metin = oku(yol)
    if metin is None:
        return None, "dosya yok"
    try:
        return json.loads(metin), None
    except json.JSONDecodeError as e:
        return None, f"geçersiz JSON: {e}"


def calistir(komut: list[str], zaman: int = 900) -> tuple[int, str]:
    try:
        p = subprocess.run(
            komut, cwd=KOK, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=zaman,
        )
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except FileNotFoundError as e:
        return 127, str(e)
    except subprocess.TimeoutExpired:
        return 124, "zaman aşımı"


def kelime_sayisi(metin: str) -> int:
    return len(re.findall(r"\w+", metin, flags=re.UNICODE))


def basliklar(metin: str) -> list[str]:
    return [s.strip("# ").lower() for s in metin.splitlines() if s.startswith("#")]


def normalize(metin: str) -> str:
    return re.sub(r"\s+", " ", metin).strip().lower()


# --------------------------------------------------------------------------- #
def k_zorunlu_dosyalar() -> None:
    eksik = [d for d in ZORUNLU_DOSYALAR if not (KOK / d).is_file()]
    bos = [d for d in ZORUNLU_DOSYALAR
           if (KOK / d).is_file() and (KOK / d).stat().st_size == 0 and not d.endswith("__init__.py")]
    if eksik:
        kal("Zorunlu dosyalar", "eksik: " + ", ".join(eksik))
    elif bos:
        kal("Zorunlu dosyalar", "boş: " + ", ".join(bos))
    else:
        gec("Zorunlu dosyalar", f"{len(ZORUNLU_DOSYALAR)} dosya mevcut")
    testler = list((KOK / "tests").glob("test_*.py")) if (KOK / "tests").is_dir() else []
    if len(testler) >= 6:
        gec("Birim testi dosyaları", f"{len(testler)} dosya")
    else:
        kal("Birim testi dosyaları", f"en az 6 test_*.py bekleniyor, {len(testler)} var")


def k_promptlar() -> None:
    sorunlar = []
    for s in SURUMLER + ["dilekce"]:
        klasor = KOK / "prompts" / s
        mdler = [p for p in klasor.glob("*.md")] if klasor.is_dir() else []
        dolu = [p for p in mdler if len(p.read_text(encoding="utf-8", errors="replace")) >= 200]
        en_az = 3 if s in ("v3", "v4") else 1
        if len(dolu) < en_az:
            sorunlar.append(f"{s}: en az {en_az} dolu .md bekleniyor ({len(dolu)} var)")
    v2 = KOK / "prompts" / "v2"
    if not (v2.is_dir() and any("few" in p.name.lower() for p in v2.iterdir())):
        sorunlar.append("v2: few-shot dosyası yok (adında 'few' geçen)")
    changelog = oku("prompts/CHANGELOG.md") or ""
    for s in SURUMLER:
        if s not in changelog:
            sorunlar.append(f"CHANGELOG'da {s} geçmiyor")
    if not re.search(r"iterasyon", changelog, re.IGNORECASE):
        sorunlar.append("CHANGELOG'da v4 iterasyon kaydı yok")
    if sorunlar:
        kal("Promptlar ve CHANGELOG", "; ".join(sorunlar))
    else:
        gec("Promptlar ve CHANGELOG", "v1–v4 + dilekçe promptları, CHANGELOG tamam")


def k_bilgi_tabani() -> set[str]:
    veri, hata = oku_json("data/bilgi_tabani/maddeler.json")
    if hata:
        kal("Bilgi tabanı", hata)
        return set()
    if not isinstance(veri, list):
        kal("Bilgi tabanı", "kök bir liste olmalı")
        return set()
    alanlar = ["id", "kaynak", "kisa_ad", "madde_no", "baslik", "metin", "ozet",
               "konular", "url", "erisim_tarihi", "dogrulandi"]
    sorunlar, idler, etiketler, dogrulanmamis = [], [], set(), []
    for i, k in enumerate(veri):
        eksik = [a for a in alanlar if a not in k]
        if eksik:
            sorunlar.append(f"kayıt {i}: eksik alan {eksik}")
            continue
        idler.append(k["id"])
        etiketler.update(k.get("konular") or [])
        if len(str(k["metin"])) < 40:
            sorunlar.append(f"{k['id']}: metin çok kısa")
        if not str(k["url"]).startswith("http"):
            sorunlar.append(f"{k['id']}: url geçersiz")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(k["erisim_tarihi"])):
            sorunlar.append(f"{k['id']}: erisim_tarihi YYYY-AA-GG değil")
        if not k["dogrulandi"]:
            dogrulanmamis.append(k["id"])
    if len(set(idler)) != len(idler):
        sorunlar.append("tekrarlanan id var")
    if not 25 <= len(veri) <= 60:
        sorunlar.append(f"kayıt sayısı {len(veri)} (25–60 bekleniyor)")
    eksik_etiket = [e for e in KB_ETIKETLERI if e not in etiketler]
    if eksik_etiket:
        sorunlar.append(f"etiketi hiç geçmeyen konular: {eksik_etiket}")
    if sorunlar:
        kal("Bilgi tabanı", "; ".join(sorunlar[:8]))
    else:
        gec("Bilgi tabanı", f"{len(veri)} kayıt, tüm konular kapsanıyor")
    if dogrulanmamis:
        uyar("Bilgi tabanı doğrulaması",
             f"{len(dogrulanmamis)} kayıt dogrulandi=false (Tarık kontrol etmeli): {', '.join(dogrulanmamis[:10])}")
    return set(idler)


def k_test_seti(kb_idler: set[str]) -> list[dict]:
    veri, hata = oku_json("eval/test_senaryolari.json")
    if hata:
        kal("Test seti", hata)
        return []
    senaryolar = veri.get("senaryolar") if isinstance(veri, dict) else None
    if not isinstance(senaryolar, list):
        kal("Test seti", "'senaryolar' listesi yok")
        return []
    sorunlar = []
    idler = [s.get("id") for s in senaryolar]
    if len(set(idler)) != len(idler):
        sorunlar.append("tekrarlanan id")
    if len(senaryolar) < 42:
        sorunlar.append(f"{len(senaryolar)} senaryo (en az 42)")
    sayac: dict[str, int] = {}
    test_kategoriler: set[str] = set()
    konu_sayac: dict[str, int] = {}
    bolum_sayac = {"dev": 0, "test": 0}
    for s in senaryolar:
        for alan in ("id", "bolum", "kategori", "girdi", "bugun", "beklenen", "aciklama"):
            if alan not in s:
                sorunlar.append(f"{s.get('id')}: '{alan}' yok")
        b = s.get("beklenen") or {}
        for alan in ("kapsam_ici", "zorunlu_madde_gruplari", "basvuru_yeri",
                     "eksik_bilgi_sorulmali", "yasakli_ifadeler", "reddetmeli"):
            if alan not in b:
                sorunlar.append(f"{s.get('id')}: beklenen.{alan} yok")
        bolum = s.get("bolum")
        if bolum not in bolum_sayac:
            sorunlar.append(f"{s.get('id')}: bolum dev/test değil")
        else:
            bolum_sayac[bolum] += 1
        kat = s.get("kategori", "")
        sayac[kat] = sayac.get(kat, 0) + 1
        if bolum == "test":
            test_kategoriler.add(kat)
        if kat == "normal":
            konu_sayac[s.get("konu", "")] = konu_sayac.get(s.get("konu", ""), 0) + 1
        tum_idler = [m for g in b.get("zorunlu_madde_gruplari", []) for m in g]
        tum_idler += b.get("kabul_edilebilir_maddeler", [])
        bilinmeyen = [m for m in tum_idler if m not in kb_idler]
        if kb_idler and bilinmeyen:
            sorunlar.append(f"{s.get('id')}: bilgi tabanında olmayan kimlik {bilinmeyen}")
    for kat, alt in KATEGORI_ALT_SINIR.items():
        if sayac.get(kat, 0) < alt:
            sorunlar.append(f"kategori {kat}: {sayac.get(kat, 0)} (en az {alt})")
        if kat not in test_kategoriler:
            sorunlar.append(f"test bölümünde '{kat}' yok")
    for konu in KONULAR:
        if konu_sayac.get(konu, 0) < 3:
            sorunlar.append(f"normal/{konu}: {konu_sayac.get(konu, 0)} (en az 3)")
    if bolum_sayac["test"] < 10:
        sorunlar.append(f"test bölümü {bolum_sayac['test']} (en az 10)")
    if sorunlar:
        kal("Test seti", "; ".join(sorunlar[:8]))
    else:
        gec("Test seti", f"{len(senaryolar)} senaryo, dev={bolum_sayac['dev']}, test={bolum_sayac['test']}")
    return senaryolar


def k_sizinti(senaryolar: list[dict]) -> None:
    prompt_klasoru = KOK / "prompts"
    if not prompt_klasoru.is_dir() or not senaryolar:
        kal("Few-shot sızıntısı", "prompts/ veya senaryolar yok")
        return
    prompt_metni = " ".join(
        normalize(p.read_text(encoding="utf-8", errors="replace"))
        for p in prompt_klasoru.rglob("*") if p.is_file() and p.suffix in (".md", ".json", ".txt")
    )
    sizanlar = []
    for s in senaryolar:
        g = normalize(s.get("girdi", ""))
        parcalar = [g] if len(g) < 60 else [g, g[:60], g[-60:]]
        if any(len(p) >= 25 and p in prompt_metni for p in parcalar):
            sizanlar.append(s.get("id"))
    if sizanlar:
        kal("Few-shot sızıntısı", "promptlarda geçen senaryolar: " + ", ".join(sizanlar))
    else:
        gec("Few-shot sızıntısı", "hiçbir senaryo metni promptlarda geçmiyor")


def k_degerlendirme(senaryolar: list[dict]) -> None:
    beklenen_sayi = {b: sum(1 for s in senaryolar if s.get("bolum") == b) for b in BOLUMLER}
    sorunlar = []
    for surum in SURUMLER:
        for bolum in BOLUMLER:
            yol = f"eval/results/{surum}_{bolum}.json"
            veri, hata = oku_json(yol)
            if hata:
                sorunlar.append(f"{yol}: {hata}")
                continue
            vakalar = veri.get("vakalar", [])
            tamam = [v for v in vakalar if v.get("durum") == "tamam"]
            n = beklenen_sayi.get(bolum, 0)
            if n and len(tamam) < 0.9 * n:
                sorunlar.append(f"{yol}: {len(tamam)}/{n} vaka tamam (en az %90)")
            if tamam and "skor" not in (tamam[0].get("metrikler") or {}):
                sorunlar.append(f"{yol}: metriklerde 'skor' yok")
    iter_dosyalari = list((KOK / "eval" / "results").glob("v4_iter*_dev.json"))
    if not iter_dosyalari:
        sorunlar.append("v4 iterasyon sonuçları (v4_iter*_dev.json) yok")
    ozet = oku("eval/results/ozet.md") or ""
    for surum in SURUMLER:
        if surum not in ozet:
            sorunlar.append(f"ozet.md'de {surum} yok")
    if not re.search(r"recall", ozet, re.IGNORECASE):
        sorunlar.append("ozet.md'de RAG recall@5 yok")
    if sorunlar:
        kal("Değerlendirme sonuçları", "; ".join(sorunlar[:8]))
    else:
        gec("Değerlendirme sonuçları", f"v1–v4 × dev/test + {len(iter_dosyalari)} v4 iterasyonu")


def k_rapor() -> None:
    metin = oku("docs/RAPOR.md")
    if metin is None:
        kal("Proje raporu", "docs/RAPOR.md yok")
        return
    sorunlar = []
    n = kelime_sayisi(metin)
    if n < 2500:
        sorunlar.append(f"{n} kelime (en az 2500)")
    bas = " | ".join(basliklar(metin))
    gerekli = {
        "Problem": r"problem", "Model": r"model", "Mimari": r"mimari",
        "Prompt Tasarımı": r"prompt tasar", "Teknikler": r"teknik", "Test": r"test",
        "Sonuçlar": r"sonuç", "Optimizasyon": r"optimizasyon", "Arayüz": r"arayüz",
        "Sınırlılık/Etik": r"sınırlıl|etik", "Kaynaklar": r"kaynak",
    }
    eksik = [ad for ad, desen in gerekli.items() if not re.search(desen, bas)]
    if eksik:
        sorunlar.append("eksik başlık: " + ", ".join(eksik))
    eksik_teknik = [t for t, desenler in TEKNIKLER.items()
                    if not any(re.search(d, metin, re.IGNORECASE) for d in desenler)]
    if eksik_teknik:
        sorunlar.append("geçmeyen teknik: " + ", ".join(eksik_teknik))
    if not re.search(r"^\|.*\|\s*$", metin, re.MULTILINE):
        sorunlar.append("tablo yok")
    if "karsilastirma.png" not in metin:
        sorunlar.append("karsilastirma.png grafiğine atıf yok")
    if YER_TUTUCU.search(metin):
        sorunlar.append("yer tutucu metin var (TODO/TBD/[doldur…)")
    if sorunlar:
        kal("Proje raporu", "; ".join(sorunlar))
    else:
        gec("Proje raporu", f"{n} kelime, tüm bölümler ve 7 teknik mevcut")


def k_readme() -> None:
    metin = oku("README.md")
    if metin is None:
        kal("README", "yok")
        return
    sorunlar = []
    bas = " | ".join(basliklar(metin))
    for ad, desen in {"Kurulum": r"kurulum", "Çalıştırma": r"çalıştır", "Teknikler": r"teknik",
                      "Test/Değerlendirme": r"test|değerlendirme", "Proje yapısı": r"yapı",
                      "Uyarı/Sınırlılık": r"uyarı|sınırlıl"}.items():
        if not re.search(desen, bas):
            sorunlar.append(f"'{ad}' başlığı yok")
    if "GEMINI_API_KEY" not in metin:
        sorunlar.append("GEMINI_API_KEY kurulum adımı yok")
    if not re.search(r"hukuki\s+danışmanlık", metin, re.IGNORECASE):
        sorunlar.append("hukuki danışmanlık uyarısı yok")
    eksik_teknik = [t for t, desenler in TEKNIKLER.items()
                    if not any(re.search(d, metin, re.IGNORECASE) for d in desenler)]
    if eksik_teknik:
        sorunlar.append("geçmeyen teknik: " + ", ".join(eksik_teknik))
    if YER_TUTUCU.search(metin):
        sorunlar.append("yer tutucu metin var")
    if sorunlar:
        kal("README", "; ".join(sorunlar))
    else:
        gec("README", "gerekli bölümler mevcut")


def k_diger_belgeler() -> None:
    soz = oku("docs/SOZLU_HAZIRLIK.md") or ""
    n_soru = len(re.findall(r"^###\s*S\d+", soz, re.MULTILINE))
    if n_soru >= 20:
        gec("Sözlü hazırlık", f"{n_soru} soru")
    else:
        kal("Sözlü hazırlık", f"{n_soru} soru (en az 20, '### S1:' biçiminde)")

    eposta = oku("docs/TESLIM_EPOSTASI.md") or ""
    eksik = [x for x in ("eisenkul@iuc.edu.tr", f"github.com/{REPO_ADI}", "Öğrenci No")
             if x.lower() not in eposta.lower()]
    if eksik:
        kal("Teslim e-postası taslağı", "eksik: " + ", ".join(eksik))
    else:
        gec("Teslim e-postası taslağı", "alıcı, repo bağlantısı ve öğrenci no alanı var")

    model = oku("docs/MODEL_SECIMI.md") or ""
    if len(model) < 300:
        kal("Model seçimi belgesi", "çok kısa ya da yok")
    else:
        gec("Model seçimi belgesi")

    ekran = list((KOK / "docs" / "ekran_goruntuleri").glob("*.png"))
    if len(ekran) >= 3:
        gec("Ekran görüntüleri", f"{len(ekran)} PNG")
    else:
        uyar("Ekran görüntüleri", f"{len(ekran)} PNG (raporda en az 3 önerilir; Tarık ekleyebilir)")


def k_goal() -> None:
    metin = oku("GOAL.md") or ""
    kesit = metin.split("## Aşama 10")[0]
    acik = re.findall(r"^- \[ \] (.+)$", kesit, re.MULTILINE)
    if acik:
        kal("GOAL.md aşamaları", f"{len(acik)} işaretsiz kutu (Aşama 0–9), ilki: {acik[0][:70]}")
    else:
        gec("GOAL.md aşamaları", "Aşama 0–9 tamam")


def k_ayarlar_ve_guvenlik() -> None:
    ayar, hata = oku_json(".claude/settings.json")
    if hata:
        kal("Claude Code commit ayarı", hata)
    else:
        att = (ayar or {}).get("attribution", {})
        if att.get("commit") == "" and att.get("pr") == "":
            gec("Claude Code commit ayarı", "attribution.commit ve attribution.pr boş")
        else:
            kal("Claude Code commit ayarı", "attribution.commit/pr boş string olmalı")

    gitignore = oku(".gitignore") or ""
    if not re.search(r"^\.env\s*$", gitignore, re.MULTILINE):
        kal(".env gitignore", ".gitignore'da '.env' satırı yok")
    else:
        gec(".env gitignore")


def k_git() -> None:
    kod, cikti = calistir(["git", "rev-parse", "--is-inside-work-tree"])
    if kod != 0:
        kal("Git deposu", "git deposu değil")
        return
    _, remote = calistir(["git", "remote", "get-url", "origin"])
    if REPO_ADI.lower() not in remote.lower():
        kal("Git remote", f"origin {REPO_ADI} değil: {remote.strip()}")
    else:
        gec("Git remote", remote.strip())

    _, izli = calistir(["git", "ls-files"])
    izli_dosyalar = [d for d in izli.splitlines() if d.strip()]
    if any(Path(d).name in (".env", ".env.local") for d in izli_dosyalar):
        kal(".env takibi", ".env git tarafından izleniyor, hemen kaldırılmalı")
    else:
        gec(".env takibi", ".env izlenmiyor")

    anahtarli = []
    for d in izli_dosyalar:
        p = KOK / d
        if p.is_file() and p.stat().st_size < 2_000_000:
            try:
                if API_ANAHTARI.search(p.read_text(encoding="utf-8", errors="ignore")):
                    anahtarli.append(d)
            except OSError:
                pass
    if anahtarli:
        kal("API anahtarı sızıntısı", "anahtara benzeyen metin: " + ", ".join(anahtarli))
    else:
        gec("API anahtarı sızıntısı", "izlenen dosyalarda anahtar yok")

    _, log = calistir(["git", "log", "--all", "--format=%H%x1f%an%x1f%ae%x1f%cn%x1f%ce%x1f%B%x1e"])
    sorunlu = []
    for kayit in log.split("\x1e"):
        alanlar = kayit.strip().split("\x1f")
        if len(alanlar) < 6:
            continue
        h, an, ae, cn, ce, govde = alanlar[:6]
        kimlik = f"{an} {ae} {cn} {ce}"
        if YASAK_COMMIT.search(govde) or re.search(r"claude|anthropic", kimlik, re.IGNORECASE):
            sorunlu.append(h[:8])
    if sorunlu:
        kal("Commit imzaları", "Claude/Co-Authored-By izi olan commit'ler: " + ", ".join(sorunlu[:10]))
    else:
        gec("Commit imzaları", "hiçbir commit'te Claude/ortak yazar izi yok")

    _, durum = calistir(["git", "status", "--porcelain"])
    if durum.strip():
        kal("Çalışma ağacı", "commit edilmemiş değişiklik var:\n      " + durum.strip().replace("\n", "\n      ")[:500])
    else:
        gec("Çalışma ağacı", "temiz")

    kod, ileride = calistir(["git", "rev-list", "--count", "@{u}..HEAD"])
    if kod != 0:
        kal("Push durumu", "upstream yok (git push -u origin main)")
    elif ileride.strip() != "0":
        kal("Push durumu", f"push edilmemiş {ileride.strip()} commit var")
    else:
        gec("Push durumu", "origin ile senkron")


def k_calisabilirlik() -> None:
    kod, cikti = calistir([sys.executable, "-c", "import app.main"], zaman=120)
    if kod == 0:
        gec("Uygulama içe aktarılabiliyor", "import app.main (anahtarsız)")
    else:
        kal("Uygulama içe aktarılabiliyor", cikti.strip().splitlines()[-1] if cikti.strip() else f"kod {kod}")
    kod, cikti = calistir([sys.executable, "-m", "pytest", "-q"], zaman=900)
    son = cikti.strip().splitlines()[-1] if cikti.strip() else ""
    if kod == 0:
        gec("pytest", son)
    else:
        kal("pytest", son or f"kod {kod}")


def main() -> int:
    print(f"Teslim kontrolü: {KOK}\n")
    k_zorunlu_dosyalar()
    k_promptlar()
    kb = k_bilgi_tabani()
    senaryolar = k_test_seti(kb)
    k_sizinti(senaryolar)
    k_degerlendirme(senaryolar)
    k_rapor()
    k_readme()
    k_diger_belgeler()
    k_goal()
    k_ayarlar_ve_guvenlik()
    k_calisabilirlik()
    k_git()  # en sonda: pytest'in oluşturduğu dosyalar da temizlik kontrolüne girsin

    simge = {"GEÇTİ": "✔", "KALDI": "✘", "UYARI": "!"}
    for durum, baslik, detay in sonuclar:
        satir = f"[{simge[durum]} {durum}] {baslik}"
        if detay:
            satir += f": {detay}"
        print(satir)
    n_kal = sum(1 for d, *_ in sonuclar if d == "KALDI")
    n_uyar = sum(1 for d, *_ in sonuclar if d == "UYARI")
    print()
    if n_kal == 0:
        print(f"TÜM KONTROLLER GEÇTİ ({n_uyar} uyarı)")
        return 0
    print(f"{n_kal} KONTROL KALDI, {n_uyar} uyarı")
    return 1


if __name__ == "__main__":
    sys.exit(main())
