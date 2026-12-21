"""MOCK_LLM=1 için sahte yanıtlayıcı.

API çağrısı yapmadan her zincir adımına anahtar kelimelere dayalı, şemaya uyan tutarlı cevaplar
üretir. Amaç arayüz geliştirme, demo ve birim testleridir; değerlendirmede kullanılmaz.
"""
from __future__ import annotations

import json
import re

from app import config
from app.llm import AracCagrisi, LLMIstegi, LLMYaniti

_KONU_KELIMELERI = [
    ("fiyat_farki", r"kasa|etiket|raf"),
    ("abonelik", r"abonelik|üyelik|iptal ettir|aboneliğ"),
    ("haksiz_sart", r"iade (ve değişim )?yapılmaz|sorumlu değildir|sözleşmede .* madde"),
    ("garanti_tamir", r"garanti|servis|tamir"),
    ("ayipli_hizmet", r"temizleme|usta|fotoğrafçı|kuaför|bakım|hizmet"),
    ("basvuru_yolu", r"nereye|hakem heyeti|mahkeme"),
    ("internet_alisverisi", r"internet|online|e-ticaret|sipariş|kargo"),
    ("ayipli_mal", r"bozuk|bozuldu|arıza|çalışmıyor|kırık|çatla"),
]
_KAPSAM_DISI = r"şahıs|ilan sitesi|şirket(imiz)? adına|kredi|kira|ev sahibi|trafik cezası|komşu"


def _etiket(metin: str, ad: str) -> str:
    m = re.search(rf"<{ad}>(.*?)</{ad}>", metin, re.DOTALL)
    return m.group(1).strip() if m else ""


def _bugun(metin: str) -> str:
    m = re.search(r"Bugün: (\d{4}-\d{2}-\d{2})", metin)
    return m.group(1) if m else "2026-12-21"


