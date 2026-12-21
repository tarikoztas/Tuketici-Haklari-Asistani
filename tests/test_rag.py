"""RAG modülü testleri (sahte embedding ile, API çağrısı yok)."""
from __future__ import annotations

import numpy as np

from app import config, rag


def test_indeks_tum_kayitlari_icerir():
    ix = rag.indeksle()
    assert len(ix.kayitlar) == len(rag.bilgi_tabani())
    assert np.allclose(np.linalg.norm(ix.vektorler, axis=1), 1.0, atol=1e-5)


def test_arama_k_ve_siralama():
    sonuclar = rag.ara("internetten aldığım ürünü iade etmek istiyorum cayma hakkı", k=5, esik=-1)
    assert len(sonuclar) == 5
    skorlar = [s.skor for s in sonuclar]
    assert skorlar == sorted(skorlar, reverse=True)


def test_konu_bonusu_uygulanir():
    sorgu = "abonelik iptal"
    bonuslu = {s.id: s for s in rag.ara(sorgu, konu="abonelik", k=40, esik=-1)}
    for s in bonuslu.values():
        beklenen = config.RAG_KONU_BONUSU if "abonelik" in s.kayit["konular"] else 0.0
        assert s.bonus == beklenen
        assert abs(s.skor - (s.benzerlik + s.bonus)) < 1e-6


def test_esik_altindakiler_atilir():
    assert rag.ara("kargo", k=5, esik=10.0) == []


def test_sahte_mod_gercek_onbellegi_degistirmez(tmp_path, monkeypatch):
    hedef = tmp_path / "embeddings.npz"
    monkeypatch.setattr(config, "EMBEDDING_ONBELLEK", hedef)
    rag.indeksle(zorla=True)
    assert not hedef.exists()


def test_embedding_metni_bicimi():
    kayit = rag.bilgi_tabani()[0]
    metin = rag.embedding_metni(kayit)
    assert kayit["baslik"] in metin and kayit["ozet"] in metin and kayit["metin"] in metin
