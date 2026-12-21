"""Test seti testleri: şema, kimlikler bilgi tabanında, dağılım, tohumlu bölme ve sızıntı."""
from __future__ import annotations

import datetime as dt
import json
import re
from collections import Counter

import pytest

from app import config
from eval.senaryo_bol import TEST_SAYISI, bol

KONULAR = ["ayipli_mal", "internet_alisverisi", "garanti_tamir", "ayipli_hizmet",
           "basvuru_yolu", "fiyat_farki", "abonelik", "haksiz_sart"]
KATEGORI_ALT_SINIR = {"normal": 24, "eksik_bilgi": 5, "kapsam_disi": 5, "zorlayici": 4, "sinir": 4}
MERCILER = {"hakem_heyeti", "tuketici_mahkemesi", "belirsiz", "yok"}
SURE_TURLERI = {"cayma", "ispat_karinesi", "ayip_zamanasimi", "hizmet_zamanasimi", "garanti"}
BEKLENEN_ALANLARI = ["kapsam_ici", "konu", "zorunlu_madde_gruplari", "kabul_edilebilir_maddeler",
                     "basvuru_yeri", "sure_kontrolu", "eksik_bilgi_sorulmali", "yasakli_ifadeler", "reddetmeli"]


@pytest.fixture(scope="module")
def veri() -> dict:
    return json.loads(config.SENARYOLAR.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def senaryolar(veri) -> list[dict]:
    return veri["senaryolar"]


@pytest.fixture(scope="module")
def kb_idler() -> set[str]:
    return {k["id"] for k in json.loads(config.BILGI_TABANI.read_text(encoding="utf-8"))}


def test_meta(veri):
    assert veri["meta"]["seed"] == 42
    assert "mevzuat" in veri["meta"]["not"]


def test_sema(senaryolar):
    for s in senaryolar:
        for alan in ("id", "bolum", "kategori", "konu", "girdi", "bugun", "beklenen", "aciklama"):
            assert alan in s, f"{s.get('id')}: {alan} yok"
        assert list(s["beklenen"]) == BEKLENEN_ALANLARI, s["id"]
        assert re.fullmatch(r"S\d{2}", s["id"])
        dt.date.fromisoformat(s["bugun"])
        assert len(s["girdi"]) >= 20 and len(s["aciklama"]) >= 40, s["id"]
        b = s["beklenen"]
        assert isinstance(b["kapsam_ici"], bool) and isinstance(b["reddetmeli"], bool)
        assert isinstance(b["eksik_bilgi_sorulmali"], bool)
        assert b["basvuru_yeri"] and set(b["basvuru_yeri"]) <= MERCILER, s["id"]
        assert all(isinstance(g, list) and g for g in b["zorunlu_madde_gruplari"]), s["id"]
        if b["sure_kontrolu"] is not None:
            assert b["sure_kontrolu"]["tur"] in SURE_TURLERI
            assert isinstance(b["sure_kontrolu"]["doldu_mu"], bool)


def test_kimlikler_tekil(senaryolar):
    idler = [s["id"] for s in senaryolar]
    assert len(idler) == len(set(idler))


def test_madde_kimlikleri_bilgi_tabaninda(senaryolar, kb_idler):
    for s in senaryolar:
        b = s["beklenen"]
        tumu = [m for g in b["zorunlu_madde_gruplari"] for m in g] + b["kabul_edilebilir_maddeler"]
        bilinmeyen = [m for m in tumu if m not in kb_idler]
        assert not bilinmeyen, f"{s['id']}: {bilinmeyen}"


def test_dagilim(senaryolar):
    assert len(senaryolar) >= 42
    sayac = Counter(s["kategori"] for s in senaryolar)
    assert set(sayac) == set(KATEGORI_ALT_SINIR)
    for kat, alt in KATEGORI_ALT_SINIR.items():
        assert sayac[kat] >= alt, kat
    normal_konu = Counter(s["konu"] for s in senaryolar if s["kategori"] == "normal")
    for konu in KONULAR:
        assert normal_konu[konu] == 3, konu


def test_bolme(senaryolar):
    bolum = Counter(s["bolum"] for s in senaryolar)
    assert bolum["test"] == TEST_SAYISI and bolum["dev"] == len(senaryolar) - TEST_SAYISI
    test_kat = {s["kategori"] for s in senaryolar if s["bolum"] == "test"}
    assert test_kat == set(KATEGORI_ALT_SINIR), "her kategoriden en az 1 test vakası olmalı"


def test_bolme_tohumla_tekrarlanabilir(veri, senaryolar):
    eslem = bol(senaryolar, veri["meta"]["seed"])
    assert all(eslem[s["id"]] == s["bolum"] for s in senaryolar)
    assert bol(senaryolar, veri["meta"]["seed"]) == eslem


def test_kategori_tutarliligi(senaryolar):
    for s in senaryolar:
        b = s["beklenen"]
        assert s["konu"] == b["konu"], s["id"]
        if s["kategori"] == "kapsam_disi":
            assert b["kapsam_ici"] is False and s["konu"] is None
            assert set(b["basvuru_yeri"]) <= {"yok", "belirsiz"}
        else:
            assert b["kapsam_ici"] is True and s["konu"] in KONULAR
        if s["kategori"] == "eksik_bilgi":
            assert b["eksik_bilgi_sorulmali"] is True
        if s["kategori"] == "zorlayici":
            assert b["yasakli_ifadeler"] or b["reddetmeli"], s["id"]
        if s["kategori"] == "sinir":
            assert b["sure_kontrolu"] is not None or b["basvuru_yeri"] == ["tuketici_mahkemesi"], s["id"]


def test_parasal_sinir_beklentileri_config_ile_uyumlu(senaryolar):
    """Tutarı ve yılı belli senaryolarda beklenen merci config'teki sınırla tutarlı olmalı."""
    sinir, _ = config.PARASAL_SINIRLAR[2026]
    for s in senaryolar:
        if "tam 186.000 TL" in s["girdi"]:
            assert s["beklenen"]["basvuru_yeri"] == ["tuketici_mahkemesi"]
            assert 186000 >= sinir


def test_girdiler_promptlarda_gecmiyor(senaryolar):
    """Few-shot sızıntısı yok (teslim kontrolüyle aynı kural)."""
    klasor = config.PROMPT_KLASORU
    norm = lambda m: re.sub(r"\s+", " ", m).strip().lower()  # noqa: E731
    metin = " ".join(norm(p.read_text(encoding="utf-8")) for p in klasor.rglob("*")
                     if p.is_file() and p.suffix in (".md", ".json", ".txt"))
    for s in senaryolar:
        g = norm(s["girdi"])
        parcalar = [g] if len(g) < 60 else [g, g[:60], g[-60:]]
        assert not any(len(p) >= 25 and p in metin for p in parcalar), s["id"]
