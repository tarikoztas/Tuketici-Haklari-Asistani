# Bilgi Tabanı Kaynakları

`maddeler.json` uygulamanın tek hukuki bilgi kaynağıdır. 40 kayıt içerir. Her kaydın `metin` alanı resmi kaynaktan **kelimesi kelimesine** alınmıştır. `ozet` alanı bizim cümlelerimizdir ve hukuki metin yerine geçmez. Tüm erişimler **21.12.2026** tarihinde yapılmıştır. Mevzuat metinleri FSEK m.31 gereği telif kapsamında değildir, yine de her kayıtta kaynak gösterilir.

## Yöntem

1. **Kaynak:** Kanun ve yönetmelikler için mevzuat.gov.tr'deki güncel (değişiklikleri işlenmiş) konsolide metin, tebliğ için Resmî Gazete'deki asıl metin kullanıldı. Derleme sitesi kullanılmadı.
2. **Aktarım:** Metinler sayfanın HTML sürümünden programla, paragraf yapısı korunarak çıkarıldı. Elle kopyalama yapılmadı. Metinden yalnızca sayfa dipnotlarına giden bağlantı numaraları atıldı. Örneğin `(Değişik:RG-23/8/2022-31932)(1)` ifadesindeki `(1)` bir dipnot bağlantısıdır. Değişiklik notunun kendisi (`(Değişik:RG-…)`) resmi metnin parçası olduğu için korundu.
3. **Künye:** Resmî Gazete tarih ve sayıları mevzuat.gov.tr belge sayfalarındaki künye alanlarından alındı.
4. **Doğrulama:** Her kaydın her paragrafı, aynı belgenin mevzuat.gov.tr'deki PDF sürümüyle ayrıca karşılaştırıldı. Toplam 136 paragrafın 136'sı boşluk farkları dışında birebir eşleşti. Bu yüzden tüm kayıtlar `dogrulandi: true` durumundadır.
5. **Bölme:** 1.500 karakteri aşan maddeler anlamlı fıkra gruplarına bölündü (`TKHK-11-1` = 11. maddenin 1–3. fıkraları gibi). Bir maddenin yalnızca bazı fıkraları ya da bentleri alındıysa bu durum kaydın `not` alanında yazılıdır.
6. **Eski sürüm tuzağı:** TKHK m.68, 7392 sayılı Kanunla (24/3/2022) değişmiş güncel hâliyle; THHY m.6 ise 21/9/2022 tarihli yeni yönetmelikten alındı. Taban tutar "otuz bin Türk Lirası"dır ve yıllık sınır tebliğle ilan edilir. İnternette dolaşan eski metinlerdeki 4.000/6.000 TL sınırları ile 2022 tebliğindeki 10.280/15.430 TL sınırları bilgi tabanında yoktur. Bu durum `tests/test_bilgi_tabani.py` ile denetlenir.

## Kaynak belgeler

| Kısa ad | Belge | Resmî Gazete | Kullanılan URL | Alınan kayıtlar | Güncellik notu |
|---|---|---|---|---|---|
| TKHK | 6502 sayılı Tüketicinin Korunması Hakkında Kanun | 28/11/2013, 28835 | https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6502&MevzuatTur=1&MevzuatTertip=5 | TKHK-3, 5-1, 5-4, 8, 10, 11-1, 11-4, 12, 13, 15-1, 15-3, 16, 48-1, 48-4, 52-1, 52-4, 54, 56, 68, 70, 73, 73A (22) | Konsolide metin 7392 sayılı Kanun (24/3/2022) değişikliklerini içeriyor (m.48, 58, 68, 70) |
| MSY | Mesafeli Sözleşmeler Yönetmeliği | 27/11/2014, 29188 | https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=20237&MevzuatTur=7&MevzuatTertip=5 | MSY-9, 11, 12-1, 12-5, 13, 15, 16, 17 (8) | 23/8/2022 ve 24/5/2025 değişiklikleri ile Danıştay Onuncu Dairesinin 6/5/2026 tarihli iptal kararı işlenmiş |
| FEY | Fiyat Etiketi Yönetmeliği | 28/6/2014, 29044 | https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=19819&MevzuatTur=7&MevzuatTertip=5 | FEY-10 (1) | Kasa fiyatı kuralı asıl metindeki gibi m.10'da |
| ASY | Abonelik Sözleşmeleri Yönetmeliği | 24/1/2015, 29246 | https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=20480&MevzuatTur=7&MevzuatTertip=5 | ASY-22, 24 (2) | Elektronik haberleşme abonelikleri ayrı bir BTK yönetmeliğine tabi (aşağıya bakın) |
| GBY | Garanti Belgesi Yönetmeliği | 13/6/2014, 29029 | https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=19782&MevzuatTur=7&MevzuatTertip=5 | GBY-6, 9 (2) | |
| SSHY | Satış Sonrası Hizmetler Yönetmeliği | 13/6/2014, 29029 | https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=19783&MevzuatTur=7&MevzuatTertip=5 | SSHY-10-4, 14-3 (2) | 12/2/2020 değişikliği işlenmiş |
| THHY | Tüketici Hakem Heyetleri Yönetmeliği | 21/9/2022, 31960 | https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=39730&MevzuatTur=7&MevzuatTertip=5 | THHY-6, 11 (2) | 27/11/2014 tarihli eski yönetmeliğin yerini alan yeni yönetmelik |
| TEBLIG2026 | 6502 Sayılı TKHK'nin 68 inci ve THHY'nin 6 ncı Maddelerinde Yer Alan Parasal Sınırların Artırılmasına İlişkin Tebliğ | 23/12/2025, 33116 | https://www.resmigazete.gov.tr/eskiler/2025/12/20251223-5.htm | TEBLIG2026-3 (1) | 1/1/2026'da yürürlüğe girdi. 2026 sınırı 186.000 TL |

