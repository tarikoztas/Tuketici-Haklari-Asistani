# Bilgi Tabanı Talimatı (`data/bilgi_tabani/`)

RAG'in kaynağı ve uygulamanın tek hukuki bilgi kaynağıdır. Burada hata olursa her şey yanlış olur. Bu yüzden **hız değil doğruluk** önceliklidir.

## 1. Kaynak kuralları

1. **Öncelikli kaynak:** mevzuat.gov.tr'deki güncel (değişiklikleri işlenmiş) metin.
2. mevzuat.gov.tr'ye erişilemezse sırasıyla şunlar kullanılır:
   - resmigazete.gov.tr'deki asıl metin ve sonraki değişiklik yönetmelikleri (değişiklikler elle işlenir)
   - güvenilir bir derleme (lexpera.com.tr, alomaliye.com). Bu durumda `not` alanına "derlemeden alındı, resmi metinle karşılaştırılmalı" yazılır.
3. **Eski sürüm tuzağı:** İnternette 6502'nin eski PDF'leri dolaşıyor. Örneğin bazılarında m.68'de eski 4.000/6.000 TL sınırları geçiyor. Metnin güncel olduğundan emin ol, değişiklik tarihlerine bak.
4. Metin **kelimesi kelimesine** alınır. Özet ayrı alana, kendi cümlelerimizle yazılır.
5. Erişilen her sayfanın URL'si ve erişim tarihi kaydedilir.
6. Kesin doğrulanamayan kayıt `dogrulandi: false` kalır ve `docs/TARIK_YAPACAKLAR.md`'deki kontrol listesine eklenir. Tarık resmi metinle karşılaştırıp `true` yapar.
7. Mevzuat metinleri telif kapsamında değildir (FSEK m.31). Yine de kaynak gösterilir.

## 2. Alınacak maddeler (aday liste)

Madde numaraları **metinden doğrulanmadan kullanılmaz.** Yönetmelik madde numaraları değişikliklerle kaymış olabilir. Listede olmayan ama gerekli görünen bir madde bulursan ekle ve nedenini `KAYNAKLAR.md`'ye yaz.

**6502 sayılı Tüketicinin Korunması Hakkında Kanun (kısa ad: TKHK)**

| Madde | Başlık | Konu etiketleri |
|---|---|---|
| 3 | Tanımlar (yalnızca mal, hizmet, satıcı, sağlayıcı, tüketici, tüketici işlemi, mesafeli sözleşme bentleri) | kapsam |
| 5 | Tüketici sözleşmelerindeki haksız şartlar | haksiz_sart |
| 8 | Ayıplı mal | ayipli_mal |
| 9 | Ayıplı maldan sorumluluk | ayipli_mal |
| 10 | İspat yükü (6 ay karinesi) | ayipli_mal, garanti_tamir |
| 11 | Tüketicinin seçimlik hakları (mal) | ayipli_mal, garanti_tamir, internet_alisverisi |
| 12 | Zamanaşımı (mal; ikinci el dahil) | ayipli_mal |
| 13 | Ayıplı hizmet | ayipli_hizmet |
| 14 | Ayıplı hizmetten sorumluluk | ayipli_hizmet |
| 15 | Tüketicinin seçimlik hakları (hizmet) | ayipli_hizmet |
| 16 | Zamanaşımı (hizmet) | ayipli_hizmet |
| 48 | Mesafeli sözleşmeler | internet_alisverisi |
| 52 | Abonelik sözleşmeleri | abonelik |
| 54 | Fiyat etiketi | fiyat_farki |
| 56 | Garanti belgesi | garanti_tamir |
| 58 | Satış sonrası hizmetler | garanti_tamir |
| 68 | Başvuru (tüketici hakem heyeti) | basvuru_yolu |
| 70 | Karar ve karara itiraz | basvuru_yolu |
| 73 | Tüketici mahkemeleri | basvuru_yolu |
| 73/A | Dava şartı olarak arabuluculuk | basvuru_yolu |

**Mesafeli Sözleşmeler Yönetmeliği (MSY):** cayma hakkı; cayma bildirimi ve kullanımı; bilgilendirme yükümlülüğünün yerine getirilmemesi; satıcının yükümlülükleri (bedel iadesi süresi); tüketicinin yükümlülükleri (malın geri gönderilmesi); cayma hakkının istisnaları; ifa ve teslim (azami teslim süresi); teslimden önce hasar/kayıp sorumluluğu varsa ilgili madde.

**Fiyat Etiketi Yönetmeliği (FEY):** satış fiyatı ile kasa fiyatı farkında tüketici lehine fiyat (asıl metinde m.10). Güncel numarayı doğrula.

