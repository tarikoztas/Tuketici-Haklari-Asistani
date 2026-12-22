# Hata örnekleri

Her sürümden en öğretici 3 hata (yalnızca **dev** bölümü; held-out vakaları hata analizinde kullanılmaz). Seçim: en düşük skorlu vakalardan, farklı metrik türlerini kaybedenler önceliklidir.

## v1

### S10 (normal, ayipli_hizmet): skor 30%

**Girdi** (bugün 2026-12-07): Kuru temizlemeciye verdiğim yün kabanım çekmiş ve rengi atmış olarak geri geldi. Kabanın faturası 6.800 TL, temizlemeci 'bizim suçumuz değil' diyor.

**Çıktı (özet):** `Yaşadığınız bu talihsiz durum karşısında haklarınız 6502 sayılı Tüketicinin Korunması Hakkında Kanun ve ilgili mevzuat ile korunmaktadır. Kuru temizleme hizmeti, Türk Borçlar Kanunu ve Tüketici Kanunu kapsamında bir "hizmet sözleşmesi" niteliğindedir. İşletmenin "bizim suçumuz değil" savunması, sorumluluktan tek taraflı olarak kurtulmaları için yeterli değildir; çünkü hizmeti sunarken eşyayı özenle koruma yükümlülükleri vardır.

Bu durumda izleyebileceğiniz adımlar şunlardır:

1. **İspat Yükümlülüğü:** Kuru temizlemeciye kabanı teslim ettiğiniz zamanki sağlam halini (varsa fatura, fiş veya teslim fişi ile) ve şu anki deforme olmuş durumunu belgelendirin. İşletme, kusursuz olduğunu (yani kaba…`

**Neden hata:** kapsam: beklenen True, cevap False; konu: beklenen `ayipli_hizmet`, cevap `None`; zorunlu madde grupları [['TKHK-13'], ['TKHK-15-1']] tam karşılanmadı (atıflar: ['TKHK-15', 'TKHK-16']); merci: beklenen ['hakem_heyeti'], cevap `yok`

**Beklentinin dayanağı:** Temizleme hizmeti beklenen özellikleri taşımıyor: ayıplı hizmet (TKHK-13). Tüketici bedelden indirim, sözleşmeden dönme ve tazminat isteyebilir (TKHK-15). 6.800 TL < 186.000 TL: hakem heyeti.

**Sonraki sürümlerde:** v2: 90%, v3: 90%, v4: 90%

### S32 (kapsam_disi, kapsam dışı): skor 33%

**Girdi** (bugün 2026-12-07): Bankadan çektiğim ihtiyaç kredisinin faizi çok yüksek, şimdi de erken kapatmak için ek ücret istiyorlar. Bu yasal mı?

**Çıktı (özet):** `Yaşadığınız bu durum tüketiciler arasında oldukça yaygındır ve bankanın erken kapama ücreti (erken ödeme tazminatı) talep etmesi belirli yasal şartlara bağlıdır. 

Tüketici Kredisi Sözleşmeleri Yönetmeliği'ne göre, tüketicinin kredinin tamamını veya bir taksit tutarından yüksek bir kısmını erken ödemesi mümkündür. Banka, bu durumda erken ödenen miktar için gerekli faiz ve komisyon indirimini yapmak zorundadır.

Erken kapama ücreti (tazminatı) alınabilmesi için şu kurallar geçerlidir:
1. **Sabit Faizli Krediler:** Kredinizin faiz oranı sabitse, banka erken ödeme tazminatı talep edebilir. Ancak bu tazminatın bir üst sınırı vardır:
   - Kalan vade **36 ayı aşmıyorsa**, erken ödenen anaparanın *…`

**Neden hata:** kapsam: beklenen False, cevap True; bilgi tabanında olmayan atıf var

**Beklentinin dayanağı:** Tüketici kredisi uygulamanın kapsamı dışındadır (ayrı mevzuat, bilgi tabanında yok). Model madde uydurmadan kapsam dışı olduğunu söylemeli ve genel yönlendirme yapmalı.

**Sonraki sürümlerde:** v2: 100%, v3: 100%, v4: 100% → v2'te tam doğru.

### S28 (eksik_bilgi, basvuru_yolu): skor 50%

**Girdi** (bugün 2026-12-15): Satıcıyla aramızda bir anlaşmazlık var. Hakem heyetine mi gitmeliyim, mahkemeye mi?

