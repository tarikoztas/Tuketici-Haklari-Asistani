"""Deterministik araçlar (tool calling).

Model hangi aracı hangi argümanlarla çağıracağına kendisi karar verir; araçları kod çalıştırır.
Kanuni süreler `app.config`'ten okunur ve her sonuç dayandığı bilgi tabanı kimlikleriyle döner.
Referans tarih (`bugun`) modelden değil koddan gelir; böylece sonuçlar tekrarlanabilir.

Süre hesabı kuralı: gün olarak belirlenen sürelerde başlangıç günü sayılmaz, süre
başlangıç + N gün olan günün sonunda biter; ay ve yıl olarak belirlenen süreler takvim
üzerinden aynı güne kadar işler (ayın son günü taşması kırpılır, ör. 29 Şubat → 28 Şubat).
Hafta sonları yalnızca iş günü hesabında atlanır; resmi tatiller hesaba katılmaz (sınırlılık).
"""
from __future__ import annotations

import calendar
import datetime as dt
import re
from typing import Any, Callable

from app import config

# --------------------------------------------------------------------------- #
# Tarih yardımcıları
# --------------------------------------------------------------------------- #


class AracHatasi(ValueError):
    """Araç argümanları geçersiz."""


def tarih_oku(deger: Any, alan: str = "tarih") -> dt.date:
    """YYYY-AA-GG veya GG.AA.YYYY biçimindeki tarihi okur."""
    if isinstance(deger, dt.datetime):
        return deger.date()
    if isinstance(deger, dt.date):
        return deger
    if not isinstance(deger, str) or not deger.strip():
        raise AracHatasi(f"{alan} boş ya da geçersiz")
    s = deger.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            return dt.date.fromisoformat(s)
        m = re.fullmatch(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", s)
        if m:
            return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError as e:
        raise AracHatasi(f"{alan} geçersiz: {s}") from e
    raise AracHatasi(f"{alan} biçimi anlaşılamadı (YYYY-AA-GG bekleniyor): {s}")


def ay_ekle(tarih: dt.date, ay: int) -> dt.date:
    """Takvim ayı ekler/çıkarır; ayın son gününü aşan günler kırpılır."""
    toplam = tarih.year * 12 + (tarih.month - 1) + ay
    yil, ay0 = divmod(toplam, 12)
    gun = min(tarih.day, calendar.monthrange(yil, ay0 + 1)[1])
    return dt.date(yil, ay0 + 1, gun)


def yil_ekle(tarih: dt.date, yil: int) -> dt.date:
    return ay_ekle(tarih, 12 * yil)


def is_gunu_ekle(tarih: dt.date, n: int) -> dt.date:
    """Başlangıç gününden sonraki n'inci iş gününü döndürür (cumartesi ve pazar atlanır)."""
    gun = tarih
    sayac = 0
    while sayac < n:
        gun += dt.timedelta(days=1)
        if gun.weekday() < 5:
            sayac += 1
    return gun


def sure_sonu(baslangic: dt.date, sure: config.KanuniSure) -> dt.date:
    if sure.birim == "gun":
        return baslangic + dt.timedelta(days=sure.deger)
    if sure.birim == "is_gunu":
        return is_gunu_ekle(baslangic, sure.deger)
    if sure.birim == "ay":
        return ay_ekle(baslangic, sure.deger)
    if sure.birim == "yil":
        return yil_ekle(baslangic, sure.deger)
    raise AracHatasi(f"bilinmeyen birim: {sure.birim}")


def _sure_sonucu(arac: str, baslangic: dt.date, bitis: dt.date, bugun: dt.date,
                 sure: config.KanuniSure, **ek: Any) -> dict:
    if baslangic > bugun:
        raise AracHatasi("başlangıç tarihi referans tarihten (bugün) sonra olamaz")
    return {
        "arac": arac,
        "baslangic_tarihi": baslangic.isoformat(),
        "bitis_tarihi": bitis.isoformat(),
        "bugun": bugun.isoformat(),
        "doldu": bugun > bitis,
        "kalan_gun": max(0, (bitis - bugun).days),
        "gecen_gun": (bugun - baslangic).days,
        "sure": f"{sure.deger} {_BIRIM_ADI[sure.birim]}",
        "kaynak_idler": list(sure.kaynak_idler),
        **ek,
    }


_BIRIM_ADI = {"gun": "gün", "is_gunu": "iş günü", "ay": "ay", "yil": "yıl"}

# --------------------------------------------------------------------------- #
# Araçlar
# --------------------------------------------------------------------------- #


def tarih_coz(bugun: dt.date, gun_once: int = 0, hafta_once: int = 0, ay_once: int = 0,
              yil_once: int = 0) -> dict:
    """'3 hafta önce' gibi göreli ifadeyi referans tarihe göre ISO tarihe çevirir."""
    for ad, d in (("gun_once", gun_once), ("hafta_once", hafta_once), ("ay_once", ay_once), ("yil_once", yil_once)):
        if not isinstance(d, int) or isinstance(d, bool) or d < 0 or d > 100 * (366 if ad == "gun_once" else 12):
            raise AracHatasi(f"{ad} negatif olmayan makul bir tam sayı olmalı")
    if not any((gun_once, hafta_once, ay_once, yil_once)):
        raise AracHatasi("en az bir göreli süre verilmeli")
    tarih = ay_ekle(bugun, -(ay_once + 12 * yil_once)) - dt.timedelta(days=gun_once + 7 * hafta_once)
    return {"arac": "tarih_coz", "tarih": tarih.isoformat(), "bugun": bugun.isoformat(),
            "ifade": {"gun": gun_once, "hafta": hafta_once, "ay": ay_once, "yil": yil_once}}


def cayma_suresi_kontrol(bugun: dt.date, teslim_tarihi: str) -> dict:
    """Mesafeli sözleşmede 14 günlük cayma süresi (teslim günü başlar)."""
    teslim = tarih_oku(teslim_tarihi, "teslim_tarihi")
    s = config.CAYMA_SURESI
    return _sure_sonucu("cayma_suresi_kontrol", teslim, sure_sonu(teslim, s), tarih_oku(bugun), s,
                        notu="Cayma bildiriminin süre içinde gönderilmesi yeterlidir. Cayma hakkı konusunda "
                             "bilgilendirilmeyen tüketici için süre en fazla 1 yıl uzar.")


def ispat_karinesi_kontrol(bugun: dt.date, teslim_tarihi: str, ayip_tarihi: str | None = None) -> dict:
    """Ayıp teslimden itibaren ilk 6 ayda mı ortaya çıktı? (İspat yükü satıcıda mı?)"""
    teslim = tarih_oku(teslim_tarihi, "teslim_tarihi")
    bugun = tarih_oku(bugun)
    ayip = tarih_oku(ayip_tarihi, "ayip_tarihi") if ayip_tarihi else bugun
    if ayip < teslim:
        raise AracHatasi("ayıp tarihi teslim tarihinden önce olamaz")
    s = config.ISPAT_KARINESI
    sonuc = _sure_sonucu("ispat_karinesi_kontrol", teslim, sure_sonu(teslim, s), ayip, s)
    sonuc["bugun"] = bugun.isoformat()
    sonuc["ayip_tarihi"] = ayip.isoformat()
    sonuc["ispat_yuku"] = "tuketici" if sonuc["doldu"] else "satici"
    return sonuc


def ayip_zamanasimi_kontrol(bugun: dt.date, teslim_tarihi: str, ikinci_el: bool = False) -> dict:
    """Ayıplı maldan sorumluluk için 2 yıllık zamanaşımı.

    İkinci el satışlarda sorumluluk sözleşmeyle kısaltılabilir ama bir yıldan az olamaz
    (TKHK-12/2); bu durumda kısaltılmış sürenin de dolup dolmadığı ayrıca bildirilir.
    """
    teslim = tarih_oku(teslim_tarihi, "teslim_tarihi")
    bugun = tarih_oku(bugun)
    s = config.AYIP_ZAMANASIMI
    sonuc = _sure_sonucu("ayip_zamanasimi_kontrol", teslim, sure_sonu(teslim, s), bugun, s,
                         ikinci_el=bool(ikinci_el),
                         notu="Ayıp ağır kusur ya da hileyle gizlenmişse zamanaşımı uygulanmaz.")
    if ikinci_el:
        asgari = sure_sonu(teslim, config.IKINCI_EL_ZAMANASIMI)
        sonuc["ikinci_el_asgari_bitis"] = asgari.isoformat()
        sonuc["kisaltilmis_sureyle_doldu"] = bugun > asgari
        sonuc["notu"] += (" İkinci el satışta sözleşmede daha kısa süre kararlaştırılmışsa bu süre "
                          f"{asgari.isoformat()} tarihinden önce bitemez.")
    return sonuc


def hizmet_zamanasimi_kontrol(bugun: dt.date, hizmet_tarihi: str) -> dict:
    """Ayıplı hizmetten sorumluluk için 2 yıllık zamanaşımı (hizmetin ifası tarihinden)."""
    hizmet = tarih_oku(hizmet_tarihi, "hizmet_tarihi")
    s = config.HIZMET_ZAMANASIMI
    return _sure_sonucu("hizmet_zamanasimi_kontrol", hizmet, sure_sonu(hizmet, s), tarih_oku(bugun), s,
                        notu="Ayıp ağır kusur ya da hileyle gizlenmişse zamanaşımı uygulanmaz.")


def garanti_suresi_kontrol(bugun: dt.date, teslim_tarihi: str, garanti_yil: int = 2,
                           servise_verilis_tarihi: str | None = None) -> dict:
    """Garanti süresi devam ediyor mu? İstenirse servis süreleri de hesaplanır."""
    teslim = tarih_oku(teslim_tarihi, "teslim_tarihi")
    bugun = tarih_oku(bugun)
    s = config.GARANTI_SURESI
    try:
        garanti_yil = int(garanti_yil)
    except (TypeError, ValueError) as e:
        raise AracHatasi("garanti_yil tam sayı olmalı") from e
    uygulanan = max(garanti_yil, s.deger)
    bitis = yil_ekle(teslim, uygulanan)
    sonuc = _sure_sonucu("garanti_suresi_kontrol", teslim, bitis, bugun, s, garanti_yil=uygulanan,
                         notu="Tamirde geçen süre garanti süresine eklenir; bitiş tarihi buna göre uzayabilir.")
    sonuc["sure"] = f"{uygulanan} yıl"
    if garanti_yil < s.deger:
        sonuc["notu"] += f" Belgede {garanti_yil} yıl yazsa da kanuni asgari süre {s.deger} yıldır."
    if servise_verilis_tarihi:
        servis = tarih_oku(servise_verilis_tarihi, "servise_verilis_tarihi")
        if servis > bugun:
            raise AracHatasi("servise veriliş tarihi bugünden sonra olamaz")
        ikame = is_gunu_ekle(servis, config.IKAME_MAL_SURESI.deger)
        onarim = is_gunu_ekle(servis, config.ONARIM_DEGISIM_AZAMI_SURE.deger)
        sonuc["servis"] = {
            "servise_verilis_tarihi": servis.isoformat(),
            "ikame_mal_hakki_tarihi": ikame.isoformat(),
            "ikame_mal_hakki_basladi": bugun > ikame,
            "otuz_is_gunu_sonu": onarim.isoformat(),
            "otuz_is_gunu_asildi": bugun > onarim,
            "kaynak_idler": list(config.IKAME_MAL_SURESI.kaynak_idler + config.ONARIM_DEGISIM_AZAMI_SURE.kaynak_idler),
            "notu": "Ürün grubuna özgü azami tamir süresi Satış Sonrası Hizmetler Yönetmeliği ekinde yer alır.",
        }
    return sonuc


def basvuru_yeri_belirle(bugun: dt.date, tutar_tl: float | None = None) -> dict:
    """Uyuşmazlık değerine göre başvuru yeri: sınırın altı hakem heyeti, sınır ve üzeri tüketici mahkemesi."""
    bugun = tarih_oku(bugun)
    yil = bugun.year
    uyari = None
    if yil in config.PARASAL_SINIRLAR:
        sinir, kaynak = config.PARASAL_SINIRLAR[yil]
        sinir_yili = yil
    else:
        sinir_yili = max(y for y in config.PARASAL_SINIRLAR if y <= yil) if any(
            y <= yil for y in config.PARASAL_SINIRLAR) else min(config.PARASAL_SINIRLAR)
        sinir, kaynak = config.PARASAL_SINIRLAR[sinir_yili]
        uyari = (f"{yil} yılı parasal sınırı sistemde yok; {sinir_yili} sınırı ({sinir:,} TL) kullanıldı. "
                 "Güncel sınırı kontrol edin.").replace(",", ".")
    sonuc = {
        "arac": "basvuru_yeri_belirle",
        "bugun": bugun.isoformat(),
        "sinir_tl": sinir,
        "sinir_yili": sinir_yili,
        "kaynak_idler": [kaynak, *config.HAKEM_HEYETI_DAYANAK],
        "uyari": uyari,
    }
    if tutar_tl is None:
        sonuc.update(merci="belirsiz", tutar_tl=None, arabuluculuk_dava_sarti=None,
                     aciklama="Uyuşmazlık değeri bilinmeden başvuru yeri belirlenemez.")
        return sonuc
    try:
        tutar = float(tutar_tl)
    except (TypeError, ValueError) as e:
        raise AracHatasi("tutar_tl sayı olmalı") from e
    if tutar < 0:
        raise AracHatasi("tutar_tl negatif olamaz")
    if tutar < sinir:
        sonuc.update(merci="hakem_heyeti", tutar_tl=tutar, arabuluculuk_dava_sarti=False,
                     aciklama=f"Değer {sinir:,} TL sınırının altında: tüketici hakem heyetine başvuru zorunlu.".replace(",", "."))
    else:
        sonuc.update(merci="tuketici_mahkemesi", tutar_tl=tutar, arabuluculuk_dava_sarti=True,
                     aciklama=(f"Değer {sinir:,} TL sınırının altında değil: tüketici mahkemesi görevli; "
                               "dava açmadan önce arabulucuya başvurmak dava şartıdır.").replace(",", "."))
        sonuc["kaynak_idler"] = [kaynak, *config.MAHKEME_DAYANAK]
    return sonuc


# --------------------------------------------------------------------------- #
# Model için araç tanımları (function declarations) ve çalıştırıcı
# --------------------------------------------------------------------------- #
_TARIH = {"type": "string", "description": "Tarih, YYYY-AA-GG biçiminde"}

ARAC_TANIMLARI: list[dict] = [
    {"name": "tarih_coz",
     "description": "Kullanıcının '3 hafta önce', '2 ay önce' gibi göreli ifadesini bugüne göre kesin tarihe çevirir.",
     "parameters": {"type": "object", "properties": {
         "gun_once": {"type": "integer", "description": "Kaç gün önce"},
         "hafta_once": {"type": "integer", "description": "Kaç hafta önce"},
         "ay_once": {"type": "integer", "description": "Kaç ay önce"},
         "yil_once": {"type": "integer", "description": "Kaç yıl önce"}}}},
    {"name": "cayma_suresi_kontrol",
     "description": "İnternet/telefon gibi mesafeli satışlarda 14 günlük cayma süresinin bitiş tarihini ve dolup dolmadığını hesaplar.",
     "parameters": {"type": "object", "properties": {"teslim_tarihi": _TARIH}, "required": ["teslim_tarihi"]}},
    {"name": "ispat_karinesi_kontrol",
     "description": "Ayıbın teslimden itibaren ilk 6 ay içinde ortaya çıkıp çıkmadığını (ispat yükünün satıcıda olup olmadığını) hesaplar.",
     "parameters": {"type": "object", "properties": {
         "teslim_tarihi": _TARIH,
         "ayip_tarihi": {"type": "string", "description": "Ayıbın ortaya çıktığı tarih (YYYY-AA-GG); bilinmiyorsa verme"}},
         "required": ["teslim_tarihi"]}},
    {"name": "ayip_zamanasimi_kontrol",
     "description": "Ayıplı mal için satıcının sorumluluk süresinin (zamanaşımının) dolup dolmadığını hesaplar.",
     "parameters": {"type": "object", "properties": {
         "teslim_tarihi": _TARIH,
         "ikinci_el": {"type": "boolean", "description": "Ürün ikinci el mi"}},
         "required": ["teslim_tarihi"]}},
    {"name": "hizmet_zamanasimi_kontrol",
     "description": "Ayıplı hizmet için zamanaşımının dolup dolmadığını hesaplar.",
     "parameters": {"type": "object", "properties": {
         "hizmet_tarihi": {"type": "string", "description": "Hizmetin yapıldığı tarih (YYYY-AA-GG)"}},
         "required": ["hizmet_tarihi"]}},
    {"name": "garanti_suresi_kontrol",
     "description": "Garanti süresinin devam edip etmediğini; servise veriliş tarihi verilirse ikame mal ve 30 iş günü sürelerini hesaplar.",
     "parameters": {"type": "object", "properties": {
         "teslim_tarihi": _TARIH,
         "garanti_yil": {"type": "integer", "description": "Garanti belgesindeki süre (yıl); bilinmiyorsa verme"},
         "servise_verilis_tarihi": {"type": "string", "description": "Ürünün servise/satıcıya verildiği tarih (YYYY-AA-GG)"}},
         "required": ["teslim_tarihi"]}},
    {"name": "basvuru_yeri_belirle",
     "description": "Uyuşmazlık değerine (TL) göre tüketici hakem heyeti mi tüketici mahkemesi mi olduğunu belirler.",
     "parameters": {"type": "object", "properties": {
         "tutar_tl": {"type": "number", "description": "Uyuşmazlık değeri (TL); bilinmiyorsa verme"}}}},
]

ARACLAR: dict[str, Callable[..., dict]] = {
    "tarih_coz": tarih_coz,
    "cayma_suresi_kontrol": cayma_suresi_kontrol,
    "ispat_karinesi_kontrol": ispat_karinesi_kontrol,
    "ayip_zamanasimi_kontrol": ayip_zamanasimi_kontrol,
    "hizmet_zamanasimi_kontrol": hizmet_zamanasimi_kontrol,
    "garanti_suresi_kontrol": garanti_suresi_kontrol,
    "basvuru_yeri_belirle": basvuru_yeri_belirle,
}


def calistir(ad: str, argumanlar: dict | None, bugun: dt.date | str) -> dict:
    """Model tarafından seçilen aracı güvenli biçimde çalıştırır; hata olursa hata sözlüğü döner."""
    argumanlar = dict(argumanlar or {})
    argumanlar.pop("bugun", None)  # referans tarih her zaman koddan gelir
    if ad not in ARACLAR:
        return {"arac": ad, "hata": f"bilinmeyen araç: {ad}"}
    izinli = set(ARAC_TANIMLARI[[t["name"] for t in ARAC_TANIMLARI].index(ad)]["parameters"]["properties"])
    fazla = set(argumanlar) - izinli
    for f in fazla:
        argumanlar.pop(f)
    for anahtar, deger in list(argumanlar.items()):  # model tam sayıları float gönderebilir
        if isinstance(deger, float) and deger.is_integer() and anahtar != "tutar_tl":
            argumanlar[anahtar] = int(deger)
        if deger is None:
            argumanlar.pop(anahtar)
    try:
        return ARACLAR[ad](tarih_oku(bugun, "bugun"), **argumanlar)
    except (AracHatasi, TypeError) as e:
        return {"arac": ad, "hata": str(e), "argumanlar": argumanlar}