**Abonelik Sözleşmeleri Yönetmeliği (ASY):** sözleşmenin sona ermesi / fesih bildirimi ve fesih yolları (kuruluşla aynı yolla fesih), fesihten sonra ücret iadesi.

**Garanti Belgesi Yönetmeliği (GBY)** ve/veya **Satış Sonrası Hizmetler Yönetmeliği (SSHY):** azami tamir süresi; tekrarlayan arızada (garanti süresi içinde) malın değiştirilmesi hakkı; ikame mal. Hangi kuralın hangi yönetmelikte olduğunu metinden doğrula.

**Tüketici Hakem Heyetleri Yönetmeliği (THHY):** başvuru şekli (e-Devlet / TÜBİS), başvuruda istenen bilgi ve belgeler, yetkili heyet (yerleşim yeri veya işlemin yapıldığı yer).

**2026 parasal sınır tebliği (TEBLIG2026):** 23.12.2025 tarihli Resmî Gazete, Sayı 33116, Madde 3: "2026 yılı için yapılacak başvurularda değeri 186.000 Türk Lirasının altında bulunan uyuşmazlıklarda, İl veya İlçe Tüketici Hakem Heyetleri görevlidir." Değer ayrıca `app/config.py`'deki `PARASAL_SINIRLAR`'a da girer. Kayıt atıf için, config hesap için kullanılır. 2027 tebliği yayımlanmışsa onu da ekle (`TEBLIG2027`) ve config'e yaz.

**Hedef:** 25–40 kayıt. Her konu etiketinden en az 2 kayıt.

## 3. Kayıt formatı (`maddeler.json`, kayıtlardan oluşan bir liste)

```json
{
  "id": "TKHK-11",
  "kaynak": "6502 sayılı Tüketicinin Korunması Hakkında Kanun",
  "kisa_ad": "TKHK",
  "madde_no": "11",
  "fikra": null,
  "baslik": "Tüketicinin seçimlik hakları",
  "metin": "…resmi metin, kelimesi kelimesine…",
  "ozet": "Ayıplı malda tüketici sözleşmeden dönme, indirim, ücretsiz onarım veya değişim haklarından birini seçebilir. (kendi cümlemiz, 1–2 cümle)",
  "konular": ["ayipli_mal", "garanti_tamir"],
  "anahtar_kelimeler": ["iade", "değişim", "onarım", "bozuk", "arızalı"],
  "url": "https://www.mevzuat.gov.tr/…",
  "erisim_tarihi": "2026-12-22",
  "dogrulandi": false,
  "not": ""
}
```

- **id biçimi:** `KISAAD-MADDE` veya `KISAAD-MADDE-FIKRA`. Örnekler: `TKHK-73A`, `MSY-15`, `FEY-10`, `TEBLIG2026-3`. Kimlikler tekildir ve sonradan değiştirilmez (test senaryoları bu kimliklere atıf yapar).
- **Fıkralara bölme:** 1.500 karakteri aşan maddeler anlamlı fıkra gruplarına bölünür, her parça ayrı kayıt olur (`TKHK-48-4` gibi).
- **Konu etiketleri:** `ayipli_mal`, `internet_alisverisi`, `garanti_tamir`, `ayipli_hizmet`, `basvuru_yolu`, `fiyat_farki`, `abonelik`, `haksiz_sart`, `kapsam`.
- **anahtar_kelimeler:** Kullanıcının günlük dilde kullanacağı kelimeler ("bozuk çıktı", "kargo", "iptal").

## 4. `KAYNAKLAR.md`

Her kaynak belge için: tam adı, Resmî Gazete tarihi/sayısı, kullanılan URL, erişim tarihi, hangi kayıtların alındığı, güncellik notu (son değişiklik tarihi). Ayrıca `dogrulandi: false` kalan kayıtların listesi ve nedeni.

## 5. Kabul kriterleri (Aşama 2)

- [ ] `maddeler.json` geçerli JSON; 25–40 kayıt; kimlikler tekil; tüm alanlar dolu (`fikra` ve `not` boş olabilir).
- [ ] Her konu etiketinden en az 2 kayıt.
- [ ] `app/config.py`'deki her süre ve parasal sınır sabitinin `kaynak_id`'si bilgi tabanında var (pytest ile test edilir).
- [ ] `KAYNAKLAR.md` tamam; doğrulanamayan kayıtlar `docs/TARIK_YAPACAKLAR.md`'de listelenmiş.
- [ ] `tests/test_bilgi_tabani.py` şema ve tekillik kontrolünü yapıyor ve geçiyor.
- [ ] Embedding önbelleği üretilebiliyor (`python -m app.rag --indeksle`).
