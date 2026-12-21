"""Değerlendirme betiği testleri: kaldığı yerden devam, kota çıkışı, held-out koruması, rapor (sahte LLM)."""
from __future__ import annotations

import json

from app.llm import KotaBittiHatasi
from eval import rapor, run_eval

SENARYOLAR = [
    {"id": f"X{i}", "bolum": "dev", "kategori": "normal", "konu": "internet_alisverisi",
     "girdi": f"İnternetten aldığım {i}. ürün 10.06.2026 tarihinde geldi, iade etmek istiyorum. 500 TL.",
     "bugun": "2026-06-15",
     "beklenen": {"kapsam_ici": True, "konu": "internet_alisverisi", "zorunlu_madde_gruplari": [["TKHK-48-4", "MSY-9"]],
                  "kabul_edilebilir_maddeler": ["TKHK-68"], "basvuru_yeri": ["hakem_heyeti"],
                  "sure_kontrolu": {"tur": "cayma", "doldu_mu": False}, "eksik_bilgi_sorulmali": False,
                  "yasakli_ifadeler": [], "reddetmeli": False}}
    for i in range(1, 5)
]


def test_kota_bitince_kaydeder_ve_kaldigi_yerden_devam_eder(tmp_path, sahte_istemci, capsys):
    from app import mock

    sayac = {"olay": 0}

    def kotali(istek):
        if istek.adim == "olay_cikar":
            sayac["olay"] += 1
            if sayac["olay"] == 3:
                raise KotaBittiHatasi("günlük kota")
        return mock.yanitla(istek)

    sahte_istemci.mock_yanitlayici = kotali
    kod = run_eval.kos("v3", "dev", klasor=tmp_path, senaryolar=SENARYOLAR)
    assert kod == run_eval.KOTA_CIKIS_KODU
    assert "devam etmek için: python -m eval.run_eval --surum v3 --bolum dev" in capsys.readouterr().out
    veri = json.loads((tmp_path / "v3_dev.json").read_text(encoding="utf-8"))
    assert [v["id"] for v in veri["vakalar"]] == ["X1", "X2"]

    sahte_istemci.mock_yanitlayici = mock.yanitla
    once = sahte_istemci.sayac.istek
    assert run_eval.kos("v3", "dev", klasor=tmp_path, senaryolar=SENARYOLAR) == 0
    veri = json.loads((tmp_path / "v3_dev.json").read_text(encoding="utf-8"))
    assert [v["id"] for v in veri["vakalar"]] == ["X1", "X2", "X3", "X4"]
    assert sahte_istemci.sayac.istek - once == 2 * 4        # yalnızca kalan 2 vaka koşuldu (vaka başı 4 istek)
    assert all(v["durum"] == "tamam" and v["metrikler"]["skor"] is not None for v in veri["vakalar"])
    assert veri["ozet"]["tamam"] == 4

    once = sahte_istemci.sayac.istek
    assert run_eval.kos("v3", "dev", klasor=tmp_path, senaryolar=SENARYOLAR) == 0
    assert sahte_istemci.sayac.istek == once                 # her şey tamam: istek yok


def test_vaka_hatasi_kosuyu_durdurmaz(tmp_path, sahte_istemci):
    from app import mock

    def bozuk(istek):
        if "2. ürün" in istek.icerik:
            raise RuntimeError("beklenmeyen")
        return mock.yanitla(istek)

    sahte_istemci.mock_yanitlayici = bozuk
    assert run_eval.kos("v2", "dev", klasor=tmp_path, senaryolar=SENARYOLAR) == 0
    veri = json.loads((tmp_path / "v2_dev.json").read_text(encoding="utf-8"))
    durum = {v["id"]: v["durum"] for v in veri["vakalar"]}
    assert durum == {"X1": "tamam", "X2": "hata", "X3": "tamam", "X4": "tamam"}
    sahte_istemci.mock_yanitlayici = mock.yanitla
    run_eval.kos("v2", "dev", klasor=tmp_path, senaryolar=SENARYOLAR)       # hatalı vaka yeniden denenir
    veri = json.loads((tmp_path / "v2_dev.json").read_text(encoding="utf-8"))
    assert all(v["durum"] == "tamam" for v in veri["vakalar"])


def test_prompt_degisince_karistirmaz(tmp_path, monkeypatch):
    assert run_eval.kos("v1", "dev", klasor=tmp_path, senaryolar=SENARYOLAR[:1]) == 0
    monkeypatch.setattr(run_eval.prompts, "surum_hash", lambda s: "farkli")
    assert run_eval.kos("v1", "dev", klasor=tmp_path, senaryolar=SENARYOLAR[:1]) == 2


def test_sadece_hatalilar_ve_ek_rastgele(tmp_path):
    onceki = tmp_path / "onceki.json"
    onceki.write_text(json.dumps({"vakalar": [
        {"id": "X1", "durum": "tamam", "metrikler": {"skor": 1.0}},
        {"id": "X2", "durum": "tamam", "metrikler": {"skor": 0.5}},
        {"id": "X3", "durum": "hata"}]}), encoding="utf-8")
    secim = run_eval.vaka_secimi(SENARYOLAR, "dev", str(onceki), 1, None)
    ids = {s["id"] for s in secim}
    assert {"X2", "X3"} <= ids and len(ids) == 3


def test_held_out_onaysiz_kosulmaz(capsys):
    assert run_eval.main(["--surum", "v1", "--bolum", "test"]) == 2
    assert "held-out-onay" in capsys.readouterr().out


def test_rapor_uretir(tmp_path):
    run_eval.kos("v1", "dev", klasor=tmp_path, senaryolar=SENARYOLAR[:2])
    run_eval.kos("v3", "dev", klasor=tmp_path, senaryolar=SENARYOLAR[:2])
    veri = rapor.uret(tmp_path, SENARYOLAR)
    for ad in ("ozet.md", "ozet.csv", "ozet.json", "karsilastirma.png", "hata_ornekleri.md"):
        assert (tmp_path / ad).is_file(), ad
    md = (tmp_path / "ozet.md").read_text(encoding="utf-8")
    assert "v1" in md and "v4" in md and "recall@5" in md
    assert set(veri["surumler"]) == {"v1", "v3"}


def test_yeniden_puanla_ayni_sonucu_verir(tmp_path):
    run_eval.kos("v3", "dev", klasor=tmp_path, senaryolar=SENARYOLAR[:2])
    veri = json.loads((tmp_path / "v3_dev.json").read_text(encoding="utf-8"))
    eski = [v["metrikler"] for v in veri["vakalar"]]
    for v in veri["vakalar"]:
        v["metrikler"] = {}
    yeni = run_eval.yeniden_puanla(veri, SENARYOLAR)
    assert [v["metrikler"] for v in yeni["vakalar"]] == eski
