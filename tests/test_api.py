"""API testleri (FastAPI TestClient + sahte LLM)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import config
from app.llm import KotaBittiHatasi
from app.main import app

istemci = TestClient(app)


def test_saglik_ve_surumler():
    r = istemci.get("/api/saglik").json()
    assert r["durum"] == "ok" and r["mock"] is True and "hukuki danışmanlık" in r["uyari"]
    s = istemci.get("/api/surumler").json()
    assert s["varsayilan"] == "v4" and [x["ad"] for x in s["surumler"]] == ["v1", "v2", "v3", "v4"]


@pytest.mark.parametrize("surum", ["v1", "v2", "v3", "v4"])
def test_analiz(surum):
    r = istemci.post("/api/analiz", json={"metin": "İnternetten aldığım saat 10.06.2026'da geldi, iade etmek istiyorum. 700 TL.",
                                          "surum": surum, "bugun": "2026-06-15"})
    assert r.status_code == 200
    veri = r.json()
    assert set(veri) == {"sonuc", "iz"} and veri["iz"]["surum"] == surum


def test_analiz_hatalari_turkce():
    assert istemci.post("/api/analiz", json={"metin": "   "}).json()["detail"].startswith("Lütfen")
    r = istemci.post("/api/analiz", json={"metin": "a" * (config.MAKS_GIRDI_KARAKTER + 1)})
    assert r.status_code == 413 and "en fazla" in r.json()["detail"]
    assert istemci.post("/api/analiz", json={"metin": "x", "surum": "v9"}).status_code == 400
    assert istemci.post("/api/analiz", json={"metin": "x", "bugun": "15.06.2026"}).status_code == 400
    r = istemci.post("/api/analiz", json={})
    assert r.status_code == 422 and "İstek biçimi" in r.json()["detail"]


def test_kota_hatasi_anlasilir(sahte_istemci):
    def kota(_):
        raise KotaBittiHatasi("günlük")

    sahte_istemci.mock_yanitlayici = kota
    r = istemci.post("/api/analiz", json={"metin": "Ürünüm bozuldu.", "surum": "v2"})
    assert r.status_code == 429 and "kota" in r.json()["detail"]


def test_dilekce():
    analiz = istemci.post("/api/analiz", json={"metin": "Mağazadan aldığım ütü 01.06.2026'da bozuldu, 1.500 TL.",
                                               "surum": "v3", "bugun": "2026-06-15"}).json()["sonuc"]
    r = istemci.post("/api/dilekce", json={"analiz": analiz, "kullanici_bilgileri": {"ad_soyad": "Deneme Kişi",
                                                                                     "bilinmeyen": "x"}})
    assert r.status_code == 200
    t = r.json()["taslak"]
    assert "Deneme Kişi" in t["metin"] and "[Adres]" in t["eksik_alanlar"]


def test_dilekce_kapsam_disi_422():
    analiz = istemci.post("/api/analiz", json={"metin": "İlan sitesinden bir şahıstan koltuk aldım.", "surum": "v3"}).json()
    r = istemci.post("/api/dilekce", json={"analiz": analiz["sonuc"]})
    assert r.status_code == 422 and "kapsam" in r.json()["detail"]


def test_madde():
    r = istemci.get("/api/madde/tkhk-11-1")
    assert r.status_code == 200 and r.json()["id"] == "TKHK-11-1" and r.json()["url"].startswith("https://")
    assert istemci.get("/api/madde/TKHK-999").status_code == 404


def test_degerlendirme(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SONUC_KLASORU", tmp_path)
    assert istemci.get("/api/degerlendirme").status_code == 404
    (tmp_path / "ozet.json").write_text('{"surumler": {}}', encoding="utf-8")
    assert istemci.get("/api/degerlendirme").json() == {"surumler": {}}


def test_statik_sayfalar():
    for yol in ("/", "/sonuclar.html", "/app.js", "/style.css", "/sonuclar.js"):
        r = istemci.get(yol)
        assert r.status_code == 200, yol
    sayfa = istemci.get("/").text
    assert "Bu uygulama hukuki danışmanlık değildir" in sayfa and "cdn" not in sayfa.lower()


def test_cerceve_hatalari_turkce():
    r = istemci.post("/api/analiz", content=b"{bozuk", headers={"Content-Type": "application/json"})
    assert r.status_code in (400, 422) and "İngilizce" not in r.json()["detail"]
    assert not r.json()["detail"].startswith("There was")
    assert istemci.get("/api/yok-boyle-bir-yol").json()["detail"] == "Sayfa bulunamadı."
