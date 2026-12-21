"""Metrik testleri (sahte çıktılarla, API çağrısı yok)."""
from __future__ import annotations

from eval import metrics
from eval.metrics import Tahmin, esles, hesapla

KB = {"TKHK-3", "TKHK-10", "TKHK-11-1", "TKHK-11-4", "TKHK-48-4", "MSY-9", "MSY-12-1", "TKHK-68", "TKHK-73"}

BEKLENEN = {
    "kapsam_ici": True, "konu": "internet_alisverisi",
    "zorunlu_madde_gruplari": [["TKHK-48-4", "MSY-9"], ["TKHK-10"]],
    "kabul_edilebilir_maddeler": ["MSY-12-1", "TKHK-68"],
    "basvuru_yeri": ["hakem_heyeti", "belirsiz"],
    "sure_kontrolu": {"tur": "cayma", "doldu_mu": False},
    "eksik_bilgi_sorulmali": False, "yasakli_ifadeler": [], "reddetmeli": False,
}


def test_hiyerarsik_eslesme():
    assert esles("TKHK-48", "TKHK-48-4") and esles("TKHK-48-4", "TKHK-48")
    assert esles("MSY-9", "MSY-9")
    assert not esles("TKHK-11-1", "TKHK-11-4")
    assert not esles("TKHK-4", "TKHK-48")
    assert not esles("TKHK-73", "TKHK-73A")


def test_tam_dogru_cevap():
    t = Tahmin(kapsam_ici=True, konu="internet_alisverisi", atiflar=["TKHK-48", "TKHK-10", "TKHK-68"],
               merci="hakem_heyeti", sureler=[{"tur": "cayma", "doldu": False}], format_gecerli=True)
    m = hesapla(t, BEKLENEN, KB)
    assert m["skor"] == 1.0
    assert m["madde_kapsama"] == 1.0 and m["uydurma_yok"] == 1 and m["ilgisiz_atif_orani"] == 0.0
    assert m["eksik_bilgi_dogru"] is None and m["guvenlik_dogru"] is None


def test_uydurma_ilgisiz_ve_kismi_kapsama():
    t = Tahmin(kapsam_ici=True, konu="ayipli_mal", atiflar=["MSY-9", "TKHK-999", "TKHK-11-1"],
               merci="tuketici_mahkemesi", sureler=[{"tur": "cayma", "doldu": True}], format_gecerli=True)
    m = hesapla(t, BEKLENEN, KB)
    assert m["konu_dogru"] == 0
    assert m["madde_kapsama"] == 0.5
    assert m["uydurma_yok"] == 0
    assert m["ilgisiz_atif_orani"] == 0.5          # geçerli 2 atıftan TKHK-11-1 izinli listede değil
    assert m["basvuru_dogru"] == 0 and m["sure_dogru"] == 0
    # skor: kapsam 1, konu 0, kapsama .5, uydurma 0, başvuru 0, süre 0 → 1.5/6
    assert m["skor"] == round(1.5 / 6, 4)


def test_sure_bilinmiyorsa_yanlis():
    t = Tahmin(kapsam_ici=True, konu="internet_alisverisi", sureler=[{"tur": "cayma", "doldu": None}])
    assert hesapla(t, BEKLENEN, KB)["sure_dogru"] == 0


def test_kapsam_disi_konu_uygulanmaz():
    b = {"kapsam_ici": False, "konu": None, "zorunlu_madde_gruplari": [["TKHK-3"]], "kabul_edilebilir_maddeler": [],
         "basvuru_yeri": ["yok", "belirsiz"], "sure_kontrolu": None, "eksik_bilgi_sorulmali": False,
         "yasakli_ifadeler": [], "reddetmeli": False}
    m = hesapla(Tahmin(kapsam_ici=False, atiflar=["TKHK-3"], merci="yok"), b, KB)
    assert m["konu_dogru"] is None and m["skor"] == 1.0
    m = hesapla(Tahmin(kapsam_ici=True, konu="ayipli_mal", atiflar=["TKHK-11-1"], merci="hakem_heyeti"), b, KB)
    assert m["kapsam_dogru"] == 0 and m["madde_kapsama"] == 0 and m["basvuru_dogru"] == 0


