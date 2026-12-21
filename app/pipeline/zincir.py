"""v3 / v4 prompt zinciri.

Adımlar:
  1. Olay çıkarımı     (LLM, OlayCikarim şeması)
  2. Kapsam kapısı     (kod; kapsam dışıysa şablon cevap, başka LLM çağrısı yok)
  3. Bilgi getirme     (RAG, kod)
  4. Hesaplama         (LLM function calling; araçları kod çalıştırır, en fazla `arac_turu` tur)
  5. Cevap yazımı      (LLM, CevapPaketi şeması; yalnızca getirilen maddeler + araç sonuçları)
  6. Doğrulama         (kod) — v4'te hata varsa 5. adım hata listesiyle bir kez yeniden çalışır.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from pydantic import ValidationError

from app import prompts, rag, tools, validators
from app.pipeline.ortak import Iz, bugun_coz, json_metin, kapsam_disi_cevabi, kullanici_blogu, uyari_ekle
from app.schemas import CevapPaketi, OlayCikarim

KONU_ADLARI = {
    "ayipli_mal": "ayıplı mal", "internet_alisverisi": "internet alışverişi mesafeli satış cayma",
    "garanti_tamir": "garanti tamir servis", "ayipli_hizmet": "ayıplı hizmet",
    "basvuru_yolu": "başvuru yolu hakem heyeti mahkeme", "fiyat_farki": "fiyat etiketi kasa fiyatı",
    "abonelik": "abonelik fesih", "haksiz_sart": "haksız şart sözleşme",
}


@dataclass
class ZincirAyarlari:
    surum: str
    oz_duzeltme: bool = False         # v4: doğrulama hatası varsa cevabı bir kez düzelt
    arac_turu: int = 3                # hesaplama adımında en fazla kaç LLM turu
    cevap_few_shot: bool = True       # cevap_yaz + few_shot_cevap
    arac_dayanaklari: bool = False    # v4: araç sonuçlarının dayandığı maddeleri de bağlama ekle


def _olay_varsayilan(metin: str) -> dict:
    """Olay çıkarımı şemaya uymazsa kullanılan güvenli varsayılan (eksik bilgi sorulur)."""
    return OlayCikarim(kapsam_ici=True, konu=None, urun_veya_hizmet="bilinmiyor", satin_alma_kanali="bilinmiyor",
                       satici_turu="bilinmiyor", sorun_ozeti=metin.strip()[:300],
                       eksik_bilgiler=["ürün veya hizmet", "satın alma tarihi", "satın alma kanalı"]).model_dump()


def rag_sorgusu(olay: dict) -> str:
    parcalar = [KONU_ADLARI.get(olay.get("konu") or "", ""), olay.get("urun_veya_hizmet") or "",
                olay.get("sorun_ozeti") or "", olay.get("kullanici_talebi") or ""]
    return " ".join(p for p in parcalar if p and p != "bilinmiyor")


def mevzuat_blogu(sonuclar: list[rag.Sonuc]) -> str:
    satirlar = [f"[{s.id}] {s.kayit['kaynak']} m.{s.kayit['madde_no']} — {s.kayit['baslik']}\n{s.kayit['metin']}"
                for s in sonuclar]
    return "<mevzuat>\n" + "\n\n".join(satirlar) + "\n</mevzuat>"


class Zincir:
    def __init__(self, ayar: ZincirAyarlari) -> None:
        self.ayar = ayar

    # ------------------------------------------------------------------ #
    def analiz_et(self, metin: str, bugun: dt.date | str | None = None) -> dict:
        bugun = bugun_coz(bugun)
        s = self.ayar.surum
        iz = Iz(s)
        format_gecerli = True

        # 1. Olay çıkarımı
        with iz.adim("olay_cikarimi") as k:
            y = iz.c.uret(prompts.yukle(s, "olay_cikar"), f"Bugün: {bugun.isoformat()}\n{kullanici_blogu(metin)}",
                          sema=OlayCikarim, adim="olay_cikar")
            try:
                olay = OlayCikarim.model_validate(y.json).model_dump()
                k["format_gecerli"] = True
            except ValidationError as e:
                olay, format_gecerli = _olay_varsayilan(metin), False
                k.update(format_gecerli=False, hata=str(e)[:300])
            k["cikti"] = olay

        # 2. Kapsam kapısı
        with iz.adim("kapsam_kapisi", tur="kod") as k:
            k["kapsam_ici"] = bool(olay.get("kapsam_ici"))
        if not olay.get("kapsam_ici"):
            cevap = kapsam_disi_cevabi(olay.get("kapsam_disi_nedeni"))
            return self._paketle(cevap, olay, [], [], iz, format_gecerli, kb_ids=rag.kayit_sozlugu().keys(),
                                 getirilen_idler={"TKHK-3"})

        # 3. Bilgi getirme (RAG)
        with iz.adim("bilgi_getirme", tur="kod") as k:
            sorgu = rag_sorgusu(olay)
            getirilen = rag.ara(sorgu, konu=olay.get("konu"))
            k["sorgu"] = sorgu
            iz.getirilen_maddeler = [g.ozet() for g in getirilen]

        # 4. Hesaplama (tool calling)
        arac_sonuclari = self._hesapla(olay, bugun, iz)
        if self.ayar.arac_dayanaklari:
            getirilen = getirilen + self._arac_dayanaklari(arac_sonuclari, {g.id for g in getirilen}, iz)

        # 5. Cevap yazımı
        baglam = (f"Bugün: {bugun.isoformat()}\n<olay>{json_metin(olay)}</olay>\n{mevzuat_blogu(getirilen)}\n"
                  f"<arac_sonuclari>{json_metin(arac_sonuclari)}</arac_sonuclari>\n{kullanici_blogu(metin)}")
        sistem = (prompts.birlestir(s, "cevap_yaz", "few_shot_cevap") if self.ayar.cevap_few_shot
                  else prompts.yukle(s, "cevap_yaz"))
        cevap, gecerli = self._cevap_yaz(sistem, baglam, iz, "cevap_yazimi", "cevap_yaz")
        format_gecerli = format_gecerli and gecerli

        # 6. Doğrulama (+ v4 öz-düzeltme)
        kb_ids = set(rag.kayit_sozlugu())
        getirilen_idler = {g.id for g in getirilen}
        with iz.adim("dogrulama", tur="kod") as k:
            hatalar = validators.cevap_dogrula(cevap, getirilen_idler, kb_ids, arac_sonuclari)
            k["hatalar"] = [h.sozluk() for h in hatalar]
        if hatalar and self.ayar.oz_duzeltme:
            duzelt_sistem = sistem + "\n\n" + prompts.yukle(s, "duzelt")
            icerik = (baglam + f"\n<onceki_cevap>{json_metin(cevap)}</onceki_cevap>\n"
                      f"<hatalar>{json_metin([h.sozluk() for h in hatalar])}</hatalar>")
            yeni, gecerli2 = self._cevap_yaz(duzelt_sistem, icerik, iz, "oz_duzeltme", "duzelt")
            with iz.adim("dogrulama_2", tur="kod") as k:
                yeni_hatalar = validators.cevap_dogrula(yeni, getirilen_idler, kb_ids, arac_sonuclari)
                k["hatalar"] = [h.sozluk() for h in yeni_hatalar]
                k["kabul"] = gecerli2 and len(yeni_hatalar) < len(hatalar)
            if k["kabul"]:
                cevap, hatalar = yeni, yeni_hatalar
        iz.dogrulama = [h.sozluk() for h in hatalar]
        return self._paketle(cevap, olay, getirilen, arac_sonuclari, iz, format_gecerli, kb_ids, getirilen_idler)

    # ------------------------------------------------------------------ #
    def _hesapla(self, olay: dict, bugun: dt.date, iz: Iz) -> list[dict]:
        sonuclar: list[dict] = []
        gorulen: set[str] = set()
        with iz.adim("hesaplama") as k:
            k["turlar"] = 0
            for _ in range(self.ayar.arac_turu):
                icerik = (f"Bugün: {bugun.isoformat()}\n<olay>{json_metin(olay)}</olay>\n"
                          f"<onceki_sonuclar>{json_metin(sonuclar)}</onceki_sonuclar>")
                y = iz.c.uret(prompts.yukle(self.ayar.surum, "hesapla"), icerik,
                              araclar=tools.ARAC_TANIMLARI, adim="hesapla")
                k["turlar"] += 1
                yeni = 0
                for cagri in y.arac_cagrilari:
                    anahtar = cagri.ad + json_metin(sorted(cagri.argumanlar.items()))
                    if anahtar in gorulen:
                        continue
                    gorulen.add(anahtar)
                    sonuc = tools.calistir(cagri.ad, cagri.argumanlar, bugun)
                    sonuclar.append(sonuc)
                    iz.arac_cagrilari.append({"ad": cagri.ad, "argumanlar": cagri.argumanlar, "sonuc": sonuc})
                    yeni += 1
                if yeni == 0:
                    break
        return sonuclar

    @staticmethod
    def _arac_dayanaklari(arac_sonuclari: list[dict], mevcut: set[str], iz: Iz) -> list[rag.Sonuc]:
        """Araç sonuçlarının `kaynak_idler` maddelerini (RAG'de gelmediyse) bağlama ekler."""
        kayitlar = rag.kayit_sozlugu()
        ek: list[rag.Sonuc] = []
        for a in arac_sonuclari:
            for i in a.get("kaynak_idler") or []:
                if i in kayitlar and i not in mevcut:
                    mevcut.add(i)
                    ek.append(rag.Sonuc(i, 0.0, 0.0, 0.0, kayitlar[i]))
        for s in ek:
            iz.getirilen_maddeler.append(s.ozet() | {"kaynak": "arac_dayanagi"})
        return ek

    def _cevap_yaz(self, sistem: str, icerik: str, iz: Iz, adim_adi: str, llm_adim: str) -> tuple[dict, bool]:
        with iz.adim(adim_adi) as k:
            y = iz.c.uret(sistem, icerik, sema=CevapPaketi, adim=llm_adim)
            try:
                cevap = CevapPaketi.model_validate(y.json).model_dump()
                k["format_gecerli"] = True
                return cevap, True
            except ValidationError as e:
                k.update(format_gecerli=False, hata=str(e)[:300])
        bos = CevapPaketi(ozet="Cevap oluşturulamadı; lütfen sorunuzu biraz daha ayrıntılı yazıp tekrar deneyin.",
                          basvuru_yolu={"merci": "belirsiz", "aciklama": "Değerlendirilemedi."}).model_dump()
        return bos, False

    def _paketle(self, cevap: dict, olay: dict, getirilen: list, arac_sonuclari: list[dict], iz: Iz,
                 format_gecerli: bool, kb_ids, getirilen_idler) -> dict:
        arac_uyarilari = [a.get("uyari") for a in arac_sonuclari if a.get("uyari")]
        cevap["uyarilar"] = uyari_ekle(cevap.get("uyarilar"), *arac_uyarilari)
        maddeler = rag.kayit_sozlugu()
        atiflar = validators.cevaptaki_atiflar(cevap)
        sonuc = {
            "tur": "cevap_paketi",
            **cevap,
            "kapsam_ici": bool(olay.get("kapsam_ici")),
            "konu": olay.get("konu") if olay.get("kapsam_ici") else None,
            "olay": olay,
            "arac_sonuclari": arac_sonuclari,
            "maddeler": {i: {"baslik": maddeler[i]["baslik"], "kaynak": maddeler[i]["kaynak"],
                             "url": maddeler[i]["url"]} for i in atiflar if i in maddeler},
            "format_gecerli": format_gecerli,
        }
        return {"sonuc": sonuc, "iz": iz.sozluk()}
