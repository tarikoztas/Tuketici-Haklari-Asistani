"""Bilgi tabanı testleri: şema, tekillik, konu kapsaması ve config sabitlerinin kaynakları."""
from __future__ import annotations

import json
import re
from collections import Counter

import pytest

from app import config

ALANLAR = ["id", "kaynak", "kisa_ad", "madde_no", "fikra", "baslik", "metin", "ozet",
           "konular", "anahtar_kelimeler", "url", "erisim_tarihi", "dogrulandi", "not"]
BOS_OLABILIR = {"fikra", "not"}
KONULAR = ["ayipli_mal", "internet_alisverisi", "garanti_tamir", "ayipli_hizmet",
           "basvuru_yolu", "fiyat_farki", "abonelik", "haksiz_sart", "kapsam"]


@pytest.fixture(scope="module")
def kayitlar() -> list[dict]:
    return json.loads(config.BILGI_TABANI.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def sozluk(kayitlar) -> dict[str, dict]:
    return {k["id"]: k for k in kayitlar}


def test_kok_liste_ve_kayit_sayisi(kayitlar):
    assert isinstance(kayitlar, list)
    assert 25 <= len(kayitlar) <= 40


def test_tum_alanlar_var_ve_dolu(kayitlar):
    for k in kayitlar:
        assert list(k) == ALANLAR, f"{k.get('id')}: alanlar/sıra farklı"
        for alan in ALANLAR:
            if alan in BOS_OLABILIR or alan == "dogrulandi":
                continue
            assert k[alan] not in (None, "", []), f"{k['id']}: '{alan}' boş"
        assert isinstance(k["dogrulandi"], bool)
        assert isinstance(k["konular"], list) and isinstance(k["anahtar_kelimeler"], list)


def test_kimlikler_tekil_ve_bicimli(kayitlar):
    idler = [k["id"] for k in kayitlar]
    assert len(idler) == len(set(idler))
    for k in kayitlar:
        assert re.fullmatch(r"[A-Z]+\d{0,4}-\d+[A-Z]?(-\d+)?", k["id"]), k["id"]
        assert k["id"].startswith(k["kisa_ad"] + "-")


def test_url_tarih_ve_metin(kayitlar):
    for k in kayitlar:
        assert k["url"].startswith("https://"), k["id"]
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", k["erisim_tarihi"]), k["id"]
        assert 40 <= len(k["metin"]) <= 1500, f"{k['id']}: metin uzunluğu {len(k['metin'])}"
        assert k["metin"].startswith(("MADDE", "(")), f"{k['id']}: metin madde/fıkra ile başlamıyor"
        assert "MADDE" in k["metin"] or k["fikra"], k["id"]


def test_her_konudan_en_az_iki_kayit(kayitlar):
    sayac = Counter(e for k in kayitlar for e in k["konular"])
    for konu in KONULAR:
        assert sayac[konu] >= 2, f"{konu}: {sayac[konu]} kayıt"
    for k in kayitlar:
        assert set(k["konular"]) <= set(KONULAR), k["id"]


def test_kanuni_sure_kaynaklari_bilgi_tabaninda(sozluk):
    assert config.KANUNI_SURELER, "config'te kanuni süre yok"
    for ad, sure in config.KANUNI_SURELER.items():
        assert sure.kaynak_idler, ad
        for kid in sure.kaynak_idler:
            assert kid in sozluk, f"{ad}: kaynak {kid} bilgi tabanında yok"
        # değer, en az bir kaynağın resmi metninde yazıyla geçmeli (uydurma süre olmasın)
        assert any(sure.kaynak_ifade in sozluk[kid]["metin"] for kid in sure.kaynak_idler), \
            f"{ad}: '{sure.kaynak_ifade}' kaynak metinlerde geçmiyor"


def test_parasal_sinir_kaynaklari(sozluk):
    assert config.PARASAL_SINIRLAR
    for yil, (tutar, kid) in config.PARASAL_SINIRLAR.items():
        assert kid in sozluk, f"{yil}: {kid} yok"
        assert str(yil) in sozluk[kid]["metin"]
        assert config.PARASAL_SINIR_KAYNAK_IFADE[yil] in sozluk[kid]["metin"]
        assert int(config.PARASAL_SINIR_KAYNAK_IFADE[yil].replace(".", "")) == tutar
    for kid in config.HAKEM_HEYETI_DAYANAK + config.MAHKEME_DAYANAK:
        assert kid in sozluk, kid


def test_eski_parasal_sinirlar_yok(kayitlar):
    """Eski sürüm tuzağı: 6502'nin ilk hâlindeki ya da eski tebliğlerdeki sınırlar olmamalı."""
    for k in kayitlar:
        for eski in ("4.000", "6.000", "10.280", "15.430"):
            assert not re.search(rf"(?<![\d.]){re.escape(eski)}(?![\d.])", k["metin"]), \
                f"{k['id']}: eski sınır {eski}"
