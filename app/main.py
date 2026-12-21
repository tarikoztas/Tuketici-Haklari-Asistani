"""FastAPI uygulaması: API uç noktaları ve statik arayüz (docs/PROJE_PLANI.md §12).

Çalıştırma: uvicorn app.main:app --reload   (anahtarsız demo için: MOCK_LLM=1)
"""
from __future__ import annotations

import datetime as dt
import json
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import config, dilekce, rag
from app.llm import KotaBittiHatasi, LLMHatasi, istemci
from app.pipeline import ACIKLAMALAR, SURUMLER, analiz_et

log = logging.getLogger("api")
STATIK = config.KOK / "static"

app = FastAPI(title="Tüketici Hakları Asistanı", version="1.0",
              description="6502 sayılı Kanun'a dayalı bilgilendirme asistanı. " + config.UYARI_METNI)


class AnalizIstegi(BaseModel):
    metin: str = Field(..., description="Kullanıcının yaşadığı tüketici sorunu")
    surum: str = "v4"
    bugun: str | None = Field(None, description="Referans tarih (YYYY-AA-GG); boşsa bugün")


class DilekceIstegi(BaseModel):
    analiz: dict
    kullanici_bilgileri: dict[str, str] | None = None
    metin: str = ""


def _hata(kod: int, mesaj: str) -> HTTPException:
    return HTTPException(status_code=kod, detail=mesaj)


@app.exception_handler(RequestValidationError)
async def _dogrulama_hatasi(_: Request, e: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": "İstek biçimi hatalı: gerekli alanları kontrol edin."})


@app.exception_handler(StarletteHTTPException)
async def _http_hatasi(_: Request, e: StarletteHTTPException) -> JSONResponse:
    """Çerçevenin İngilizce hata mesajlarını Türkçeleştirir; uygulamanın kendi mesajları aynen geçer."""
    ceviri = {"There was an error parsing the body": "İstek gövdesi okunamadı: geçerli bir JSON gönderin.",
              "Not Found": "Sayfa bulunamadı.", "Method Not Allowed": "Bu istek yöntemi desteklenmiyor."}
    return JSONResponse(status_code=e.status_code, content={"detail": ceviri.get(str(e.detail), e.detail)})


def _metni_kontrol_et(metin: str) -> str:
    metin = (metin or "").strip()
    if not metin:
        raise _hata(400, "Lütfen yaşadığınız sorunu birkaç cümleyle yazın.")
    if len(metin) > config.MAKS_GIRDI_KARAKTER:
        raise _hata(413, f"Metin çok uzun: en fazla {config.MAKS_GIRDI_KARAKTER} karakter yazabilirsiniz.")
    return metin


def _bugun(deger: str | None) -> dt.date:
    if not deger:
        return dt.date.today()
    try:
        return dt.date.fromisoformat(deger)
    except ValueError as e:
        raise _hata(400, "Tarih YYYY-AA-GG biçiminde olmalı.") from e


def _llm_hatasi(e: Exception) -> HTTPException:
    if isinstance(e, KotaBittiHatasi):
        return _hata(429, "Günlük yapay zekâ kullanım kotası doldu. Lütfen daha sonra tekrar deneyin.")
    log.exception("LLM hatası")
    return _hata(503, "Yapay zekâ servisine şu anda ulaşılamıyor. Lütfen biraz sonra tekrar deneyin.")


@app.get("/api/saglik")
def saglik() -> dict:
    c = istemci()
    return {"durum": "ok", "model": "mock" if c.mock else config.GEMINI_MODEL, "mock": c.mock,
            "uyari": config.UYARI_METNI}


@app.get("/api/surumler")
def surumler() -> dict:
    return {"varsayilan": "v4", "surumler": [{"ad": s, "aciklama": ACIKLAMALAR[s]} for s in SURUMLER]}


@app.post("/api/analiz")
def analiz(istek: AnalizIstegi) -> dict:
    metin = _metni_kontrol_et(istek.metin)
    if istek.surum not in SURUMLER:
        raise _hata(400, f"Bilinmeyen prompt sürümü: {istek.surum}")
    bugun = _bugun(istek.bugun)
    try:
        return analiz_et(metin, surum=istek.surum, bugun=bugun)
    except (KotaBittiHatasi, LLMHatasi) as e:
        raise _llm_hatasi(e) from e


@app.post("/api/dilekce")
def dilekce_uret(istek: DilekceIstegi) -> dict:
    bilgiler = {k: v for k, v in (istek.kullanici_bilgileri or {}).items() if k in dilekce.ALANLAR}
    for k, v in bilgiler.items():
        if len(v) > 300:
            raise _hata(413, f"'{k}' alanı çok uzun.")
    try:
        return dilekce.dilekce_uret(istek.analiz, bilgiler, istek.metin[: config.MAKS_GIRDI_KARAKTER])
    except dilekce.DilekceHatasi as e:
        raise _hata(422, str(e)) from e
    except (KotaBittiHatasi, LLMHatasi) as e:
        raise _llm_hatasi(e) from e


@app.get("/api/madde/{madde_id}")
def madde(madde_id: str) -> dict:
    kayit = rag.kayit_sozlugu().get(madde_id.upper())
    if not kayit:
        raise _hata(404, f"'{madde_id}' bilgi tabanında bulunamadı.")
    return kayit


@app.get("/api/degerlendirme")
def degerlendirme() -> dict:
    yol = config.SONUC_KLASORU / "ozet.json"
    if not yol.is_file():
        raise _hata(404, "Değerlendirme sonuçları henüz üretilmedi (python -m eval.run_eval --rapor).")
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


@app.get("/sonuclar/karsilastirma.png")
def grafik() -> FileResponse:
    yol = config.SONUC_KLASORU / "karsilastirma.png"
    if not yol.is_file():
        raise _hata(404, "Grafik henüz üretilmedi.")
    return FileResponse(yol, media_type="image/png")


@app.get("/")
def anasayfa() -> FileResponse:
    return FileResponse(STATIK / "index.html")


app.mount("/", StaticFiles(directory=STATIK, html=True), name="statik")