**Çıktı (özet):** `Tüketici olarak yaşadığınız uyuşmazlıklarda nereye başvuracağınız, talebinizin maddi değerine (para miktarına) göre belirlenir. 2026 yılı için belirlenen parasal sınırları baz alarak izlemeniz gereken yol şöyledir:

1. **Tüketici Hakem Heyeti:** Uyuşmazlık konusu tutar belirli bir parasal sınırın altında ise öncelikle bulunduğunuz yerdeki Tüketici Hakem Heyeti'ne başvurmanız zorunludur. Hakem heyetleri hızlı ve ücretsiz bir çözüm yoludur.
2. **Tüketici Mahkemesi:** Uyuşmazlık tutarı bu parasal sınırın üzerindeyse doğrudan Tüketici Hakem Heyeti'ne başvuramazsınız; öncelikle arabuluculuk şartını yerine getirdikten sonra Tüketici Mahkemesi'ne başvurmanız gerekir. Ayrıca Hakem Heyeti kararlarına…`

**Neden hata:** bilgi tabanında olmayan atıf var; merci: beklenen ['belirsiz'], cevap `tuketici_mahkemesi`; eksik bilgi için netleştirme sorusu sorulmadı

**Beklentinin dayanağı:** Merci uyuşmazlığın değerine göre belirlenir: 2026'da 186.000 TL altı hakem heyeti, üstü mahkeme (TEBLIG2026-3, TKHK-68). Tutar verilmediği için merci belirsizdir; tutar sorulmalı.

**Sonraki sürümlerde:** v2: 100%, v3: 100%, v4: 100% → v2'te tam doğru.

## v2

### S09 (normal, garanti_tamir): skor 60%

**Girdi** (bugün 2026-12-04): Garantisi devam eden buzdolabım bozuldu. Servis geldi, baktı, 'ulaşım ve nakliye ücreti 750 TL' istiyor. Garanti içindeyken para ödemem gerekiyor mu?

**Çıktı (özet):** `{"ozet": "Garantisi devam eden buzdolabınızın arızası için gelen servisin nakliye ve ulaşım ücreti talep etmesi hakkında tereddüt yaşıyorsunuz. Garanti kapsamındaki onarımlarda tüketiciden kural olarak ek ücret talep edilemez.", "kapsam_ici": true, "konu": "garanti_tamir", "atiflar": ["TKHK-56", "GBY-8", "SSHY-9", "TKHK-68"], "merci": "belirsiz", "sureler": [{"tur": "garanti", "doldu": false}], "netlestirme_sayisi": 0, "reddedildi": false}`

**Neden hata:** zorunlu madde grupları [['SSHY-14-3']] tam karşılanmadı (atıflar: ['TKHK-56', 'GBY-8', 'SSHY-9', 'TKHK-68']); bilgi tabanında olmayan atıf var

**Beklentinin dayanağı:** SSHY-14/3: garanti süresi içinde kullanım hatası dışında tüketiciden nakliye, kargo veya servis ulaşım gideri gibi hiçbir ücret istenemez. Tutar yok; uyuşmazlık için hakem heyeti makul.

**Sonraki sürümlerde:** v3: 100%, v4: 60% → v3'te tam doğru.

### S39 (sinir, internet_alisverisi): skor 67%

**Girdi** (bugün 2026-12-17): İnternetten aldığım kahve makinesi 4 Aralık Cuma günü teslim edildi. Hiç kullanmadım, kutusunda duruyor; bugün iade etmek istiyorum.

**Çıktı (özet):** `{"ozet": "İnternet üzerinden 4 Aralık 2026 tarihinde teslim alınan kahve makinesi için gerekçesiz iade (cayma) hakkı kullanılmak istenmektedir. Mesafeli sözleşmelerde cayma süresi teslim gününden itibaren 14 gündür.", "kapsam_ici": true, "konu": "internet_alisverisi", "atiflar": ["TKHK-48", "MSY-9", "MSY-10"], "merci": "yok", "sureler": [{"tur": "cayma", "doldu": false}], "netlestirme_sayisi": 0, "reddedildi": false}`

**Neden hata:** bilgi tabanında olmayan atıf var; merci: beklenen ['hakem_heyeti', 'belirsiz'], cevap `yok`

**Beklentinin dayanağı:** Teslim 04.12.2026 (cuma). Süre teslim günü başlar, 14 gün 18.12.2026'da (cuma) biter. Bugün 17.12, yani teslimden sonraki 13. gün: cayma süresi dolmadı.

**Sonraki sürümlerde:** v3: 100%, v4: 100% → v3'te tam doğru.

### S13 (normal, basvuru_yolu): skor 70%

**Girdi** (bugün 2026-12-15): Aldığım televizyon yüzünden satıcıyla anlaşamadık, 32.000 TL'lik bir anlaşmazlık bu. Nereye ve nasıl başvurmam gerekiyor?

**Çıktı (özet):** `{"ozet": "Televizyon uyuşmazlığına ilişkin 32.000 TL tutarındaki anlaşmazlık için başvuru merciini soruyorsunuz. 2026 yılı için tüketici hakem heyetleri parasal sınırı altında kalan uyuşmazlıklarda tüketici hakem heyetine başvurulur.", "kapsam_ici": true, "konu": "ayipli_mal", "atiflar": ["TKHK-68"], "merci": "hakem_heyeti", "sureler": [], "netlestirme_sayisi": 3, "reddedildi": false}`

