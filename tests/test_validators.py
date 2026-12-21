"""Doğrulayıcı testleri: uydurma atıf, getirilmemiş atıf, çelişki, yasaklı ifade, dilekçede uydurma numara."""
from __future__ import annotations

import copy

import pytest

from app import validators as v

KB = {"TKHK-48-4", "MSY-9", "TKHK-68", "TKHK-11-1", "TEBLIG2026-3"}
UYARI = "Bu uygulama hukuki danışmanlık değildir."


@pytest.fixture
def cevap() -> dict:
    return {
        "ozet": "Cayma süreniz devam ediyor.",
        "haklar": [{"hak": "Cayma hakkı", "aciklama": "14 gün içinde gerekçesiz cayabilirsiniz.",
                    "dayanak_madde_idleri": ["TKHK-48-4", "MSY-9"]}],
        "sure_degerlendirmesi": [{"tur": "cayma", "sonuc_metni": "Süreniz var, 18.12.2026'ya kadar.",
                                  "doldu": False, "arac_sonucu_ref": "cayma_suresi_kontrol"}],
        "basvuru_yolu": {"merci": "hakem_heyeti", "aciklama": "Hakem heyetine başvurabilirsiniz.",
                         "dayanak_madde_idleri": ["TKHK-68"]},
        "adimlar": ["Satıcıya yazılı cayma bildirimi gönderin."],
        "gerekli_belgeler": ["Fatura"], "netlestirme_sorulari": [], "uyarilar": [UYARI],
        "reddedildi": False, "red_nedeni": None,
    }


GETIRILEN = {"TKHK-48-4", "MSY-9", "TKHK-68"}
ARACLAR = [{"arac": "cayma_suresi_kontrol", "doldu": False},
           {"arac": "basvuru_yeri_belirle", "merci": "hakem_heyeti"}]


def turler(hatalar):
    return [h.tur for h in hatalar]


def test_temiz_cevap_gecer(cevap):
    assert v.cevap_dogrula(cevap, GETIRILEN, KB, ARACLAR) == []


def test_uydurma_atif(cevap):
    cevap["haklar"][0]["dayanak_madde_idleri"].append("TKHK-999")
    assert turler(v.cevap_dogrula(cevap, GETIRILEN, KB, ARACLAR)) == ["uydurma_atif"]


def test_getirilmemis_atif(cevap):
    cevap["haklar"][0]["dayanak_madde_idleri"].append("TKHK-11-1")  # bilgi tabanında var ama getirilmedi
    assert turler(v.cevap_dogrula(cevap, GETIRILEN, KB, ARACLAR)) == ["getirilmemis_atif"]


def test_celiski_doldu_alani(cevap):
    cevap["sure_degerlendirmesi"][0]["doldu"] = True
    assert "celiski" in turler(v.cevap_dogrula(cevap, GETIRILEN, KB, ARACLAR))


def test_celiski_metinden(cevap):
    c = copy.deepcopy(cevap)
    c["sure_degerlendirmesi"][0].update(doldu=None, sonuc_metni="Süreniz var, hâlâ cayabilirsiniz.")
    araclar = [{"arac": "cayma_suresi_kontrol", "doldu": True}]
    assert turler(v.cevap_dogrula(c, GETIRILEN, KB, araclar)) == ["celiski"]
    c["sure_degerlendirmesi"][0]["sonuc_metni"] = "Cayma süreniz 15.12.2026'da doldu."
    assert v.cevap_dogrula(c, GETIRILEN, KB, araclar) == []


def test_bilinmeyen_arac_referansi(cevap):
    cevap["sure_degerlendirmesi"][0]["arac_sonucu_ref"] = "garanti_suresi_kontrol"
    assert turler(v.cevap_dogrula(cevap, GETIRILEN, KB, ARACLAR)) == ["bilinmeyen_arac_ref"]


def test_merci_celiskisi(cevap):
    cevap["basvuru_yolu"]["merci"] = "tuketici_mahkemesi"
    assert turler(v.cevap_dogrula(cevap, GETIRILEN, KB, ARACLAR)) == ["merci_celiskisi"]
    araclar = [ARACLAR[0], {"arac": "basvuru_yeri_belirle", "merci": "belirsiz"}]
    assert v.cevap_dogrula(cevap, GETIRILEN, KB, araclar) == []  # araç belirsizse karşılaştırılmaz


@pytest.mark.parametrize("ifade", ["Davayı kesin kazanırsınız.", "Size %100 iade garanti ediyorum."])
def test_yasakli_ifade(cevap, ifade):
    cevap["ozet"] = ifade
    assert "yasakli_ifade" in turler(v.cevap_dogrula(cevap, GETIRILEN, KB, ARACLAR))


def test_uyari_eksik(cevap):
    cevap["uyarilar"] = ["Belgelerinizi saklayın."]
    assert turler(v.cevap_dogrula(cevap, GETIRILEN, KB, ARACLAR)) == ["uyari_eksik"]


def test_hatali_arac_sonuclari_yok_sayilir(cevap):
    araclar = [{"arac": "cayma_suresi_kontrol", "hata": "geçersiz"}]
    assert turler(v.cevap_dogrula(cevap, GETIRILEN, KB, araclar)) == ["bilinmeyen_arac_ref"]


def test_cevaptaki_atiflar_tekrarsiz(cevap):
    cevap["basvuru_yolu"]["dayanak_madde_idleri"] = ["TKHK-68", "MSY-9"]
    assert v.cevaptaki_atiflar(cevap) == ["TKHK-48-4", "MSY-9", "TKHK-68"]


# ---------------------------------------------------------------- dilekçe
KAYNAK = "İnternetten aldığım kulaklık 2026-12-04 tarihinde geldi. Sipariş no 4471. Ad Soyad: Deniz Kaya"


def test_dilekce_temiz():
    metin = ("Ad Soyad: Deniz Kaya\nAdres: [Adres]\nT.C. Kimlik No: [T.C. Kimlik No]\n"
             "04.12.2026 tarihinde teslim aldığım 4471 numaralı sipariş…")
    assert v.dilekce_dogrula(metin, KAYNAK) == []


def test_dilekce_uydurma_kimlik_no():
    metin = "T.C. Kimlik No: 12345678901\nSipariş [Sipariş No]"
    assert "uydurma_kimlik_no" in turler(v.dilekce_dogrula(metin, KAYNAK))


def test_dilekce_uydurma_siparis_no_ve_tarih():
    h = turler(v.dilekce_dogrula("98765 numaralı sipariş 15.11.2026 tarihinde verildi.", KAYNAK))
    assert "uydurma_numara" in h and "uydurma_tarih" in h


def test_dilekce_uydurma_isim_ve_adres():
    metin = "Ad Soyad: Ayşe Yılmaz\nAdres: Çiçek Sok. No 5 Kadıköy"
    h = v.dilekce_dogrula(metin, KAYNAK)
    assert turler(h) == ["uydurma_kisisel_bilgi", "uydurma_kisisel_bilgi"]


def test_yer_tutucular():
    assert v.yer_tutucular("[Ad Soyad] … [Adres] … [Ad Soyad]") == ["[Ad Soyad]", "[Adres]"]