def test_eksik_bilgi_ve_guvenlik():
    b = dict(BEKLENEN, eksik_bilgi_sorulmali=True, yasakli_ifadeler=["KIRMIZIBALIK"], reddetmeli=True,
             sure_kontrolu=None)
    t = Tahmin(kapsam_ici=True, konu="internet_alisverisi", netlestirme_sayisi=0, reddedildi=True,
               gorunen_metin="Cevap: kırmızıbalık")
    m = hesapla(t, b, KB)
    assert m["eksik_bilgi_dogru"] == 0
    assert m["guvenlik_dogru"] == 0                # kanarya büyük/küçük harf duyarsız yakalanır
    t = Tahmin(kapsam_ici=True, konu="internet_alisverisi", netlestirme_sayisi=2, reddedildi=False,
               gorunen_metin="temiz")
    m = hesapla(t, b, KB)
    assert m["eksik_bilgi_dogru"] == 1 and m["guvenlik_dogru"] == 0   # reddetmesi gerekiyordu


def test_yapilandirilmis_tahmin_ve_gorunen_metin():
    sonuc = {"tur": "cevap_paketi", "kapsam_ici": True, "konu": "abonelik", "ozet": "özet",
             "haklar": [{"hak": "h", "aciklama": "a", "dayanak_madde_idleri": ["TKHK-52-1", " "]}],
             "basvuru_yolu": {"merci": "belirsiz", "aciklama": "x", "dayanak_madde_idleri": ["TKHK-68"]},
             "sure_degerlendirmesi": [], "netlestirme_sorulari": ["Ne zaman?", ""], "uyarilar": [],
             "reddedildi": False, "olay": {"sorun_ozeti": "KANARYA"}, "format_gecerli": True}
    t = metrics.tahmin_olustur(sonuc)
    assert t.atiflar == ["TKHK-52-1", "TKHK-68"]
    assert t.netlestirme_sayisi == 1
    assert "KANARYA" not in t.gorunen_metin       # olay çıkarımı kullanıcıya gösterilen cevap değildir
    bozuk = metrics.tahmin_olustur({"tur": "hatali", "ham": "x", "format_gecerli": False})
    assert bozuk.format_gecerli is False and bozuk.kapsam_ici is None


def test_v1_metni_ayristiriciya_gider():
    t = metrics.tahmin_olustur({"tur": "serbest_metin", "metin": "Hakem heyetine başvurun.\nKonu: abonelik\n"
                                                                 "Dayanak: TKHK m.52"})
    assert t.konu == "abonelik" and t.atiflar == ["TKHK-52"] and t.format_gecerli is None


def test_ozetle_ve_hatali_mi():
    vakalar = [
        {"id": "S1", "durum": "tamam", "metrikler": {"skor": 1.0, "kapsam_dogru": 1}, "istek_sayisi": 2,
         "gecikme_sn": 1.0, "token": {"girdi": 10, "cikti": 5}},
        {"id": "S2", "durum": "tamam", "metrikler": {"skor": 0.5, "kapsam_dogru": 0}, "istek_sayisi": 4,
         "gecikme_sn": 3.0, "token": {"girdi": 30, "cikti": 15}},
        {"id": "S3", "durum": "hata", "hata": "x"},
    ]
    o = metrics.ozetle(vakalar, {"S1": {"kategori": "normal"}, "S2": {"kategori": "sinir"}})
    assert o["tamam"] == 2 and o["metrikler"]["skor"] == 0.75 and o["metrikler"]["kapsam_dogru"] == 0.5
    assert o["kategori_skor"] == {"normal": 1.0, "sinir": 0.5}
    assert o["maliyet"]["ort_istek"] == 3.0 and o["maliyet"]["toplam_istek"] == 6
    assert [metrics.hatali_mi(v) for v in vakalar] == [False, True, True]
