"""Tek LLM istemcisi.

Tüm Gemini istekleri buradan geçer (CLAUDE.md kural 7):
- hız sınırlama: iki istek arasında en az `ISTEK_ARALIGI_SN` saniye,
- 429 / 5xx hatalarında bekle ve tekrar dene (sunucunun önerdiği süre ya da üstel bekleme),
- günlük kota bittiğinde `KotaBittiHatasi`,
- istek ve token sayacı,
- `MOCK_LLM=1` modunda API çağrısı yapılmaz, sahte yanıtlayıcı kullanılır.

API anahtarı yalnızca ortamdan / .env'den okunur, hiçbir yerde yazdırılmaz.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from app import config

_log = logging.getLogger("llm")


class LLMHatasi(RuntimeError):
    """LLM çağrısı tekrar denemelere rağmen başarısız oldu."""


class KotaBittiHatasi(LLMHatasi):
    """Günlük ücretsiz kota tükendi; koşu daha sonra kaldığı yerden sürdürülmeli."""


@dataclass
class AracCagrisi:
    ad: str
    argumanlar: dict[str, Any]


@dataclass
class LLMYaniti:
    metin: str = ""
    json: Any = None
    arac_cagrilari: list[AracCagrisi] = field(default_factory=list)
    giris_token: int = 0
    cikis_token: int = 0
    sure_sn: float = 0.0
    model: str = ""


@dataclass
class LLMIstegi:
    """Sahte yanıtlayıcıya verilen istek özeti."""

    adim: str
    sistem: str
    icerik: str
    sema: Any = None
    araclar: list[dict] | None = None


MockYanitlayici = Callable[[LLMIstegi], LLMYaniti]


@dataclass
class Sayac:
    istek: int = 0
    embed_istek: int = 0
    giris_token: int = 0
    cikis_token: int = 0
    tekrar_deneme: int = 0

    def kopya(self) -> dict[str, int]:
        return dict(self.__dict__)


def _sema_json(sema: Any) -> dict | None:
    """Pydantic modelini ya da sözlüğü JSON şemasına çevirir."""
    if sema is None:
        return None
    if isinstance(sema, dict):
        return sema
    if hasattr(sema, "model_json_schema"):
        return sema.model_json_schema()
    raise TypeError(f"desteklenmeyen şema türü: {type(sema)!r}")


def _mock_embed(metin: str, boyut: int = 256) -> list[float]:
    """Deterministik sözcük-karması vektörü (çevrimdışı RAG denemesi için)."""
    vektor = [0.0] * boyut
    for sozcuk in re.findall(r"\w+", metin.lower()):
        for parca in {sozcuk, sozcuk[:5]}:
            h = int(hashlib.md5(parca.encode("utf-8")).hexdigest(), 16)
            vektor[h % boyut] += 1.0
    norm = math.sqrt(sum(v * v for v in vektor)) or 1.0
    return [v / norm for v in vektor]


def _varsayilan_mock(istek: LLMIstegi) -> LLMYaniti:
    """Hiçbir sahte yanıtlayıcı kaydedilmediyse kullanılan basit yanıt."""
    if istek.sema is not None:
        return LLMYaniti(metin="{}", json={}, model="mock")
    return LLMYaniti(metin="(sahte yanıt) " + config.UYARI_METNI, model="mock")


class LLMIstemcisi:
    def __init__(self, mock: bool | None = None) -> None:
        self.mock = config.MOCK_LLM if mock is None else mock
        self.sayac = Sayac()
        self.mock_yanitlayici: MockYanitlayici = _varsayilan_mock
        if self.mock:
            from app import mock as _mock  # döngüsel içe aktarmayı önlemek için geç yükleme

            self.mock_yanitlayici = _mock.yanitla
        self._kilit = threading.Lock()
        self._son_istek = 0.0
        self._istemci = None

    # ------------------------------------------------------------------ #
    def _gemini(self):
        if self._istemci is None:
            import os

            from google import genai

            if not os.environ.get("GEMINI_API_KEY"):
                raise LLMHatasi("GEMINI_API_KEY tanımlı değil. .env dosyasını kontrol edin ya da MOCK_LLM=1 kullanın.")
            self._istemci = genai.Client()
        return self._istemci

    def _bekle(self) -> None:
        """İki istek arasındaki en az süreyi korur."""
        with self._kilit:
            gecen = time.monotonic() - self._son_istek
            kalan = config.ISTEK_ARALIGI_SN - gecen
            if kalan > 0:
                time.sleep(kalan)
            self._son_istek = time.monotonic()

    @staticmethod
    def _hata_kodu(hata: Exception) -> int | None:
        for ad in ("code", "status_code"):
            kod = getattr(hata, ad, None)
            if isinstance(kod, int):
                return kod
        m = re.match(r"\s*(\d{3})\b", str(hata))
        return int(m.group(1)) if m else None

    @staticmethod
    def _onerilen_bekleme(hata: Exception) -> float | None:
        m = re.search(r"retry(?:Delay| in)['\":\s]*([\d.]+)\s*s", str(hata), re.IGNORECASE)
        return float(m.group(1)) if m else None

    @staticmethod
    def _gunluk_kota_mi(hata: Exception) -> bool:
        return bool(re.search(r"per\s*day|PerDay|daily", str(hata), re.IGNORECASE))

    def _tekrarla(self, islem: Callable[[], Any]) -> Any:
        son_hata: Exception | None = None
        for deneme in range(config.MAKS_DENEME):
            self._bekle()
            try:
                return islem()
            except Exception as hata:  # SDK farklı hata sınıfları döndürebilir
                kod = self._hata_kodu(hata)
                if kod == 429 and self._gunluk_kota_mi(hata):
                    raise KotaBittiHatasi("Günlük ücretsiz kota bitti. Yarın kaldığı yerden devam edin.") from hata
                if kod not in (429, 500, 502, 503, 504):
                    raise LLMHatasi(f"LLM isteği başarısız: {type(hata).__name__}: {str(hata)[:300]}") from hata
                son_hata = hata
                self.sayac.tekrar_deneme += 1
                _log.warning("LLM isteği tekrar denenecek (kod=%s, deneme=%d): %s", kod, deneme + 1, str(hata)[:200])
                bekleme = self._onerilen_bekleme(hata) or config.GERI_CEKILME_TABAN_SN * (2 ** deneme)
                time.sleep(min(bekleme + 1.0, config.GERI_CEKILME_TAVAN_SN))
        if son_hata is not None and self._hata_kodu(son_hata) == 429:
            raise KotaBittiHatasi("Hız sınırı aşıldı ve tekrar denemeler tükendi.") from son_hata
        raise LLMHatasi(f"LLM isteği {config.MAKS_DENEME} denemede başarısız oldu.") from son_hata

    # ------------------------------------------------------------------ #
    def uret(
        self,
        sistem: str,
        icerik: str,
        *,
        sema: Any = None,
        araclar: list[dict] | None = None,
        adim: str = "",
        maks_token: int | None = None,
    ) -> LLMYaniti:
        """Tek bir üretim çağrısı.

        sema: Pydantic modeli ya da JSON şeması (structured output).
        araclar: function declaration sözlükleri (tool calling); model çağırmaya karar verirse
                 `arac_cagrilari` dolar. Araçları kod çalıştırır, model değil.
        """
        if self.mock:
            yanit = self.mock_yanitlayici(LLMIstegi(adim=adim, sistem=sistem, icerik=icerik, sema=sema, araclar=araclar))
            self.sayac.istek += 1
            return yanit

        from google.genai import types

        ayar: dict[str, Any] = {
            "system_instruction": sistem,
            "temperature": config.SICAKLIK,
            "max_output_tokens": maks_token or config.MAKS_CIKIS_TOKEN,
            "thinking_config": types.ThinkingConfig(thinking_level=config.THINKING_SEVIYESI),
        }
        sema_json = _sema_json(sema)
        if sema_json is not None:
            ayar["response_mime_type"] = "application/json"
            ayar["response_json_schema"] = sema_json
        if araclar:
            ayar["tools"] = [types.Tool(function_declarations=[types.FunctionDeclaration(**a) for a in araclar])]
            ayar["automatic_function_calling"] = types.AutomaticFunctionCallingConfig(disable=True)
            ayar["tool_config"] = types.ToolConfig(
                function_calling_config=types.FunctionCallingConfig(mode="AUTO")
            )

        baslangic = time.monotonic()

        def cagir():
            return self._gemini().models.generate_content(
                model=config.GEMINI_MODEL, contents=icerik, config=types.GenerateContentConfig(**ayar)
            )

        cevap = self._tekrarla(cagir)
        self.sayac.istek += 1
        yanit = LLMYaniti(sure_sn=round(time.monotonic() - baslangic, 3), model=config.GEMINI_MODEL)
        kullanim = getattr(cevap, "usage_metadata", None)
        if kullanim is not None:
            yanit.giris_token = kullanim.prompt_token_count or 0
            yanit.cikis_token = (kullanim.candidates_token_count or 0) + (getattr(kullanim, "thoughts_token_count", 0) or 0)
            self.sayac.giris_token += yanit.giris_token
            self.sayac.cikis_token += yanit.cikis_token

        parcalar = []
        try:
            parcalar = cevap.candidates[0].content.parts or []
        except (AttributeError, IndexError, TypeError):
            parcalar = []
        metinler = []
        for p in parcalar:
            if getattr(p, "function_call", None):
                fc = p.function_call
                yanit.arac_cagrilari.append(AracCagrisi(ad=fc.name, argumanlar=dict(fc.args or {})))
            elif getattr(p, "text", None) and not getattr(p, "thought", False):
                metinler.append(p.text)
        yanit.metin = "".join(metinler)
        if sema_json is not None:
            yanit.json = json_ayikla(yanit.metin)
        return yanit

    def embed(self, metinler: list[str], gorev: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
        """Metinleri embedding vektörlerine çevirir (toplu, en fazla 100'erli)."""
        if self.mock:
            self.sayac.embed_istek += 1
            return [_mock_embed(m) for m in metinler]
        from google.genai import types

        sonuc: list[list[float]] = []
        for i in range(0, len(metinler), 100):
            parca = metinler[i : i + 100]

            def cagir(parca=parca):
                return self._gemini().models.embed_content(
                    model=config.GEMINI_EMBED_MODEL,
                    # Her metin ayrı Content olmalı; düz metin listesi tek içerik sayılıp
                    # tek vektöre birleştiriliyor (Aşama 1 duman testinde görüldü).
                    contents=[types.Content(parts=[types.Part(text=m)]) for m in parca],
                    config=types.EmbedContentConfig(task_type=gorev, output_dimensionality=config.EMBED_BOYUT),
                )

            cevap = self._tekrarla(cagir)
            self.sayac.embed_istek += 1
            if len(cevap.embeddings) != len(parca):
                raise LLMHatasi(f"embedding sayısı uyuşmuyor: {len(cevap.embeddings)} != {len(parca)}")
            sonuc.extend(list(e.values) for e in cevap.embeddings)
        return sonuc


def json_ayikla(metin: str) -> Any:
    """Model çıktısından JSON nesnesini çıkarır (kod bloğu sarmalı olsa bile)."""
    if not metin:
        return None
    metin = metin.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", metin, re.DOTALL)
    if m:
        metin = m.group(1).strip()
    try:
        return json.loads(metin)
    except json.JSONDecodeError:
        bas, son = metin.find("{"), metin.rfind("}")
        if bas != -1 and son > bas:
            try:
                return json.loads(metin[bas : son + 1])
            except json.JSONDecodeError:
                return None
    return None


_ISTEMCI: LLMIstemcisi | None = None
_ISTEMCI_KILIDI = threading.Lock()


def istemci() -> LLMIstemcisi:
    """Süreç genelindeki tek istemci."""
    global _ISTEMCI
    with _ISTEMCI_KILIDI:
        if _ISTEMCI is None:
            _ISTEMCI = LLMIstemcisi()
        return _ISTEMCI


def istemciyi_ayarla(yeni: LLMIstemcisi | None) -> None:
    """Testlerde istemciyi değiştirmek için."""
    global _ISTEMCI
    with _ISTEMCI_KILIDI:
        _ISTEMCI = yeni