## Aday listeye göre değişiklikler ve gerekçeleri

- **Alınmayanlar:** TKHK m.9 ve m.14 (reklamla ilgili sorumluluk, konularımızın dışında), m.58 (servis yükümlülükleri, SSHY-10-4 ve SSHY-14-3 daha somut). Kayıt sayısını 40'ta tutmak için ASY m.23 ve m.25 de alınmadı, aynı kurallar TKHK-52-4'te bulunuyor.
- **Eklenenler:** MSY m.17 (teslimden önceki kayıp ve hasardan satıcının sorumluluğu, kargo hasarı senaryoları için), MSY m.16 (30 günlük azami teslim süresi ve fesihte iade), SSHY m.14 (garantide kargo ücreti istenmemesi ve 10 iş günü sonra ikame mal), TKHK m.15'in 3–4. fıkraları (hizmetin yeniden ifası için 30 iş günü).
- **Kapsam etiketi:** `kapsam` etiketli kayıtlar TKHK-3 (tüketici, satıcı, tüketici işlemi tanımları), TKHK-48-1 (mesafeli sözleşme tanımı) ve TKHK-73'tür (tüketici mahkemesinin görev alanı).
- **Azami tamir süreleri:** Ürün grubuna göre süreler SSHY'nin ekli listesinde yer alır ve bilgi tabanına alınmadı. Bu yüzden uygulama belirli bir ürün için tamir süresi hesaplamaz. Yalnızca kuralı (SSHY-10-4, GBY-9) ve 10 iş günü ikame mal yükümlülüğünü (SSHY-14-3) gösterir.

## Bilinen uyumsuzluklar ve sınırlar

- **Hakem heyeti kararına itiraz süresi:** TKHK m.70/3 "iki hafta", yeni THHY m.27/1 "on beş gün" diyor. Uygulama bu süreyi hesaplamaz. Cevaplarda yalnızca TKHK-70 atfıyla bilgi verilir.
- **Mevzuat numarası tuzakları:** mevzuat.gov.tr'de 24039 numaralı kayıt "Elektronik Haberleşme Sektörüne İlişkin Tüketici Hakları Yönetmeliği"dir (BTK), Abonelik Sözleşmeleri Yönetmeliği değildir. 39264 numaralı tebliğ ise **2022** yılının parasal sınır tebliğidir. İkisi de kullanılmadı.
- **2027 parasal sınırı:** 21/12/2026 itibarıyla 2027 tebliği Resmî Gazete'de yayımlanmamıştı (15–21 Aralık 2026 sayıları kontrol edildi). Referans tarih 2027 ve sonrasına düştüğünde uygulama son bilinen yılın sınırını kullanır ve "güncel sınırı kontrol edin" uyarısı ekler. Tebliğ yayımlanınca `TEBLIG2027-3` kaydı ve `app/config.py`'deki `PARASAL_SINIRLAR`'a tek satır eklenir.
- **Kapsam dışı mevzuat:** Elektronik haberleşme (BTK), bankacılık, paket tur ve devre tatil yönetmelikleri bilinçli olarak alınmadı. Bu konular uygulamada kapsam dışıdır.

## Doğrulanmamış kayıtlar

Yok. Tüm kayıtlar yukarıdaki yöntemle iki ayrı resmi sunumdan doğrulandı (`dogrulandi: true`). Yine de uygulama hukuki danışmanlık değildir. Kullanıcıya her madde kaynak bağlantısıyla gösterilir.