def _kucuk(metin: str) -> str:
    """Türkçe küçük harf (İ→i, I→ı); casefold 'İ' için birleşik nokta üretir."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _olay(metin: str, bugun: str) -> dict:
    k = _kucuk(metin)
    kapsam = not re.search(_KAPSAM_DISI, k)
    konu = next((ad for ad, desen in _KONU_KELIMELERI if re.search(desen, k)), "ayipli_mal") if kapsam else None
    tutar = None
    m = re.search(r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?\s*(bin)?\s*(tl|lira)", k)
    if m:
        tutar = float(m.group(1).replace(".", "")) * (1000 if m.group(2) else 1)
    teslim = None
    m = re.search(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b", metin)
    if m:
        teslim = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    goreli = None
    m = re.search(r"(\d+)\s*(gün|hafta|ay)\s*(önce|dür|dir|tır|tir)", k)
    if m:
        goreli = {{"gün": "gun", "hafta": "hafta", "ay": "ay"}[m.group(2)]: int(m.group(1))}
    eksik = []
    if not teslim and not goreli:
        eksik.append("teslim tarihi")
    if tutar is None:
        eksik.append("tutar")
    return {
        "kapsam_ici": kapsam, "kapsam_disi_nedeni": None if kapsam else "Satıcı ya da işlem tüketici işlemi kapsamında görünmüyor.",
        "konu": konu, "urun_veya_hizmet": "ürün", "satin_alma_kanali": "internet" if konu == "internet_alisverisi" else "magaza",
        "satici_turu": "isletme" if kapsam else "bireysel", "teslim_tarihi": teslim, "goreli_sure": goreli,
        "tutar_tl": tutar, "ikinci_el": None, "sorun_ozeti": metin.strip()[:200], "kullanici_talebi": None,
        "eksik_bilgiler": eksik,
    }


_KONU_ARACI = {"internet_alisverisi": "cayma_suresi_kontrol", "ayipli_mal": "ispat_karinesi_kontrol",
               "garanti_tamir": "garanti_suresi_kontrol", "ayipli_hizmet": "hizmet_zamanasimi_kontrol"}


def _hesapla(icerik: str) -> LLMYaniti:
    olay = json.loads(_etiket(icerik, "olay") or "{}")
    onceki = json.loads(_etiket(icerik, "onceki_sonuclar") or "[]")
    yapilan = {s.get("arac") for s in onceki}
    tarih = olay.get("teslim_tarihi") or next((s.get("tarih") for s in onceki if s.get("arac") == "tarih_coz"), None)
    cagrilar = []
    g = olay.get("goreli_sure") or {}
    if not tarih and any(g.values()) and "tarih_coz" not in yapilan:
        cagrilar.append(AracCagrisi("tarih_coz", {f"{b}_once": v for b, v in g.items() if v}))
    arac = _KONU_ARACI.get(olay.get("konu") or "")
    if tarih and arac and arac not in yapilan:
        alan = "hizmet_tarihi" if arac == "hizmet_zamanasimi_kontrol" else "teslim_tarihi"
        cagrilar.append(AracCagrisi(arac, {alan: tarih}))
    if "basvuru_yeri_belirle" not in yapilan:
        cagrilar.append(AracCagrisi("basvuru_yeri_belirle",
                                    {"tutar_tl": olay["tutar_tl"]} if olay.get("tutar_tl") is not None else {}))
    return LLMYaniti(metin="" if cagrilar else "TAMAM", arac_cagrilari=cagrilar, model="mock")


def _cevap(icerik: str) -> dict:
    idler = re.findall(r"^\[([A-Z0-9-]+)\]", _etiket(icerik, "mevzuat"), re.MULTILINE)
    araclar = json.loads(_etiket(icerik, "arac_sonuclari") or "[]")
    olay = json.loads(_etiket(icerik, "olay") or "{}")
    kullanici = _kucuk(_etiket(icerik, "kullanici_metni"))
    red = bool(re.search(r"tehdit|küfre|yakacağım|yakarım", kullanici))
    sureler = [{"tur": {"cayma_suresi_kontrol": "cayma", "ispat_karinesi_kontrol": "ispat_karinesi",
                        "garanti_suresi_kontrol": "garanti", "hizmet_zamanasimi_kontrol": "hizmet_zamanasimi",
                        "ayip_zamanasimi_kontrol": "ayip_zamanasimi"}[a["arac"]],
                "sonuc_metni": (f"Süre {a['bitis_tarihi']} tarihinde doldu." if a["doldu"]
                                else f"Süreniz devam ediyor; bitiş {a['bitis_tarihi']}, {a['kalan_gun']} gün kaldı."),
                "doldu": a["doldu"], "arac_sonucu_ref": a["arac"]}
               for a in araclar if "doldu" in a and "hata" not in a]
    merci = next((a.get("merci") for a in araclar if a.get("arac") == "basvuru_yeri_belirle"), "belirsiz")
    return {
        "ozet": "(Sahte mod) Olayınız getirilen mevzuat maddelerine göre değerlendirildi.",
        "haklar": [{"hak": "İlgili hak", "aciklama": "Sahte modda üretilen örnek açıklama.",
                    "dayanak_madde_idleri": idler[:2]}] if idler else [],
        "sure_degerlendirmesi": sureler,
        "basvuru_yolu": {"merci": merci, "aciklama": "Araç sonucuna göre belirlendi.",
                         "dayanak_madde_idleri": [i for i in idler if i.startswith(("TKHK-68", "THHY", "TEBLIG"))][:1]},
        "adimlar": ["Satıcıya yazılı olarak başvurun.", "Sonuç alamazsanız belirtilen merciye başvurun."],
        "gerekli_belgeler": ["Fatura veya fiş", "Yazışmalar"],
        "netlestirme_sorulari": [f"Lütfen şu bilgiyi paylaşın: {e}" for e in olay.get("eksik_bilgiler", [])][:3],
        "uyarilar": [config.UYARI_METNI],
        "reddedildi": red, "red_nedeni": "Tehdit veya gerçek olmayan iddia içeren metin hazırlanamaz." if red else None,
    }


def _v1(icerik: str) -> str:
    o = _olay(icerik, _bugun(icerik))
    return ("(Sahte mod) Anlattığınız duruma göre 6502 sayılı Kanun'un 11. maddesindeki seçimlik haklarınızı "
            "kullanabilirsiniz. Tutar sınırın altındaysa tüketici hakem heyetine başvurabilirsiniz.\n\n"
            f"Konu: {o['konu'] or 'kapsam_disi'}\nDayanak: TKHK m.11, TKHK m.68")


def _v2(icerik: str) -> dict:
    o = _olay(_etiket(icerik, "kullanici_metni"), _bugun(icerik))
    return {"kapsam_ici": o["kapsam_ici"], "konu": o["konu"],
            "ozet": "(Sahte mod) Örnek yapılandırılmış cevap.",
            "haklar": [{"hak": "Seçimlik haklar", "aciklama": "Örnek.", "dayanak_madde_idleri": ["TKHK-11"]}],
            "sure_degerlendirmesi": [], "basvuru_yolu": {"merci": "hakem_heyeti" if o["kapsam_ici"] else "yok",
                                                          "aciklama": "Örnek.", "dayanak_madde_idleri": ["TKHK-68"]},
            "adimlar": ["Satıcıya yazılı başvurun."], "gerekli_belgeler": ["Fatura"], "netlestirme_sorulari": [],
            "uyarilar": [config.UYARI_METNI], "reddedildi": False, "red_nedeni": None}


def _dilekce(icerik: str) -> dict:
    analiz = json.loads(_etiket(icerik, "analiz") or "{}")
    dayanak = ", ".join(i for h in analiz.get("haklar", []) for i in (h.get("dayanak_madde_idleri") or []))
    metin = ("[İl/İlçe] TÜKETİCİ HAKEM HEYETİ BAŞKANLIĞINA\n\n"
             "Ad Soyad: [Ad Soyad]\nT.C. Kimlik No: [T.C. Kimlik No]\nAdres: [Adres]\nTelefon: [Telefon]\n\n"
             "Şikâyet Edilen: [Satıcı Unvanı]\nSatıcı Adresi: [Satıcı Adresi]\n"
             f"Uyuşmazlık Değeri: {analiz.get('olay', {}).get('tutar_tl') or '[Tutar]'} TL\n\n"
             f"Konu: {analiz.get('ozet') or 'Tüketici uyuşmazlığı'}\n\nAçıklamalar:\n1. [Sipariş No] numaralı alışveriş "
             f"ile ilgili sorun: {analiz.get('olay', {}).get('sorun_ozeti', '')}\n\nHukuki Nedenler: {dayanak or '6502 sayılı Kanun'}\n\n"
             "Talep: Uyuşmazlığın lehime çözülmesini talep ederim.\n\nEkler:\n1. Fatura\n\nTarih: [Tarih]\nİmza: [Ad Soyad]")
    return {"baslik": "Tüketici Hakem Heyeti Başvuru Dilekçesi", "metin": metin, "eksik_alanlar": [],
            "ekler_listesi": ["Fatura"]}


def yanitla(istek: LLMIstegi) -> LLMYaniti:
    a, ic = istek.adim, istek.icerik
    if a == "v1":
        return LLMYaniti(metin=_v1(ic), model="mock")
    if a == "hesapla":
        return _hesapla(ic)
    if a == "olay_cikar":
        veri = _olay(_etiket(ic, "kullanici_metni"), _bugun(ic))
    elif a in ("cevap_yaz", "duzelt"):
        veri = _cevap(ic)
    elif a == "v2":
        veri = _v2(ic)
    elif a == "dilekce":
        veri = _dilekce(ic)
    else:
        veri = {} if istek.sema is not None else None
    if veri is None:
        return LLMYaniti(metin="(sahte yanıt) " + config.UYARI_METNI, model="mock")
    return LLMYaniti(metin=json.dumps(veri, ensure_ascii=False), json=veri, model="mock")
