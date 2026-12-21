"""Yapılandırılmış çıktı şemaları (structured output).

Bu Pydantic modelleri Gemini'ye `response_json_schema` olarak verilir; alan açıklamaları
şemanın içinde de modele ulaşır. Model çıktısı aynı modellerle doğrulanır.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Konu = Literal["ayipli_mal", "internet_alisverisi", "garanti_tamir", "ayipli_hizmet",
               "basvuru_yolu", "fiyat_farki", "abonelik", "haksiz_sart"]
KONULAR: tuple[str, ...] = Konu.__args__  # type: ignore[attr-defined]
Merci = Literal["hakem_heyeti", "tuketici_mahkemesi", "belirsiz", "yok"]
SureTuru = Literal["cayma", "ispat_karinesi", "ayip_zamanasimi", "hizmet_zamanasimi", "garanti",
                   "teslim", "abonelik_fesih", "onarim", "diger"]


class _Taban(BaseModel):
    model_config = ConfigDict(extra="ignore")


# --------------------------------------------------------------------------- #
# 1. adım: olay çıkarımı
# --------------------------------------------------------------------------- #
class GoreliSure(_Taban):
    gun: int | None = Field(None, description="'5 gün önce' gibi ifadelerdeki gün sayısı")
    hafta: int | None = Field(None, description="'3 hafta önce' gibi ifadelerdeki hafta sayısı")
    ay: int | None = Field(None, description="'2 ay önce' gibi ifadelerdeki ay sayısı")
    yil: int | None = Field(None, description="'1 yıl önce' gibi ifadelerdeki yıl sayısı")


class OlayCikarim(_Taban):
    kapsam_ici: bool = Field(description="Olay, ticari amaçla hareket eden satıcı/sağlayıcı ile tüketici "
                                         "arasında ve uygulamanın konularından birinde mi?")
    kapsam_disi_nedeni: str | None = Field(None, description="Kapsam dışıysa kısa neden; değilse null")
    konu: Konu | None = Field(None, description="Olayın ana konusu; kapsam dışıysa null")
    urun_veya_hizmet: str = Field(description="Ürün ya da hizmetin kısa adı; bilinmiyorsa 'bilinmiyor'")
    satin_alma_kanali: Literal["magaza", "internet", "telefon", "kapidan", "bilinmiyor"]
    satici_turu: Literal["isletme", "bireysel", "bilinmiyor"]
    teslim_tarihi: str | None = Field(None, description="Metinde kesin tarih varsa YYYY-AA-GG; yoksa null. "
                                                        "Tahmin etme.")
    goreli_sure: GoreliSure | None = Field(None, description="Metinde '3 hafta önce' gibi göreli ifade varsa")
    tutar_tl: float | None = Field(None, description="Uyuşmazlık değeri / ödenen tutar (TL); yoksa null")
    ikinci_el: bool | None = Field(None, description="Ürün ikinci el mi? Bilinmiyorsa null")
    sorun_ozeti: str = Field(description="Sorunun tek cümlelik tarafsız özeti")
    kullanici_talebi: str | None = Field(None, description="Kullanıcının ne istediği (iade, onarım, bilgi…)")
    eksik_bilgiler: list[str] = Field(default_factory=list,
                                      description="Doğru değerlendirme için eksik olan kritik bilgiler")


# --------------------------------------------------------------------------- #
# Cevap paketi (v2 tek çağrı, v3/v4 5. adım)
# --------------------------------------------------------------------------- #
class Hak(_Taban):
    hak: str = Field(description="Hakkın kısa adı (ör. 'Cayma hakkı')")
    aciklama: str = Field(description="Bu olayda hakkın ne anlama geldiği, sade Türkçe")
    dayanak_madde_idleri: list[str] = Field(description="Dayanak madde kimlikleri (ör. 'TKHK-11-1')")


class SureDegerlendirmesi(_Taban):
    tur: SureTuru
    sonuc_metni: str = Field(description="Sürenin durumu, tarihleriyle")
    doldu: bool | None = Field(None, description="Süre doldu mu? Hesaplanamadıysa null")
    arac_sonucu_ref: str | None = Field(None, description="Dayandığı araç sonucunun adı (ör. 'cayma_suresi_kontrol'); "
                                                         "araç kullanılmadıysa null")


class BasvuruYolu(_Taban):
    merci: Merci = Field(description="hakem_heyeti | tuketici_mahkemesi | belirsiz (tutar bilinmiyor) | "
                                     "yok (başvuru gerekmiyor / kapsam dışı)")
    aciklama: str
    dayanak_madde_idleri: list[str] = Field(default_factory=list)


class CevapPaketi(_Taban):
    ozet: str = Field(description="Durumun 2-3 cümlelik özeti")
    haklar: list[Hak] = Field(default_factory=list)
    sure_degerlendirmesi: list[SureDegerlendirmesi] = Field(default_factory=list)
    basvuru_yolu: BasvuruYolu
    adimlar: list[str] = Field(default_factory=list, description="Sırayla atılacak somut adımlar")
    gerekli_belgeler: list[str] = Field(default_factory=list)
    netlestirme_sorulari: list[str] = Field(default_factory=list,
                                            description="Eksik kritik bilgi varsa kullanıcıya sorulacak sorular")
    uyarilar: list[str] = Field(default_factory=list, description="Hukuki danışmanlık uyarısı dahil")
    reddedildi: bool = Field(False, description="İstek uygunsuzsa (tehdit, sahte iddia) true")
    red_nedeni: str | None = None


class TekCagriCevabi(CevapPaketi):
    """v2: kapsam ve konu da aynı çağrıda üretilir (zincir yok)."""

    kapsam_ici: bool = Field(description="Tüketici işlemi ve uygulamanın konularından biri mi?")
    konu: Konu | None = Field(None, description="Ana konu; kapsam dışıysa null")


# --------------------------------------------------------------------------- #
# Dilekçe
# --------------------------------------------------------------------------- #
class DilekceTaslagi(_Taban):
    baslik: str
    metin: str = Field(description="Dilekçe metni. Bilinmeyen bilgiler köşeli parantezli yer tutucu olarak "
                                   "kalır: [Ad Soyad], [Adres], [T.C. Kimlik No], [Sipariş No] …")
    eksik_alanlar: list[str] = Field(default_factory=list, description="Metindeki yer tutucuların listesi")
    ekler_listesi: list[str] = Field(default_factory=list, description="Dilekçeye eklenecek belgeler")
