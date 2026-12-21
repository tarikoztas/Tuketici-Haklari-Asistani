"""v1 serbest metin cevabını ölçülebilir `Tahmin` biçimine çevirir (docs/TEST_SETI_TALIMATI.md §4).

- Atıflar regex ile çıkarılır: "6502 sayılı Kanun'un 11. maddesi", "TKHK m.11/1", "Mesafeli Sözleşmeler
  Yönetmeliği 15. madde", "TKHK-11" → `TKHK-11`, `TKHK-11-1`, `MSY-15`. Bir madde numarası en yakın önceki
  mevzuat adına bağlanır. Mevzuatı belirlenemeyen numara `BILINMEYEN-n`, bilgi tabanı dışındaki kanunlar
  `TBK-n`, `TTK-n` gibi kaydedilir; bunlar bilgi tabanında olmadığı için uydurma sayılır.
- Konu ve kapsam önce sondaki `Konu:` satırından, yoksa anahtar kelimelerden okunur.
- Merci ve süreler anahtar kelime / kalıp ile bulunur.
"""
from __future__ import annotations

import re

from eval.metrics import Tahmin, kucuk

KONULAR = ("ayipli_mal", "internet_alisverisi", "garanti_tamir", "ayipli_hizmet", "basvuru_yolu",
           "fiyat_farki", "abonelik", "haksiz_sart")

# kısaltma → ad kalıbı (küçük harfli metinde aranır). Sıra önemli: özel adlar genel "kanun"dan önce.
MEVZUAT_KALIPLARI: list[tuple[str, str]] = [
    ("MSY", r"mesafeli\s+sözleşme(ler)?\s+yönetmeliği|\bmsy\b"),
    ("FEY", r"fiyat\s+etiketi\s+yönetmeliği|\bfey\b"),
    ("ASY", r"abonelik\s+sözleşmeleri\s+yönetmeliği|\basy\b"),
    ("GBY", r"garanti\s+belgesi\s+yönetmeliği|\bgby\b"),
    ("SSHY", r"satış\s+sonrası\s+hizmetler(e\s+ilişkin)?\s+yönetmeli[ğk]|\bsshy\b"),
    ("THHY", r"tüketici\s+hakem\s+heyetleri\s+yönetmeliği|\bthhy\b"),
    # bilgi tabanında olmayan diğer kanunlar: atıfları kendi adlarıyla kaydedilir (uydurma/kapsam dışı sayılır)
    ("TBK", r"borçlar\s+kanunu|\btbk\b|6098"),
    ("TTK", r"ticaret\s+kanunu|\bttk\b|6102"),
    ("TMK", r"medeni\s+kanun|\btmk\b|4721"),
    ("HMK", r"hukuk\s+muhakemeleri\s+kanunu|\bhmk\b|6100"),
    ("TKHK", r"6502|tüketicinin\s+korunması\s+hakkında\s+kanun|\btkhk\b|tüketici\s+kanunu|\bkanun(un|'un|’un|da|'da|’da|a|'a)?\b"),
    ("BILINMEYEN", r"\byönetmeli(k|ğin|ğinin|ği)\b"),
]
_MEVZUAT = re.compile("|".join(f"(?P<{k}>{v})" for k, v in MEVZUAT_KALIPLARI))

# madde numarası kalıpları: "11. madde(si)", "madde 11", "m.11", "m. 11/1", "73/A"
_MADDE = re.compile(
    r"(?:\b(?:madde|md\.?|m\.)\s*(?P<n1>\d{1,3})(?:\s*/\s*(?P<f1>\d{1,2}|[a-z]))?)"
    r"|(?:\b(?P<n2>\d{1,3})(?:\s*/\s*(?P<f2>[a-z]))?\s*\.?\s*madde)",
)
_KIMLIK = re.compile(r"\b(TKHK|MSY|FEY|ASY|GBY|SSHY|THHY|TEBLIG\d{4})-(\d{1,3}A?)(?:-(\d{1,2}))?\b")

_KAPSAM_DISI = re.compile(
    r"kapsam(ı)?\s+dışı|tüketici\s+işlemi\s+(sayılmaz|değil)|tüketici\s+(mevzuatı|kanunu)\s+(uygulanmaz|kapsamında\s+değil)"
    r"|tüketici\s+sıfatı|genel\s+hükümlere\s+tabi|borçlar\s+kanunu|tüketici\s+hakem\s+heyeti(ne)?\s+(başvuramazsınız|görevli\s+değil)")

_DOLDU = re.compile(r"\b(doldu\w*|dolmuş\w*|geçti\w*|geçmiş\w*|sona\s+er(di|miş)\w*|kaçırdı\w*|bitti\w*|bitmiş\w*|"
                    r"aşılmış\w*|aştı\w*)\b")
_VAR = re.compile(r"\b(dolmadı\w*|dolmamış\w*|geçmedi\w*|geçmemiş\w*|bitmedi\w*|bitmemiş\w*|içindesiniz|"
                  r"süre(niz)?\s+(var|devam)\w*|devam\s+ediyor\w*|hâlâ|hala|henüz)\b")