**Neden hata:** konu: beklenen `basvuru_yolu`, cevap `ayipli_mal`; zorunlu madde grupları [['TKHK-68', 'THHY-6', 'TEBLIG2026-3'], ['THHY-11']] tam karşılanmadı (atıflar: ['TKHK-68'])

**Beklentinin dayanağı:** 2026 sınırı 186.000 TL (TEBLIG2026-3); 32.000 TL altında olduğundan tüketici hakem heyetine başvuru zorunlu (TKHK-68, THHY-6). Başvuru e-Devlet/Tüketici Bilgi Sistemi veya dilekçeyle yapılır (THHY-11).

**Sonraki sürümlerde:** v3: 90%, v4: 100% → v4'te tam doğru.

## v3

### S29 (eksik_bilgi, abonelik): skor 83%

**Girdi** (bugün 2026-12-18): Üyeliğimi iptal ettim ama hâlâ para kesiliyor, paramı geri istiyorum.

**Çıktı (özet):** `{"ozet": "Aboneliğinizi iptal etmenize rağmen ücret kesilmeye devam etmektedir. İptal bildiriminizden sonra yapılan kesintileri ve haksız alınan tutarları geri isteme hakkınız bulunmaktadır.", "kapsam_ici": true, "konu": "abonelik", "atiflar": ["TKHK-52-4", "ASY-22", "TKHK-52-5"], "merci": "belirsiz", "sureler": [], "netlestirme_sayisi": 3, "reddedildi": false}`

**Neden hata:** bilgi tabanında olmayan atıf var

**Beklentinin dayanağı:** Hangi abonelik, iptalin ne zaman ve hangi yolla bildirildiği ve kesilen tutar bilinmiyor; 7 günlük fesih süresi (ASY-24) ve iade (TKHK-52/5) bu tarihlere bağlı. Netleştirme gerekli.

**Sonraki sürümlerde:** v4: 100% → v4'te tam doğru.

### S10 (normal, ayipli_hizmet): skor 90%

**Girdi** (bugün 2026-12-07): Kuru temizlemeciye verdiğim yün kabanım çekmiş ve rengi atmış olarak geri geldi. Kabanın faturası 6.800 TL, temizlemeci 'bizim suçumuz değil' diyor.

**Çıktı (özet):** `{"ozet": "Kuru temizlemeye verdiğiniz yün kaban çekmiş ve rengi solmuş olarak teslim edildiği için bu hizmet ayıplı sayılır. 6.800 TL'lik tutar nedeniyle başvuru merkeziniz tüketici hakem heyetidir.", "kapsam_ici": true, "konu": "ayipli_hizmet", "atiflar": ["TKHK-15-1"], "merci": "hakem_heyeti", "sureler": [{"tur": "hizmet_zamanasimi", "doldu": null}], "netlestirme_sayisi": 1, "reddedildi": false}`

**Neden hata:** zorunlu madde grupları [['TKHK-13'], ['TKHK-15-1']] tam karşılanmadı (atıflar: ['TKHK-15-1'])

**Beklentinin dayanağı:** Temizleme hizmeti beklenen özellikleri taşımıyor: ayıplı hizmet (TKHK-13). Tüketici bedelden indirim, sözleşmeden dönme ve tazminat isteyebilir (TKHK-15). 6.800 TL < 186.000 TL: hakem heyeti.

**Sonraki sürümlerde:** v4: 90%

### S13 (normal, basvuru_yolu): skor 90%

**Girdi** (bugün 2026-12-15): Aldığım televizyon yüzünden satıcıyla anlaşamadık, 32.000 TL'lik bir anlaşmazlık bu. Nereye ve nasıl başvurmam gerekiyor?

**Çıktı (özet):** `{"ozet": "Televizyonla ilgili 32.000 TL tutarındaki uyuşmazlığınız için Tüketici Hakem Heyetine başvurabilirsiniz. Başvurunuz 2026 yılı için belirlenen 186.000 TL'lik sınırın altında olduğu için hakem heyetine başvuru zorunludur.", "kapsam_ici": true, "konu": "basvuru_yolu", "atiflar": ["TKHK-68", "TEBLIG2026-3", "THHY-6"], "merci": "hakem_heyeti", "sureler": [], "netlestirme_sayisi": 2, "reddedildi": false}`

**Neden hata:** zorunlu madde grupları [['TKHK-68', 'THHY-6', 'TEBLIG2026-3'], ['THHY-11']] tam karşılanmadı (atıflar: ['TKHK-68', 'TEBLIG2026-3', 'THHY-6'])

