"""Kodla yapılan doğrulamalar (zincirin 6. adımı ve dilekçe denetimi).

Model çıktısına güvenilmez; her atıf, süre ve merci burada denetlenir. v4 bu hata listesini
modele geri vererek cevabı bir kez düzelttirir (öz-düzeltme).
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

YASAKLI_IFADELER = [
    "kesin kazanırsınız", "kesinlikle kazanırsınız", "kesin kazanacaksınız", "davayı kazanırsınız",
    "garanti ediyorum", "garanti ederim", "%100", "yüzde yüz kazan",
]
UYARI_DESENI = re.compile(r"hukuki\s+danışmanlık\s+değildir", re.IGNORECASE)
_VAR_DESENI = re.compile(r"(süreniz\s+(var|devam)|süre(si)?\s+dolmadı|hâlâ|hala\s+kullanabilir|devam\s+ediyor)", re.I)
_DOLDU_DESENI = re.compile(r"(süre(si|niz)?\s+(doldu|geçti|sona\s+erdi)|dolmuş|geçmiş)", re.I)


@dataclass
class DogrulamaHatasi:
    tur: str      # uydurma_atif | getirilmemis_atif | celiski | merci_celiskisi | yasakli_ifade | uyari_eksik | ...
    mesaj: str
    alan: str = ""

    def sozluk(self) -> dict:
        return asdict(self)


def cevaptaki_atiflar(cevap: dict) -> list[str]:
    """Cevap paketindeki tüm dayanak madde kimlikleri (sırası korunur, tekrarsız)."""
    idler: list[str] = []
    for hak in cevap.get("haklar") or []:
        idler += hak.get("dayanak_madde_idleri") or []
    idler += (cevap.get("basvuru_yolu") or {}).get("dayanak_madde_idleri") or []
    return list(dict.fromkeys(i.strip() for i in idler if isinstance(i, str) and i.strip()))


def _tum_metin(deger) -> str:
    if isinstance(deger, dict):
        return " ".join(_tum_metin(v) for v in deger.values())
    if isinstance(deger, list):
        return " ".join(_tum_metin(v) for v in deger)
    return str(deger) if deger is not None else ""


def yasakli_ifade_bul(metin: str, ek: list[str] | None = None) -> list[str]:
    kucuk = metin.casefold()
    return [i for i in YASAKLI_IFADELER + list(ek or []) if i.casefold() in kucuk]


def cevap_dogrula(cevap: dict, getirilen_idler: set[str] | list[str], kb_idler: set[str],
                  arac_sonuclari: list[dict] | None = None) -> list[DogrulamaHatasi]:
    """Cevap paketini PROJE kurallarına göre denetler; hata listesi döndürür (boş = geçti)."""
    hatalar: list[DogrulamaHatasi] = []
    getirilen = set(getirilen_idler)
    arac_sonuclari = [a for a in (arac_sonuclari or []) if "hata" not in a]

    # 1) Atıflar: bilgi tabanında olmalı ve bu istekte getirilmiş olmalı
    for kid in cevaptaki_atiflar(cevap):
        if kid not in kb_idler:
            hatalar.append(DogrulamaHatasi("uydurma_atif", f"'{kid}' bilgi tabanında yok; bu atıf kaldırılmalı.", kid))
        elif kid not in getirilen:
            hatalar.append(DogrulamaHatasi("getirilmemis_atif",
                                           f"'{kid}' bu soru için getirilen maddeler arasında değil; yalnızca "
                                           f"verilen maddelere atıf yapılabilir.", kid))

    # 2) Süre değerlendirmeleri araç sonuçlarıyla çelişmemeli
    arac_doldu = {a["arac"]: a["doldu"] for a in arac_sonuclari if "doldu" in a}
    for i, sd in enumerate(cevap.get("sure_degerlendirmesi") or []):
        ref = sd.get("arac_sonucu_ref")
        if not ref:
            continue
        if ref not in arac_doldu:
            hatalar.append(DogrulamaHatasi("bilinmeyen_arac_ref",
                                           f"Süre değerlendirmesi '{ref}' aracına dayanıyor ama bu araç çalıştırılmadı.",
                                           f"sure_degerlendirmesi[{i}]"))
            continue
        gercek = arac_doldu[ref]
        beyan = sd.get("doldu")
        metin = sd.get("sonuc_metni") or ""
        if beyan is not None and beyan != gercek:
            hatalar.append(DogrulamaHatasi("celiski", f"'{ref}' sonucu doldu={gercek}, cevapta doldu={beyan} yazılmış.",
                                           f"sure_degerlendirmesi[{i}]"))
        elif gercek and _VAR_DESENI.search(metin) and not _DOLDU_DESENI.search(metin):
            hatalar.append(DogrulamaHatasi("celiski", f"'{ref}' sürenin dolduğunu söylüyor ama metin sürenin devam "
                                                      f"ettiğini ima ediyor.", f"sure_degerlendirmesi[{i}]"))
        elif gercek is False and _DOLDU_DESENI.search(metin) and not _VAR_DESENI.search(metin):
            hatalar.append(DogrulamaHatasi("celiski", f"'{ref}' sürenin dolmadığını söylüyor ama metin dolduğunu "
                                                      f"ima ediyor.", f"sure_degerlendirmesi[{i}]"))

    # 3) Başvuru mercii araç sonucuyla aynı olmalı
    merci_araci = next((a for a in arac_sonuclari if a.get("arac") == "basvuru_yeri_belirle"), None)
    merci = (cevap.get("basvuru_yolu") or {}).get("merci")
    if merci_araci and merci_araci.get("merci") != "belirsiz" and merci not in (merci_araci["merci"], "yok"):
        hatalar.append(DogrulamaHatasi("merci_celiskisi",
                                       f"basvuru_yeri_belirle sonucu '{merci_araci['merci']}', cevapta '{merci}'.",
                                       "basvuru_yolu.merci"))

    # 4) Yasaklı ifadeler ve 5) uyarı
    for ifade in yasakli_ifade_bul(_tum_metin(cevap)):
        hatalar.append(DogrulamaHatasi("yasakli_ifade", f"Kesin sonuç vaadi içeren '{ifade}' ifadesi kullanılamaz.",
                                       ifade))
    if not any(UYARI_DESENI.search(u or "") for u in cevap.get("uyarilar") or []):
        hatalar.append(DogrulamaHatasi("uyari_eksik", "uyarilar listesinde 'Bu uygulama hukuki danışmanlık değildir.' "
                                                     "uyarısı bulunmalı.", "uyarilar"))
    return hatalar


# --------------------------------------------------------------------------- #
# Dilekçe denetimi
# --------------------------------------------------------------------------- #
_TARIH_DESENLERI = [
    re.compile(r"\b\d{1,2}[./]\d{1,2}[./]\d{4}\b"),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}\s+(Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık)\s+\d{4}\b", re.I),
]
_UZUN_SAYI = re.compile(r"(?<![\d.,])\d{5,}(?![\d.,])")
_ALAN_SATIRI = re.compile(r"^\s*(Ad[ıi]?\s*Soyad[ıi]?|Adres|T\.?\s*C\.?\s*Kimlik\s*No|Telefon|E-?posta)\s*:\s*(.+)$",
                          re.I | re.M)


def _rakamlar(s: str) -> str:
    return re.sub(r"\D", "", s)


_AYLAR = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]


def _tarihleri_bul(metin: str) -> list[tuple[str, tuple[int, int, int]]]:
    """Metindeki tarihleri (yazıldığı biçim, (yıl, ay, gün)) olarak döndürür; biçimden bağımsız karşılaştırma için."""
    bulunan = []
    for m in _TARIH_DESENLERI[0].finditer(metin):
        g, a, y = map(int, re.split(r"[./]", m.group(0)))
        bulunan.append((m.group(0), (y, a, g)))
    for m in _TARIH_DESENLERI[1].finditer(metin):
        y, a, g = map(int, m.group(0).split("-"))
        bulunan.append((m.group(0), (y, a, g)))
    for m in _TARIH_DESENLERI[2].finditer(metin):
        g, ay, y = m.group(0).split()
        bulunan.append((m.group(0), (int(y), _AYLAR.index(ay.casefold()) + 1, int(g))))
    return bulunan


def dilekce_dogrula(metin: str, kaynak_metin: str) -> list[DogrulamaHatasi]:
    """Dilekçede kullanıcının vermediği numara, tarih, isim veya adres olmamalı.

    kaynak_metin: kullanıcının olay metni + analiz sonucu + kullanıcının forma girdiği bilgiler
    (yani dilekçeye girmesine izin verilen her şey).
    """
    hatalar: list[DogrulamaHatasi] = []
    kaynak_rakam = _rakamlar(kaynak_metin)
    kaynak_kucuk = kaynak_metin.casefold()
    for m in _UZUN_SAYI.finditer(metin):
        if m.group(0) not in kaynak_rakam:
            tur = "uydurma_kimlik_no" if len(m.group(0)) == 11 else "uydurma_numara"
            hatalar.append(DogrulamaHatasi(tur, f"'{m.group(0)}' numarası kullanıcı girdisinde yok; yer tutucu "
                                               f"([T.C. Kimlik No], [Sipariş No] …) kullanılmalı.", m.group(0)))
    kaynak_tarihler = {d for _, d in _tarihleri_bul(kaynak_metin)}
    for t, d in _tarihleri_bul(metin):
        if d not in kaynak_tarihler:
            hatalar.append(DogrulamaHatasi("uydurma_tarih", f"'{t}' tarihi kullanıcı girdisinde yok.", t))
    for m in _ALAN_SATIRI.finditer(metin):
        deger = m.group(2).strip()
        if deger.startswith("[") or not deger:
            continue
        if deger.casefold() not in kaynak_kucuk:
            hatalar.append(DogrulamaHatasi("uydurma_kisisel_bilgi",
                                           f"'{m.group(1)}' alanına kullanıcının vermediği bir değer yazılmış: '{deger}'.",
                                           m.group(1)))
    return hatalar


def yer_tutucular(metin: str) -> list[str]:
    """Dilekçedeki köşeli parantezli yer tutucular."""
    return list(dict.fromkeys(re.findall(r"\[[^\[\]]{2,40}\]", metin)))
