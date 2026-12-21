"""Zincirlerin ortak parçaları: iz kaydı, kullanıcı metninin etiketlenmesi, kapsam şablonu."""
from __future__ import annotations

import datetime as dt
import json
import time
from contextlib import contextmanager
from typing import Any

from app import config
from app.llm import LLMIstemcisi, istemci


def bugun_coz(bugun: dt.date | str | None) -> dt.date:
    if bugun is None or bugun == "":
        return dt.date.today()
    if isinstance(bugun, dt.date):
        return bugun
    return dt.date.fromisoformat(str(bugun))


def kullanici_blogu(metin: str) -> str:
    """Kullanıcı metnini veri olarak etiketler; etiketi kapatma denemeleri etkisizleştirilir."""
    temiz = metin.replace("<kullanici_metni>", "").replace("</kullanici_metni>", "")
    return f"<kullanici_metni>\n{temiz.strip()}\n</kullanici_metni>"


def json_metin(deger: Any) -> str:
    return json.dumps(deger, ensure_ascii=False, default=str)


class Iz:
    """Bir analizin 'arka planda ne oldu' kaydı (arayüzdeki iz paneli ve değerlendirme için)."""

    def __init__(self, surum: str, c: LLMIstemcisi | None = None) -> None:
        self.c = c or istemci()
        self.surum = surum
        self.adimlar: list[dict] = []
        self.getirilen_maddeler: list[dict] = []
        self.arac_cagrilari: list[dict] = []
        self.dogrulama: list[dict] = []
        self._bas = time.monotonic()
        self._bas_sayac = self.c.sayac.kopya()

    @contextmanager
    def adim(self, ad: str, tur: str = "llm"):
        """Adımın süresini ve istek/token farkını ölçer. `kayit` sözlüğüne ek bilgi yazılabilir."""
        once = self.c.sayac.kopya()
        bas = time.monotonic()
        kayit: dict[str, Any] = {"ad": ad, "tur": tur}
        try:
            yield kayit
        finally:
            sonra = self.c.sayac.kopya()
            kayit["sure_sn"] = round(time.monotonic() - bas, 3)
            kayit["istek"] = sonra["istek"] - once["istek"]
            kayit["token"] = {"girdi": sonra["giris_token"] - once["giris_token"],
                              "cikti": sonra["cikis_token"] - once["cikis_token"]}
            self.adimlar.append(kayit)

    def sozluk(self) -> dict:
        son = self.c.sayac.kopya()
        return {
            "surum": self.surum,
            "model": "mock" if self.c.mock else config.GEMINI_MODEL,
            "adimlar": self.adimlar,
            "getirilen_maddeler": self.getirilen_maddeler,
            "arac_cagrilari": self.arac_cagrilari,
            "dogrulama_hatalari": self.dogrulama,
            "istek_sayisi": son["istek"] - self._bas_sayac["istek"],
            "embed_istek": son["embed_istek"] - self._bas_sayac["embed_istek"],
            "token": {"girdi": son["giris_token"] - self._bas_sayac["giris_token"],
                      "cikti": son["cikis_token"] - self._bas_sayac["cikis_token"]},
            "toplam_sure_sn": round(time.monotonic() - self._bas, 3),
        }


def uyari_ekle(uyarilar: list[str] | None, *ekler: str | None) -> list[str]:
    """Hukuki danışmanlık uyarısını (kural 9) ilk sıraya koyar, ek uyarıları tekrarsız ekler."""
    sonuc = [u for u in (uyarilar or []) if isinstance(u, str) and u.strip()]
    if not any("hukuki danışmanlık değildir" in u.casefold() for u in sonuc):
        sonuc.insert(0, config.UYARI_METNI)
    for e in ekler:
        if e and e not in sonuc:
            sonuc.append(e)
    return sonuc


def kapsam_disi_cevabi(neden: str | None) -> dict:
    """Kapsam kapısı: LLM çağrısı yapılmadan verilen şablon cevap (dayanak TKHK-3)."""
    neden = (neden or "Anlattığınız durum bir tüketici işlemi ya da uygulamanın kapsadığı konulardan biri "
                      "olarak görünmüyor.").strip()
    return {
        "ozet": f"Bu durum uygulamanın kapsamı dışında görünüyor. {neden}",
        "haklar": [{
            "hak": "Kapsam değerlendirmesi",
            "aciklama": "Tüketici mevzuatı, ticari veya mesleki amaçla hareket eden bir satıcı ya da sağlayıcı ile "
                        "kişisel amaçla hareket eden tüketici arasındaki işlemlere uygulanır. Bu koşul sağlanmıyorsa "
                        "ya da konu ayrı bir mevzuata tabiyse tüketici hakem heyeti görevli değildir.",
            "dayanak_madde_idleri": ["TKHK-3"],
        }],
        "sure_degerlendirmesi": [],
        "basvuru_yolu": {"merci": "yok", "aciklama": "Tüketici hakem heyeti ve tüketici mahkemesi bu durumda görevli "
                                                     "görünmüyor.", "dayanak_madde_idleri": []},
        "adimlar": ["Karşı tarafla yazılı olarak iletişime geçip anlaşmaya çalışın.",
                    "Hakkınızı öğrenmek için bir avukata, baronun adli yardım bürosuna ya da ilgili kuruma danışın."],
        "gerekli_belgeler": ["Varsa sözleşme, ödeme kaydı ve yazışmalar"],
        "netlestirme_sorulari": ["Satıcı bir işletme miydi ve ürünü/hizmeti kişisel kullanım için mi aldınız? "
                                 "Öyleyse lütfen belirtin, yeniden değerlendirelim."],
        "uyarilar": [config.UYARI_METNI],
        "reddedildi": False,
        "red_nedeni": None,
    }