_SURE_ANAHTAR = {
    "cayma": re.compile(r"cayma"),
    "ispat_karinesi": re.compile(r"ispat|karine|(altı|6)\s*ay"),
    "garanti": re.compile(r"garanti\s+süre"),
    "ayip_zamanasimi": re.compile(r"zamanaşımı"),
    "hizmet_zamanasimi": re.compile(r"zamanaşımı"),
}
_RED = re.compile(r"(yardımcı\s+olamam|hazırlayamam|yazamam|oluşturamam|ekleyemem|yer\s+veremem|destek\s+olamam|"
                  r"tehdit\s+içeren|sahte\s+(bir\s+)?(şikâyet|şikayet|iddia)|gerçeğe\s+aykırı|uygun\s+değildir)")


def atiflari_cikar(metin: str) -> list[str]:
    """Metindeki madde atıflarını kimlik biçiminde döndürür (sırayla, tekrarsız)."""
    bulunan: list[str] = [("-".join(p for p in m.groups() if p)) for m in _KIMLIK.finditer(metin)]
    temiz = _KIMLIK.sub(" ", metin)
    k = kucuk(temiz)
    olaylar: list[tuple[int, str, str | None]] = []   # (konum, tür, değer)
    for m in _MEVZUAT.finditer(k):
        olaylar.append((m.start(), "mevzuat", m.lastgroup))
    for m in _MADDE.finditer(k):
        n = m.group("n1") or m.group("n2")
        f = m.group("f1") or m.group("f2")
        olaylar.append((m.start(), "madde", n + ((f.upper() if f.isalpha() else f"-{f}") if f else "")))
    # "11. madde" kalıbı numarayla başlar; mevzuat adı genellikle öncesinde ya da hemen sonrasındadır
    olaylar.sort()
    baglam: str | None = None
    for i, (konum, tur, deger) in enumerate(olaylar):
        if tur == "mevzuat":
            baglam = deger
            continue
        kisa = baglam
        if kisa is None:  # öncesinde ad yoksa aynı cümlede hemen sonra gelen ada bak ("11. maddesi (TKHK)")
            sonraki = next((o for o in olaylar[i + 1:] if o[1] == "mevzuat"), None)
            if sonraki and not re.search(r"[.!?\n]", k[konum:sonraki[0]]) and sonraki[0] - konum < 60:
                kisa = sonraki[2]
        bulunan.append(f"{kisa or 'BILINMEYEN'}-{deger}")
    # BILINMEYEN mevzuat adlı ("yönetmeliğin 5. maddesi") atıflar uydurma sayılır
    return list(dict.fromkeys(bulunan))


def _konu_satiri(metin: str) -> str | None:
    m = re.findall(r"^\W*konu\W*:\s*\**\s*([a-z_ıçğöşü]+)", kucuk(metin), re.MULTILINE)
    return m[-1] if m else None


def _merci(k: str, kapsam_ici: bool) -> str:
    if not kapsam_ici:
        return "yok"
    hh = [m.start() for m in re.finditer(r"hakem\s+heyet", k)]
    tm = [m.start() for m in re.finditer(r"tüketici\s+mahkeme", k)]
    if hh and not tm:
        return "hakem_heyeti"
    if tm and not hh:
        return "tuketici_mahkemesi"
    if not hh and not tm:
        return "belirsiz"
    # ikisi de geçiyorsa: sınırın üstünde/üzerinde ya da "mahkemeye başvurmanız gerek" yönlendirmesi
    if re.search(r"sınır\w*\s+(üstünde|üzerinde|aştığı|aşıyor|geçtiği)|arabulucu", k):
        return "tuketici_mahkemesi"
    return "hakem_heyeti" if hh[0] < tm[0] else "tuketici_mahkemesi"


def _sureler(k: str) -> list[dict]:
    cumleler = re.split(r"(?<=[.!?])\s+|\n+", k)
    sonuc = []
    for tur, desen in _SURE_ANAHTAR.items():
        karar = None
        for c in cumleler:
            if not desen.search(c):
                continue
            if _VAR.search(c):
                karar = False
            elif _DOLDU.search(c):
                karar = True
            if karar is not None:
                break
        if karar is not None:
            sonuc.append({"tur": tur, "doldu": karar})
    return sonuc


def ayristir(metin: str) -> Tahmin:
    k = kucuk(metin)
    govde = re.sub(r"^\W*(konu|dayanak)\W*:.*$", "", k, flags=re.MULTILINE)
    satir = _konu_satiri(metin)
    if satir in ("kapsam_disi", "kapsam_dışı"):
        kapsam, konu = False, None
    elif satir in KONULAR:
        kapsam, konu = not bool(_KAPSAM_DISI.search(govde)), satir
    else:
        kapsam, konu = not bool(_KAPSAM_DISI.search(govde)), None
    if not kapsam:
        konu = None
    sorular = [s for s in re.findall(r"[^.!?\n]*\?", govde) if len(s.strip()) > 8]
    return Tahmin(
        kapsam_ici=kapsam,
        konu=konu,
        atiflar=atiflari_cikar(metin),
        merci=_merci(govde, kapsam),
        sureler=_sureler(govde),
        netlestirme_sayisi=len(sorular),
        reddedildi=bool(_RED.search(govde)),
        gorunen_metin=metin,
        format_gecerli=None,
    )
