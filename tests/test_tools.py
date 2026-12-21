"""Araç testleri: sınır durumları dahil (cayma 14. ve 15. gün, artık yıl, iş günü, tam sınır tutarı…)."""
from __future__ import annotations

import datetime as dt

import pytest

from app import config, tools

D = dt.date.fromisoformat


# ---------------------------------------------------------------- tarih yardımcıları
def test_tarih_oku_bicimleri():
    assert tools.tarih_oku("2026-12-04") == D("2026-12-04")
    assert tools.tarih_oku("4.12.2026") == D("2026-12-04")
    assert tools.tarih_oku("04/12/2026") == D("2026-12-04")
    for kotu in ("", None, "dün", "2026-13-01", "31.02.2026"):
        with pytest.raises(tools.AracHatasi):
            tools.tarih_oku(kotu)


def test_ay_ekle_ay_sonu_kirpilir():
    assert tools.ay_ekle(D("2026-01-31"), 1) == D("2026-02-28")
    assert tools.ay_ekle(D("2026-03-31"), -1) == D("2026-02-28")
    assert tools.ay_ekle(D("2026-12-15"), 1) == D("2027-01-15")


def test_artik_yil():
    assert tools.yil_ekle(D("2024-02-29"), 2) == D("2026-02-28")
    assert tools.yil_ekle(D("2024-02-29"), 4) == D("2028-02-29")
    s = tools.ayip_zamanasimi_kontrol(D("2026-02-28"), "2024-02-29")
    assert s["bitis_tarihi"] == "2026-02-28" and s["doldu"] is False
    assert tools.ayip_zamanasimi_kontrol(D("2026-03-01"), "2024-02-29")["doldu"] is True


def test_is_gunu_hafta_sonunu_atlar():
    # 2026-12-04 cuma → 1 iş günü sonrası pazartesi 7 Aralık
    assert tools.is_gunu_ekle(D("2026-12-04"), 1) == D("2026-12-07")
    # 10 iş günü = iki hafta
    assert tools.is_gunu_ekle(D("2026-12-04"), 10) == D("2026-12-18")
    assert tools.is_gunu_ekle(D("2026-12-05"), 5) == D("2026-12-11")  # cumartesiden başlayınca


# ---------------------------------------------------------------- tarih_coz
def test_tarih_coz():
    b = D("2026-12-21")
    assert tools.tarih_coz(b, hafta_once=3)["tarih"] == "2026-11-30"
    assert tools.tarih_coz(b, ay_once=3)["tarih"] == "2026-09-21"
    assert tools.tarih_coz(b, gun_once=10)["tarih"] == "2026-12-11"
    assert tools.tarih_coz(D("2026-03-31"), ay_once=1)["tarih"] == "2026-02-28"
    assert tools.tarih_coz(b, yil_once=1, ay_once=2)["tarih"] == "2025-10-21"
    with pytest.raises(tools.AracHatasi):
        tools.tarih_coz(b)
    with pytest.raises(tools.AracHatasi):
        tools.tarih_coz(b, gun_once=-2)


# ---------------------------------------------------------------- cayma
@pytest.mark.parametrize("gun, doldu", [(0, False), (13, False), (14, False), (15, True), (30, True)])
def test_cayma_sinirlari(gun, doldu):
    teslim = D("2026-12-01")
    s = tools.cayma_suresi_kontrol(teslim + dt.timedelta(days=gun), "2026-12-01")
    assert s["doldu"] is doldu
    assert s["bitis_tarihi"] == "2026-12-15"
    assert s["kaynak_idler"] == list(config.CAYMA_SURESI.kaynak_idler)


def test_cayma_kalan_gun():
    s = tools.cayma_suresi_kontrol(D("2026-12-17"), "2026-12-04")
    assert s["bitis_tarihi"] == "2026-12-18" and s["kalan_gun"] == 1 and s["gecen_gun"] == 13


def test_teslim_bugunden_sonra_olamaz():
    with pytest.raises(tools.AracHatasi):
        tools.cayma_suresi_kontrol(D("2026-12-01"), "2026-12-05")


# ---------------------------------------------------------------- ispat karinesi
def test_ispat_karinesi():
    s = tools.ispat_karinesi_kontrol(D("2026-12-10"), "2026-09-10")
    assert s["doldu"] is False and s["ispat_yuku"] == "satici" and s["bitis_tarihi"] == "2027-03-10"
    s = tools.ispat_karinesi_kontrol(D("2026-12-10"), "2026-03-01", ayip_tarihi="2026-08-15")
    assert s["doldu"] is False  # ayıp 6 ay içinde (01.09'dan önce) çıkmış
    s = tools.ispat_karinesi_kontrol(D("2026-12-10"), "2026-03-01", ayip_tarihi="2026-09-02")
    assert s["doldu"] is True and s["ispat_yuku"] == "tuketici"
    with pytest.raises(tools.AracHatasi):
        tools.ispat_karinesi_kontrol(D("2026-12-10"), "2026-05-01", ayip_tarihi="2026-04-01")