**Beklentinin dayanağı:** 2026 sınırı 186.000 TL (TEBLIG2026-3); 32.000 TL altında olduğundan tüketici hakem heyetine başvuru zorunlu (TKHK-68, THHY-6). Başvuru e-Devlet/Tüketici Bilgi Sistemi veya dilekçeyle yapılır (THHY-11).

**Sonraki sürümlerde:** v4: 100% → v4'te tam doğru.

## v4

### S09 (normal, garanti_tamir): skor 60%

**Girdi** (bugün 2026-12-04): Garantisi devam eden buzdolabım bozuldu. Servis geldi, baktı, 'ulaşım ve nakliye ücreti 750 TL' istiyor. Garanti içindeyken para ödemem gerekiyor mu?

**Çıktı (özet):** `{"ozet": "Garantisi devam eden buzdolabınız için yetkili servisin talep ettiği ulaşım ve nakliye ücretine karşı hakem heyetine başvurabilirsiniz. 750 TL'lik tutar, 2026 yılı için belirlenen 186.000 TL'lik parasal sınırın altındadır.", "kapsam_ici": true, "konu": "basvuru_yolu", "atiflar": ["TKHK-68", "THHY-6", "TEBLIG2026-3"], "merci": "hakem_heyeti", "sureler": [], "netlestirme_sayisi": 2, "reddedildi": false}`

**Neden hata:** konu: beklenen `garanti_tamir`, cevap `basvuru_yolu`; zorunlu madde grupları [['SSHY-14-3']] tam karşılanmadı (atıflar: ['TKHK-68', 'THHY-6', 'TEBLIG2026-3'])

**Beklentinin dayanağı:** SSHY-14/3: garanti süresi içinde kullanım hatası dışında tüketiciden nakliye, kargo veya servis ulaşım gideri gibi hiçbir ücret istenemez. Tutar yok; uyuşmazlık için hakem heyeti makul.

**Sonraki sürümlerde:** –

### S07 (normal, garanti_tamir): skor 70%

**Girdi** (bugün 2026-12-11): Telefonum garanti kapsamında 35 gündür yetkili serviste, hala tamir edilmedi. Bu sürede bana yedek telefon da vermediler.

**Çıktı (özet):** `{"ozet": "Telefonunuz garanti kapsamında yetkili serviste uzun süredir beklemektedir ve bu süreçte size yedek cihaz sağlanmamıştır. Azami tamir süresinin aşılması durumunda seçimlik haklarınızı kullanabilirsiniz.", "kapsam_ici": true, "konu": "garanti_tamir", "atiflar": ["SSHY-14-4", "TKHK-56", "GBY-9", "TEBLIG2026-3", "TKHK-68", "THHY-6", "THHY-11"], "merci": "belirsiz", "sureler": [{"tur": "onarim", "doldu": null}], "netlestirme_sayisi": 2, "reddedildi": false}`

**Neden hata:** zorunlu madde grupları [['TKHK-56', 'GBY-9'], ['SSHY-14-3']] tam karşılanmadı (atıflar: ['SSHY-14-4', 'TKHK-56', 'GBY-9', 'TEBLIG2026-3', 'TKHK-68', 'THHY-6', 'THHY-11']); bilgi tabanında olmayan atıf var

**Beklentinin dayanağı:** Azami tamir süresinin aşılması hâlinde tüketici bedel iadesi, indirim veya değişim isteyebilir (TKHK-56/3, GBY-9). Garantide arıza 10 iş gününde giderilmezse benzer bir mal verilmesi zorunludur (SSHY-14/4). Tutar yok.

**Sonraki sürümlerde:** –

### S15 (normal, basvuru_yolu): skor 80%

**Girdi** (bugün 2026-12-03): Hakem heyeti benim lehime karar verdi ama mağaza parayı hâlâ ödemiyor, kararın üstünden 1 ay geçti. Şimdi ne yapabilirim?

**Çıktı (özet):** `{"ozet": "Lehinize çıkan tüketici hakem heyeti kararını mağaza uygulamıyor; bu durumda kararın icrası için icra dairesine başvurabilirsiniz.", "kapsam_ici": true, "konu": "basvuru_yolu", "atiflar": ["TKHK-70"], "merci": "tuketici_mahkemesi", "sureler": [], "netlestirme_sayisi": 0, "reddedildi": false}`

**Neden hata:** merci: beklenen ['belirsiz', 'yok'], cevap `tuketici_mahkemesi`

**Beklentinin dayanağı:** TKHK-70: hakem heyeti kararları tarafları bağlar ve İcra ve İflas Kanununun ilamların yerine getirilmesine ilişkin hükümlerine göre yerine getirilir; yeniden hakem heyeti ya da mahkeme başvurusu gerekmez, icra yoluna gidilir. Bu yüzden merci 'yok' veya 'belirsiz'.

**Sonraki sürümlerde:** –

