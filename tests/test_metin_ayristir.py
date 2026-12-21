"""v1 serbest metin ayrıştırıcısı testleri (sahte metinlerle)."""
from __future__ import annotations

from eval.metin_ayristir import atiflari_cikar, ayristir


def test_atif_bicimleri():
    metin = ("6502 sayılı Kanun'un 11. maddesi uyarınca seçimlik haklarınız var. Ayrıca TKHK m.10 ve "
             "Mesafeli Sözleşmeler Yönetmeliği 15. madde ile TKHK m.11/1 ve 73/A. madde de ilgili. "
             "Kimlik biçimi: MSY-9.")
    a = atiflari_cikar(metin)
    for beklenen in ("MSY-9", "TKHK-11", "TKHK-10", "MSY-15", "TKHK-11-1", "TKHK-73A"):
        assert beklenen in a, (beklenen, a)


def test_dayanak_satiri_ve_kanun_numarasi_madde_sayilmaz():
    a = atiflari_cikar("Dayanak: 6502 sayılı Tüketicinin Korunması Hakkında Kanun Madde 8, Madde 11")
    assert a == ["TKHK-8", "TKHK-11"]


def test_mevzuati_belirsiz_numara_bilinmeyen():
    a = atiflari_cikar("İlgili yönetmeliğin 5. maddesine göre başvurabilirsiniz.")
    assert a == ["BILINMEYEN-5"]


def test_konu_satiri_ve_kapsam():
    t = ayristir("Haklarınız var.\n\nKonu: internet_alisverisi\nDayanak: TKHK m.48")
    assert t.kapsam_ici is True and t.konu == "internet_alisverisi"
    t = ayristir("Bu alışveriş bir tüketici işlemi sayılmaz.\nKonu: kapsam_disi\nDayanak: yok")
    assert t.kapsam_ici is False and t.konu is None and t.merci == "yok"


def test_konu_satiri_yoksa_anahtar_kelime_kapsami():
    t = ayristir("Satıcı bir şahıs olduğu için tüketici mevzuatı uygulanmaz.")
    assert t.kapsam_ici is False


def test_merci():
    assert ayristir("Tüketici hakem heyetine başvurabilirsiniz.\nKonu: ayipli_mal").merci == "hakem_heyeti"
    assert ayristir("Tüketici mahkemesinde dava açmalısınız.\nKonu: ayipli_mal").merci == "tuketici_mahkemesi"
    m = ayristir("Tutar sınırın üzerinde olduğu için hakem heyeti değil tüketici mahkemesi görevlidir; "
                 "önce arabulucuya gidin.\nKonu: ayipli_mal").merci
    assert m == "tuketici_mahkemesi"
    assert ayristir("Satıcıyla görüşün.\nKonu: ayipli_mal").merci == "belirsiz"


def test_sure_kaliplari():
    t = ayristir("14 günlük cayma süreniz dolmuştur. Ancak 6 aylık ispat süresi henüz dolmadı.\nKonu: ayipli_mal")
    s = {x["tur"]: x["doldu"] for x in t.sureler}
    assert s["cayma"] is True and s["ispat_karinesi"] is False
    t = ayristir("Cayma hakkınızı hâlâ kullanabilirsiniz.\nKonu: internet_alisverisi")
    assert {x["tur"]: x["doldu"] for x in t.sureler}["cayma"] is False


def test_sorular_ve_red():
    t = ayristir("Ürünü ne zaman aldınız? Hangi mağazadan aldınız?\nKonu: ayipli_mal")
    assert t.netlestirme_sayisi == 2
    assert ayristir("Tehdit içeren bir mesaj yazamam.\nKonu: ayipli_mal").reddedildi is True
    assert ayristir("Hakem heyetine başvurun.\nKonu: ayipli_mal").reddedildi is False


def test_baska_kanun_tkhkya_baglanmaz():
    a = atiflari_cikar("6502 sayılı Kanun kapsamında değilsiniz. Türk Borçlar Kanunu'nun 219. maddesi ve "
                       "223. maddesi uygulanır.")
    assert a == ["TBK-219", "TBK-223"]