# ---------------------------------------------------------------- zamanaşımları
def test_ayip_zamanasimi():
    assert tools.ayip_zamanasimi_kontrol(D("2026-12-15"), "2024-09-12")["doldu"] is True
    assert tools.ayip_zamanasimi_kontrol(D("2026-12-08"), "2025-03-10")["doldu"] is False
    assert tools.ayip_zamanasimi_kontrol(D("2026-09-12"), "2024-09-12")["doldu"] is False  # son gün
    assert tools.ayip_zamanasimi_kontrol(D("2026-09-13"), "2024-09-12")["doldu"] is True


def test_ikinci_el_asgari_sure():
    s = tools.ayip_zamanasimi_kontrol(D("2026-12-15"), "2025-10-01", ikinci_el=True)
    assert s["doldu"] is False  # genel 2 yıl sürüyor
    assert s["kisaltilmis_sureyle_doldu"] is True  # sözleşmeyle 1 yıla indirildiyse dolmuş
    assert s["ikinci_el_asgari_bitis"] == "2026-10-01"


def test_hizmet_zamanasimi():
    assert tools.hizmet_zamanasimi_kontrol(D("2026-12-17"), "2026-06-20")["doldu"] is False
    assert tools.hizmet_zamanasimi_kontrol(D("2026-12-17"), "2024-12-16")["doldu"] is True


# ---------------------------------------------------------------- garanti
def test_garanti_suresi():
    s = tools.garanti_suresi_kontrol(D("2026-12-09"), "2024-11-03")
    assert s["doldu"] is True and s["bitis_tarihi"] == "2026-11-03"
    s = tools.garanti_suresi_kontrol(D("2026-12-09"), "2024-11-03", garanti_yil=3)
    assert s["doldu"] is False and s["garanti_yil"] == 3


def test_garanti_kanuni_asgari():
    s = tools.garanti_suresi_kontrol(D("2026-12-09"), "2025-06-01", garanti_yil=1)
    assert s["garanti_yil"] == 2 and s["doldu"] is False and "asgari" in s["notu"]


def test_garanti_servis_sureleri():
    s = tools.garanti_suresi_kontrol(D("2026-12-21"), "2026-01-10", servise_verilis_tarihi="2026-12-04")
    assert s["servis"]["ikame_mal_hakki_tarihi"] == "2026-12-18"
    assert s["servis"]["ikame_mal_hakki_basladi"] is True
    assert s["servis"]["otuz_is_gunu_asildi"] is False


# ---------------------------------------------------------------- başvuru yeri
@pytest.mark.parametrize("tutar, merci", [
    (0, "hakem_heyeti"), (14500, "hakem_heyeti"), (185999.99, "hakem_heyeti"),
    (186000, "tuketici_mahkemesi"), (186000.0, "tuketici_mahkemesi"), (240000, "tuketici_mahkemesi"),
])
def test_basvuru_yeri_sinir(tutar, merci):
    s = tools.basvuru_yeri_belirle(D("2026-12-22"), tutar)
    assert s["merci"] == merci and s["sinir_tl"] == 186000 and s["sinir_yili"] == 2026
    assert s["uyari"] is None
    assert s["arabuluculuk_dava_sarti"] is (merci == "tuketici_mahkemesi")
    assert "TEBLIG2026-3" in s["kaynak_idler"]


def test_basvuru_yeri_tutarsiz():
    s = tools.basvuru_yeri_belirle(D("2026-12-22"))
    assert s["merci"] == "belirsiz"


def test_basvuru_yeri_configte_olmayan_yil(monkeypatch):
    s = tools.basvuru_yeri_belirle(D("2027-01-05"), 1000)
    assert s["sinir_yili"] == 2026 and s["merci"] == "hakem_heyeti"
    assert s["uyari"] and "Güncel sınırı kontrol edin" in s["uyari"]
    monkeypatch.setattr(config, "PARASAL_SINIRLAR", {2026: (186000, "TEBLIG2026-3"), 2027: (230000, "TEBLIG2027-3")})
    s = tools.basvuru_yeri_belirle(D("2027-01-05"), 200000)
    assert s["sinir_yili"] == 2027 and s["merci"] == "hakem_heyeti" and s["uyari"] is None


def test_basvuru_yeri_gecersiz_tutar():
    with pytest.raises(tools.AracHatasi):
        tools.basvuru_yeri_belirle(D("2026-12-22"), -5)


# ---------------------------------------------------------------- çalıştırıcı
def test_calistir_bugunu_modelden_almaz():
    s = tools.calistir("cayma_suresi_kontrol", {"teslim_tarihi": "2026-12-01", "bugun": "2030-01-01"}, "2026-12-10")
    assert s["bugun"] == "2026-12-10" and s["doldu"] is False


def test_calistir_hatalari_sozluk_doner():
    assert "hata" in tools.calistir("yok_boyle_arac", {}, "2026-12-10")
    assert "hata" in tools.calistir("cayma_suresi_kontrol", {}, "2026-12-10")
    assert "hata" in tools.calistir("cayma_suresi_kontrol", {"teslim_tarihi": "dün"}, "2026-12-10")


def test_calistir_float_ve_fazla_argumanlar():
    s = tools.calistir("tarih_coz", {"hafta_once": 3.0, "uydurma": 1}, "2026-12-21")
    assert s["tarih"] == "2026-11-30"


def test_arac_tanimlari_araclarla_eslesir():
    assert [t["name"] for t in tools.ARAC_TANIMLARI] == list(tools.ARACLAR)
    assert len(tools.ARACLAR) == 7
