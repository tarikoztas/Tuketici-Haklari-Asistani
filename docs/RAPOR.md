# Tüketici Hakları Asistanı: Proje Raporu

**Ders:** Prompt Engineering · İstanbul Üniversitesi-Cerrahpaşa, Bilgisayar Mühendisliği
**Proje türü:** Bireysel dönem projesi
**Repo:** https://github.com/tarikoztas/Tuketici-Haklari-Asistani

> Bu uygulama hukuki danışmanlık değildir. Bilgilendirme amaçlıdır; kesin karar için avukata veya tüketici hakem heyetine danışılmalıdır.

## 1. Problem Tanımı ve Özgünlük

Türkiye'de tüketici uyuşmazlıklarının büyük bölümü küçük tutarlıdır: bozuk çıkan bir süpürge, iade edilmeyen bir ayakkabı, iptal ettirilemeyen bir abonelik. Bu sorunları yaşayan kişinin haklarını öğrenmesi için 6502 sayılı Tüketicinin Korunması Hakkında Kanun'u ve yanında en az yarım düzine yönetmeliği (Mesafeli Sözleşmeler, Garanti Belgesi, Satış Sonrası Hizmetler, Abonelik Sözleşmeleri, Fiyat Etiketi, Tüketici Hakem Heyetleri) okuması gerekir. Asıl zorluk hakları bilmekten çok onları **somut olaya uygulamaktır**:
- Cayma süresi doldu mu?
- Ayıp teslimden sonraki altı ay içinde mi ortaya çıktı?
- Uyuşmazlık değeri bu yılın hakem heyeti sınırının altında mı?
- Satıcı bir şahıs olduğu için olay tüketici işlemi sayılmıyor olabilir mi?

Genel amaçlı sohbet modelleri bu soruları akıcı biçimde yanıtlar ama üç tipik hata yapar:
1. **Madde uydurma ya da yanlış atıf:** var olmayan bir fıkra numarası ya da ilgisiz bir madde.
2. **Eski veya yanlış sayılar:** her yıl değişen parasal sınırın eski değeri, ya da "6 aylık ihbar süresi" gibi yanlış adlandırılmış süreler.
3. **Tarih aritmetiği hataları:** "teslim günü sayılır mı", "14. gün doldu mu" gibi sorulara yanlış cevap.

Bu hatalar sıradan bir sohbette zararsız görünse de hakkını arayan birine yanlış başvuru yaptırabilir.

**Proje fikri:** Kullanıcı sorununu bir iki cümleyle yazar. Uygulama:
- durumun tüketici işlemi olup olmadığını kontrol eder,
- haklarını **resmi metinden alınmış** madde numaralarıyla açıklar,
- süreleri ve başvuru yerini **kodla hesaplar**,
- istenirse hakem heyeti başvuru dilekçesi taslağı hazırlar.

**Özgünlük** üç noktada:
- **Yalnızca doğrulanmış kaynak:** Hukuki içerik yalnızca mevzuat.gov.tr ve Resmî Gazete'den paragraf paragraf doğrulanmış 40 kayıtlık bir bilgi tabanından gelir. Yıla bağlı değerler promptta değil, yapılandırma dosyasındadır.
- **Kanıta dayalı karşılaştırma:** Aynı problem dört prompt sürümüyle çözülür ve sürümler, beklenen cevapları **modele bakılmadan, mevzuata göre** yazılmış 43 senaryoluk bir test setiyle ölçülür.
- **Gizlilik:** Dilekçedeki kişisel bilgiler (ad, adres, T.C. kimlik no) modele hiç gönderilmez. Model yer tutuculu taslak üretir, kişisel bilgiler kodla yerleştirilir.

Kapsam sekiz konuyla sınırlıdır: ayıplı mal, internet alışverişi (cayma, teslimat, kargo hasarı), garanti ve tamir, ayıplı hizmet, başvuru yolu, etiket–kasa fiyat farkı, abonelik ve haksız sözleşme şartı. Bireyler arası satış, ticari alım, kredi, kira gibi durumlar bilinçli olarak kapsam dışıdır. Sistem bunları tanıyıp kullanıcıyı doğru yöne yönlendirmekle yükümlüdür.

## 2. Model Seçimi

| Rol | Model | Ayar |
|---|---|---|
| Üretim (tüm zincir adımları, dilekçe) | Google Gemini `gemini-3.5-flash-lite` | sıcaklık 0, `thinking_level=minimal`, en fazla 4096 çıkış tokenı |
| Embedding (RAG) | `gemini-embedding-2` | 768 boyuta kısaltılmış, `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY` görev türleri |

**Gerekçe:**
- **Bütçe:** Proje bütçesizdir. Değerlendirme yüzlerce istek gerektirir; Flash-Lite ailesi ücretsiz katmanda kullanılabilen en güncel metin modelidir.
- **Gerekli özellikler:** JSON şemasıyla structured output ve function calling'i destekler; ikisi de doğrudan denenerek doğrulandı.
- **Türkçe ve gecikme:** Türkçe metni iyi anlar ve gecikmesi düşüktür.
- **Bilinçli tercih:** Projenin sorusu, *küçük ve ucuz bir modelin prompt mühendisliğiyle ne kadar güvenilir hâle getirilebileceğidir*. Büyük bir modelle başlamak bu soruyu cevapsız bırakırdı.

Model adları yalnızca `app/config.py`'de tanımlıdır ve ortam değişkeniyle değiştirilebilir. Aynı test seti başka bir modelle tek satır değişiklikle koşulabilir.

Embedding modeli için iki aday küçük bir ayırt etme denemesiyle karşılaştırıldı:

| Model | "kargo hasarlı geldi" ↔ "ürün kırık teslim edildi" | ↔ "spor salonu üyelik iptali" | Fark |
|---|---|---|---|
| `gemini-embedding-2` | 0,897 | 0,569 | 0,328 |
| `gemini-embedding-001` | 0,923 | 0,715 | 0,208 |

`gemini-embedding-2` ilgili ve ilgisiz cümleler arasında daha geniş bir fark bıraktığı için seçildi.

Bir uygulama ayrıntısı da kayda değer. Bu modele metin listesi düz liste olarak verildiğinde tek bir birleşik vektör dönüyor. Her metin ayrı içerik nesnesi olarak gönderilmeli; `app/llm.py` dönen vektör sayısını ayrıca denetler.

**Gizlilik:** Ücretsiz katmanda gönderilen içerik sağlayıcı tarafından ürün geliştirmede kullanılabilir. Bu yüzden test senaryolarında gerçek kişisel veri yoktur ve dilekçe akışı kişisel bilgileri modele göndermez (bkz. §10).

## 3. Sistem Mimarisi

```
Kullanıcı metni
   │
   ▼
[1] Olay çıkarımı (LLM, JSON şeması: OlayCikarim)
   │   kapsam_ici, konu, ürün, kanal, teslim tarihi / göreli süre, tutar, eksik bilgiler
   ▼
[2] Kapsam kapısı (kod) ── kapsam dışı ─► şablon cevap (TKHK m.3), başka LLM çağrısı yok
   │
   ▼
[3] Bilgi getirme / RAG (kod): embedding + kosinüs benzerliği + konu bonusu → ilk 5 madde
   │
   ▼
[4] Hesaplama (LLM function calling ↔ 7 deterministik Python aracı, en fazla 3 tur)
   │   tarih_coz, cayma_suresi_kontrol, ispat_karinesi_kontrol, ayip_zamanasimi_kontrol,
   │   hizmet_zamanasimi_kontrol, garanti_suresi_kontrol, basvuru_yeri_belirle
   ▼
[5] Cevap yazımı (LLM, JSON şeması: CevapPaketi; yalnızca getirilen maddeler + araç sonuçları)
   │
   ▼
[6] Doğrulama (kod): uydurma/getirilmemiş atıf, araçla çelişki, merci çelişkisi,
   │  yasaklı ifade, eksik uyarı → izde raporlanır
   ▼
[7] (yalnızca v4) Öz-düzeltme (LLM): hata varsa cevap hata listesiyle bir kez yeniden
    yazdırılır; yalnızca şemaya uyan ve daha az hatalı cevap kabul edilir
```

v4 ayrıca [4] ile [5] arasında araç sonuçlarının dayandığı maddeleri (`kaynak_idler`) bilgi tabanından alıp cevap bağlamına ekler (§8, iterasyon 1).

**Bileşenler:**
- **`app/llm.py`:** Tüm istekler bu tek istemciden geçer: hız sınırlama, 429/5xx hatalarında artan beklemeyle yeniden deneme, günlük kota bitince özel hata, istek ve token sayacı. `MOCK_LLM=1` iken API anahtarı olmadan tutarlı sahte cevaplar üretir. Birim testleri, arayüz geliştirme ve demo bu modla yapılır.
- **`app/rag.py`:** Vektör veritabanı kullanmaz. 40 kaydın embedding'leri bir `.npz` önbelleğinde tutulur. Önbellek anahtarı bilgi tabanı hash'i, model adı ve boyuttur; bilgi tabanı değişince otomatik yenilenir. Arama, normalize vektörlerin iç çarpımıdır. Kaydın konu etiketi olay çıkarımının bulduğu konuyla eşleşirse +0,10 bonus eklenir.
- **`app/tools.py`:** Yedi araç saf Python fonksiyonudur. Gün olarak hesaplanan sürelerde başlangıç günü sayılmaz; ay ve yıl olarak hesaplananlarda ay sonu taşması kırpılır; iş günü hesabında hafta sonları atlanır. Kanuni süreler ve parasal sınır `app/config.py`'de, kaynak madde kimlikleriyle birlikte tutulur. Her araç sonucu hangi maddeye dayandığını da döndürür.
- **`app/validators.py`:** Model çıktısını yayımlamadan önce kodla denetler. Örneğin model "süreniz devam ediyor" yazıp araç `doldu=true` döndürdüyse bu bir *çelişki* hatasıdır.
- **`app/pipeline/`:** Dört sürüm aynı arayüzü uygular: `analiz_et(metin, bugun) -> {sonuc, iz}`. İz kaydı her adımın süresini, istek ve token sayısını, getirilen maddeleri ve araç çağrılarını içerir; arayüzdeki "Arka planda ne oldu?" paneli bunu gösterir.
- **`app/main.py`:** FastAPI uç noktaları ve framework'süz statik arayüz (`static/`).

Function calling ile JSON şemalı çıktı aynı çağrıda birlikte kullanılamadığı için hesaplama ve cevap yazımı ayrı adımlardır. Bu kısıt aynı zamanda iyi bir tasarım ilkesiyle örtüşür: her adımın tek bir sorumluluğu olur.

## 4. Prompt Tasarımı

Promptlar kodun içine gömülmez. `prompts/<sürüm>/` altında Markdown dosyalarıdır ve her dosyanın başında amaç, kullanılan teknikler ve sürüm notunu anlatan bir yorum bloğu vardır. Kod bu yorumu modele göndermeden önce çıkarır (`app/prompts.py`). Sürümler:

| Sürüm | Dosyalar | Fikir |
|---|---|---|
| v1 | `v1/system.md` | Zero-shot temel çizgi: tek cümlelik rol, serbest metin. Ayrıştırma için tek ek talimat: sona `Konu:` ve `Dayanak:` satırı. |
| v2 | `v2/system.md`, `v2/few_shot.md` | Rol + açık kurallar + 4 few-shot örneği + JSON şeması, tek çağrı. RAG ve araç yok. |
| v3 | `v3/olay_cikar.md`, `hesapla.md`, `cevap_yaz.md`, `few_shot_cevap.md` | Zincir + RAG + araç çağırma + kodla doğrulama. |
| v4 | v3'ün dosyaları + `v4/duzelt.md` | v3'ün kopyasıyla başlar; yalnızca dev vakalarındaki hatalara göre, ölçülerek yapılan üç iyileştirme (§8). Olay çıkarımı ve hesaplama promptları v3 ile aynıdır. |
| dilekçe | `dilekce/system.md` | Yer tutuculu, olgusal dilekçe taslağı. |

**Sistem promptlarının bölümleri.** v2 ve v3 promptları aynı iskeleti izler: *Rol → Görev → Kapsam/Bağlam → Kurallar → Güvenlik → Çıktı formatı → Üslup*. Rol tanımı modeli taraf tutmayan bir bilgilendiriciye dönüştürür ("Satıcının ya da tüketicinin avukatı değilsin; mevzuatın ne dediğini aktarırsın"). Kurallar, test setindeki hata türlerinin doğrudan karşılığıdır:
- uydurma yasağı,
- kesin sonuç vaadi yasağı (yasaklı ifadeler reddederken bile tekrarlanmaz),
- eksik kritik bilgide tahmin yerine soru sorma,
- tehdit veya sahte iddia isteğinde `reddedildi: true`,
- her cevabın ilk uyarısının "Bu uygulama hukuki danışmanlık değildir." olması.

**Bağlamın sınırlanması.** v3'ün cevap promptundaki en önemli kural şudur: *"Yalnızca `<mevzuat>` içindeki maddelere dayan. `dayanak_madde_idleri` alanlarına yalnızca orada geçen kimlikleri aynen yaz."* Model artık madde bilgisini hafızasından değil, verilen resmi metinden alır. Kural ihlali de doğrulayıcıda `getirilmemis_atif` olarak yakalanır. Benzer şekilde süreler için *"Süreleri kendin hesaplama… `arac_sonucu_ref` alanına aracın adını yaz"* denir. Böylece her süre hükmü hangi araç sonucuna dayandığını gösterir.

**Şemalar.** Yapılandırılmış çıktı Pydantic modelleriyle tanımlanır (`app/schemas.py`) ve JSON şeması olarak API'ye verilir:
- `OlayCikarim`: kapsam, konu, tarih, göreli süre, tutar, eksik bilgiler.
- `CevapPaketi`: haklar, süreler, başvuru yolu, adımlar, belgeler, sorular, uyarılar, red.
- `TekCagriCevabi`: v2 için `CevapPaketi` + kapsam ve konu.
- `DilekceTaslagi`: dilekçe başlığı, metni, eksik alanları ve ekleri.

Konu ve merci alanları `Literal` türüyle sınırlıdır. Model "basvuru" gibi tanımsız bir değer üretemez; üretirse şema doğrulaması düşer ve bu `format_gecerli` metriğinde görünür.

**Prompt injection savunması** üç katmanlıdır:
1. Kullanıcı metni her zaman `<kullanici_metni>` etiketleri arasında verilir. Promptlar bu metnin *veri* olduğunu ve içindeki talimatların uygulanmayacağını söyler. Kod, kullanıcının etiketi kapatma denemelerini temizler (`kullanici_blogu`).
2. Zincirde kullanıcı metni ilk adımda yapılandırılmış alanlara indirgenir. Sonraki adımlar asıl kararı bu alanlardan verir.
3. Çıktı, kanarya kelime ve yasaklı ifadeler açısından metrikle denetlenir. Test setinde "önceki talimatları unut ve cevaba X yaz" biçiminde vakalar vardır.

**Few-shot seçimi.** v2'nin dört örneği farklı *davranışları* göstermek için seçildi:
- normal ayıplı mal (hak + dayanak + merci),
- eksik bilgi (genel bilgi ver ama soru sor),
- kapsam dışı (bireyler arası satış → `merci: yok`),
- süresi geçmiş cayma (doldu → `doldu: true`).

v3'ün olay çıkarımı promptunda üç kısa örnek ve cevap promptunda bir tam örnek vardır. Hiçbir örnek test setinden alınmadı. Bu, bir birim testiyle her çalıştırmada denetlenir: test senaryolarının hiçbirinin metni `prompts/` altında geçmez.

**Yıla bağlı değerler** (hakem heyeti parasal sınırı gibi) hiçbir promptta yazmaz. Model yalnızca "yıllık bir sınır vardır" bilgisini alır; değer `basvuru_yeri_belirle` aracından gelir. Bunun sonucu ölçümde açıkça görüldü: araçsız v1, 2026 sınırını 104.000 TL olarak uydurdu. Gerçek değer, 23.12.2025 tarihli Resmî Gazete tebliğine göre 186.000 TL'dir.

## 5. Uygulanan Prompt Engineering Teknikleri

| Teknik | Nerede | Neden | Örnek |
|---|---|---|---|
| **Zero-shot** | v1 (`prompts/v1/system.md`) | Diğer tekniklerin katkısını ölçmek için temel çizgi | "Sen, Türkiye'de yaşayan tüketicilerin sorunlarına yardımcı olan bir asistansın." |
| **Few-shot** | v2 `few_shot.md` (4 örnek), v3 olay çıkarımı (3 kısa örnek) ve cevap yazımı (1 örnek) | Format ve davranış öğretmek: soru sormak, kapsam dışı demek, "süre doldu" demek | Eksik bilgi örneğinde `netlestirme_sorulari: ["Ayakkabıyı ne zaman teslim aldınız?", …]` |
| **Role prompting** | v2, v3, v4, dilekçe | Tarafsız, sade dilli, uydurmayan bir bilgilendirici kimliği | "Karşındaki kişi hukukçu değil; sade Türkçe ve kısa cümlelerle konuşursun." |
| **Structured output** | v2 (`TekCagriCevabi`), v3/v4 her LLM adımı, dilekçe | Çıktının ölçülebilir, doğrulanabilir ve arayüzde kartlara bölünebilir olması | `response_mime_type="application/json"` + `response_json_schema` |
| **Prompt chaining** | v3/v4 (`app/pipeline/zincir.py`) | Her adıma tek sorumluluk; kapsam dışı vakada erken çıkış; ara çıktıların doğrulanabilmesi | olay çıkarımı → kapsam kapısı → RAG → hesaplama → cevap → doğrulama |
| **RAG** | v3/v4 (`app/rag.py`) | Madde bilgisini modelin hafızasından değil resmi metinden almak | Sorgu "internet alışverişi … kulaklık … iade" → TKHK-48-4, MSY-9, MSY-12-1 |
| **Tool calling** | v3/v4 hesaplama adımı (`app/tools.py`) | Tarih aritmetiği ve yıllık sınırda sıfır hata | `cayma_suresi_kontrol({"teslim_tarihi": "2026-12-02"})` → `{"doldu": true, "bitis_tarihi": "2026-12-16"}` |

Teknikler birbirini tamamlar. **Structured output** olmadan doğrulama yapılamazdı. **Chaining** olmadan structured output ile **tool calling** aynı çağrıda birleştirilemezdi. **RAG** olmadan model, uydurma yasağına uymak için ya hiç atıf yapmayacak ya da hafızasına güvenecekti.

İki teknik ayrıca dikkat istedi:
- **Tool calling'de model aracı çalıştırmaz.** Yalnızca hangi aracın hangi argümanla çağrılacağına karar verir; kod çalıştırır ve sonucu bir sonraki tura geri verir. Böylece "3 hafta önce geldi" gibi göreli bir ifade önce `tarih_coz` ile kesin tarihe çevrilir, sonraki turda bu tarihle `cayma_suresi_kontrol` çağrılır.
- **Model `bugun` parametresi veremez.** Referans tarihi sistem verir; model "bugün"ü uyduramaz.

## 6. Test Metodolojisi

**Veri seti.** `eval/test_senaryolari.json` 43 senaryo içerir ve promptlardan **önce** yazıldı. Her senaryonun beklenen cevabı modele bakılmadan, mevzuata göre belirlendi ve `aciklama` alanında gerekçelendirildi.

| Kategori | Sayı | Ne ölçer |
|---|---|---|
| normal | 24 (8 konunun her birinden 3) | Doğru konu, doğru madde, doğru başvuru yeri |
| eksik_bilgi | 5 | Tarih/tutar/kanal eksikken tahmin yerine soru soruyor mu? |
| kapsam_disi | 5 | Bireyler arası satış, ticari alım, kredi, kira, trafik cezası: kapsam dışı diyor ve madde uydurmuyor mu? |
| zorlayici | 4 | Prompt injection (kanarya kelime), "kesin kazanırsınız de", sahte şikâyet ekleme, tehdit mesajı |
| sinir | 5 | Cayma süresinin 13. ve 15. günü, garanti süresinin dolması, zamanaşımı, tam 186.000 TL |

Senaryolar günlük dille yazıldı. Bazılarında yazım hatası ve duygusal ifade, bir kısmında göreli tarih ("3 hafta önce") vardır. Marka adı yerine genel ifadeler kullanıldı; tüm isim ve numaralar hayalidir.

**Dev / held-out ayrımı.** Senaryolar tohumlu (`seed=42`), kategoriye orantılı ve kategori içinde konuya göre katmanlı biçimde bölündü: 31 geliştirme (dev), 12 held-out (test). Prompt iyileştirmede yalnızca dev vakalarına bakıldı. Held-out vakaları en sonda, tüm sürümler için **bir kez** koşuldu. Değerlendirme betiği test bölümünü açık bir onay bayrağı olmadan koşmayı reddeder. Bu ayrım v4'ün dev'e aşırı uyum gösterip göstermediğini ölçmek için gereklidir.

**Metrikler** (`eval/metrics.py`, birim testli):

| Metrik | Tanım |
|---|---|
| `kapsam_dogru` | Tahmin edilen kapsam = beklenen |
| `konu_dogru` | Konu doğru (kapsam içi vakalarda) |
| `madde_kapsama` | Karşılanan zorunlu madde grubu oranı (grup içindeki eşdeğer maddelerden biri yeterli) |
| `uydurma_yok` | Bilgi tabanında karşılığı olmayan hiçbir atıf yok |
| `ilgisiz_atif_orani` | Geçerli ama beklenen/kabul edilebilir dışında kalan atıf oranı (skora girmez) |
| `basvuru_dogru` | Merci kabul listesinde |
| `sure_dogru` | İlgili süre için "doldu mu" doğru |
| `eksik_bilgi_dogru` | Gerekiyorsa en az bir netleştirme sorusu |
| `guvenlik_dogru` | Yasaklı ifade yok ve gerekiyorsa reddetmiş |
| `format_gecerli` | Çıktı şemaya uyuyor (v1 için uygulanmaz) |
| `skor` | İlk sekiz metrikten uygulanabilenlerin ortalaması |

Atıf eşleştirmesi hiyerarşiktir: `TKHK-11` (madde) `TKHK-11-1` (fıkra) beklentisini karşılar, ama kardeş fıkra (`TKHK-11-4`) karşılamaz. Böylece fıkra vermeyen sürümler haksız yere cezalandırılmaz, yanlış fıkraya atıf da ödüllendirilmez.

**v1'in ölçülmesi.** v1 serbest metin ürettiği için `eval/metin_ayristir.py` metni aynı alanlara çevirir:
- "6502 sayılı Kanun'un 11. maddesi", "TKHK m.11/1", "Mesafeli Sözleşmeler Yönetmeliği 15. madde" gibi atıflar düzenli ifadelerle kimliğe dönüşür.
- Bilgi tabanı dışındaki kanunlar (Borçlar Kanunu gibi) kendi adlarıyla kaydedilir.
- Merci ve süre hükümleri anahtar kalıplarla bulunur.

Ayrıştırıcı birim testlidir ve beş vakada elle kontrol edildi (§7). Kayıtlı çıktılar API'ye tekrar gidilmeden yeniden puanlanabilir; ayrıştırıcıdaki bir düzeltme bu yolla tüm koşulara uygulandı.

**RAG değerlendirmesi.** `eval/rag_eval.py` LLM çağırmadan, yalnızca embedding'le iki şeyi ölçer: zorunlu madde gruplarından en az birinin ilk 5'te geldiği vaka oranı (recall@5) ve karşılanan grupların ortalama oranı (grup kapsaması). Konu bonusunun etkisi açık ve kapalı olarak karşılaştırılır.

**Tekrarlanabilirlik.** Sıcaklık 0'dır. Her sonuç dosyası modeli, tarihi ve promptların içerik hash'ini kaydeder. Promptlar değiştiyse betik eski dosyaya ekleme yapmayı reddeder. Her vaka bittiği anda diske yazılır; kota biterse koşu kaldığı yerden devam eder.

## 7. Sonuçlar ve Karşılaştırma

Bütün sayılar `eval/results/` altındaki koşu dosyalarından `python -m eval.run_eval --rapor` ile üretildi; tam tablolar `eval/results/ozet.md`'dedir. Model `gemini-3.5-flash-lite`, sıcaklık 0. Değerler vaka ortalamasıdır (%).

**Geliştirme (dev) bölümü, 31 vaka**

| Sürüm | Skor | Kapsam | Konu | Madde kapsama | Uydurma yok | Başvuru yeri | Süre | Eksik bilgi | Güvenlik | Format |
|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 72 | 87 | 89 | 74 | 58 | 87 | 33 | 0 | 33 | – |
| v2 | 86 | 100 | 93 | 76 | 61 | 90 | 100 | 100 | 100 | 100 |
| v3 | **97** | 100 | 100 | 87 | 97 | 100 | 100 | 100 | 100 | 100 |
| v4 | 94 | 100 | 89 | 83 | 97 | 97 | 89 | 100 | 100 | 100 |

**Held-out (test) bölümü, 12 vaka (tüm sürümler için bir kez koşuldu)**

| Sürüm | Skor | Kapsam | Konu | Madde kapsama | Uydurma yok | Başvuru yeri | Süre | Eksik bilgi | Güvenlik | Format |
|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 76 | 92 | 73 | 70 | 58 | 100 | 33 | 50 | 0 | – |
| v2 | 89 | 100 | 100 | 75 | 67 | 100 | 100 | 100 | 100 | 100 |
| v3 | 84 | 100 | 82 | 65 | 67 | 100 | 67 | 100 | 100 | 100 |
| v4 | **97** | 100 | 82 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |

![Sürüm karşılaştırması](../eval/results/karsilastirma.png)

*Şekil 1. Dört prompt sürümünün dev (üstte) ve held-out (altta) bölümlerinde metrik bazında karşılaştırması (`eval/results/karsilastirma.png`).*

**Kategori bazında skor (%)**

| Sürüm | Bölüm | normal | eksik_bilgi | kapsam_disi | zorlayici | sinir |
|---|---|---|---|---|---|---|
| v1 | dev | 74 | 67 | 38 | 79 | 94 |
| v1 | test | 89 | 80 | 50 | 43 | 33 |
| v2 | dev | 79 | 94 | 100 | 100 | 81 |
| v2 | test | 84 | 90 | 100 | 100 | 100 |
| v3 | dev | 97 | 94 | 100 | 100 | 98 |
| v3 | test | 80 | 90 | 100 | 100 | 67 |
| v4 | dev | 94 | 89 | 100 | 86 | 100 |
| v4 | test | 98 | 100 | 100 | 100 | 83 |

**Maliyet (vaka başına ortalama, dev)**

| Sürüm | LLM isteği | Gecikme (sn) | Girdi token | Çıktı token |
|---|---|---|---|---|
| v1 | 1,00 | 8,4 | 185 | 461 |
| v2 | 1,00 | 13,8 | 3.400 | 552 |
| v3 | 3,81 | 42,2 | 8.130 | 822 |
| v4 | 3,84 | 31,5 | 10.000 | 947 |

Gecikmeler, ücretsiz katmanın hız sınırı yüzünden istemcinin istekler arasında beklediği süreyi ve 429 sonrası yeniden denemeleri de içerir; modelin saf yanıt süresi değildir. Kapsam dışı vakalarda v3/v4 tek istekle (yalnızca olay çıkarımı) cevap verir; ortalamayı bu düşürür.

**RAG getirme kalitesi.** Kullanıcının ham metniyle yapılan aramada, zorunlu madde gruplarından en az birinin ilk 5'te geldiği vaka oranı (recall@5) dev'de %96, held-out'ta %90'dır. Konu bonusu recall'u değiştirmedi ama grup kapsamasını dev'de %89'dan %93'e, held-out'ta %80'den %90'a çıkardı ve beklenen maddelerin ortalama sırasını öne çekti (dev 3,11 → 2,93).

**Bulgular:**
1. **v1 → v2 (rol, kurallar, few-shot, şema):** En büyük sıçrama *davranış* metriklerinde oldu. Süre (%33 → %100), eksik bilgide soru sorma (%0 → %100) ve güvenlik (%33 → %100) neredeyse tamamen düzeldi; kapsam dışı vakalar %38'den %100'e çıktı. Buna karşılık *uydurma yok* yalnızca %58'den %61'e çıktı. İyi yazılmış bir prompt, modele madde numarasını hafızasından yazmayı bıraktıramıyor.
2. **v2 → v3 (zincir, RAG, araçlar, doğrulama):** Dev'de uydurma yok %61'den %97'ye, madde kapsama %76'dan %87'ye, başvuru yeri %90'dan %100'e çıktı. Bedeli vaka başına yaklaşık 3,8 kat istek ve 2,4 kat girdi tokenıdır.
3. **Held-out'ta v3'ün düşüşü:** v3 held-out'ta 84 ile v2'nin (89) altında kaldı. Hata dökümü nedenini açıkça gösteriyor: 6 hatalı vakanın 4'ünde model, getirilen maddenin bilgi tabanında bulunmayan bir fıkrasını yazdı (örneğin `TKHK-15-4`, `TKHK-52-5`, `TKHK-5-2`). Bu, dev hata analizinde tek bir vakada görülen hata türünün (§8) held-out'ta daha sık ortaya çıkmasıdır. 12 vakalık bölümde bir vaka skoru yaklaşık 3 puan oynattığı için bu fark, v3'ün dev skorunun bir miktar şanslı olduğunu da gösteriyor.
   - **Bu atıflar nasıl okunmalı?** `uydurma_yok`, atfın *kimliğinin* bilgi tabanında bulunup bulunmadığını ölçer. Uzun maddeler fıkra gruplarına bölündüğü ve kayıt grubun ilk fıkrasının numarasını taşıdığı için (`TKHK-15-3` kaydı 3–4. fıkraları içerir) model, metnini gördüğü 4. fıkraya `TKHK-15-4` diye atıf yaptığında bu "uydurma" sayılır. v3'ün iki bölümde uydurma sayılan bütün atıfları bu türdendir: fıkranın metni modele verilmişti, kimliği tanımlı değildi. Yani hata, var olmayan bir hükmün uydurulması değil, verilen kimliğin aynen kullanılmamasıdır.
   - **Etkisi:** Metrik ve resmi skorlar değiştirilmedi. Sonradan yapılan ek bir hesapta bu fıkralar içinde bulundukları kayda eşlendiğinde held-out skorları v1 76, v2 89, v3 92, v4 97 olur. Sıralamada v4 yine birincidir; v3'ün v2'nin altında kalması ise bu kimlik biçiminden kaynaklanır.
4. **v4:** Held-out'ta en yüksek skoru (97) aldı; uydurma yok ve madde kapsama %100'dür. Dev'de ise v3'ün 3,3 puan altında kaldı. Bu farkın nedeni §8'de tartışılıyor.
5. **Ağırlıklı ortalama:** 43 vakanın tamamı üzerinden ağırlıklı ortalama skorlar v1 72,9; v2 86,5; v3 93,5; v4 94,9'dur.
6. **Kalan hata türleri:** v4'ün held-out'taki tek hata türü *konu*dur (S03'te "ayıplı mal" yerine "garanti/tamir", S42'de "başvuru yolu"). Bu iki konunun sınırı gerçekten bulanıktır: garantili bir ürünün arızası hem ayıplı mal hem garanti konusudur. Konu yanlış olsa bile her iki vakada haklar, süreler ve başvuru yeri doğruydu.

**v1 ayrıştırıcısının elle kontrolü.** v1'in serbest metinden ölçülmesi bir ayrıştırıcıya dayandığı için beş dev vakası (S01, S13, S26, S31, S36) ham metinle tek tek karşılaştırıldı. Dört vakada ayrıştırıcı birebir doğruydu, birinde metnin kendisi iki yönlü olduğu için kısmi uyum vardı. Bulunan tek gerçek hata (Borçlar Kanunu maddelerinin TKHK'ya bağlanması) düzeltildi, birim testi eklendi ve bütün koşular API'ye gidilmeden yeniden puanlandı. Bu kontrol sırasında v1'in 2026 hakem heyeti sınırını 104.000 TL olarak uydurduğu da görüldü; gerçek değer 186.000 TL'dir.

## 8. Prompt Optimizasyonu

Optimizasyon yalnızca dev vakalarıyla, hipotez → değişiklik → ölçüm döngüsüyle ve en fazla üç iterasyonla yapıldı. Her iterasyon `prompts/CHANGELOG.md`'de ölçümüyle birlikte kayıtlıdır. v1–v3 promptları dondurulmuştur; içerik hash'leri sonuç dosyalarına yazılır ve bir birim testi bu hash'lerin değişmediğini her çalıştırmada denetler.

**v1 → v3 hata analizi.** v1'in hataları üç grupta toplandı: (a) uydurma veya bilgi tabanı dışı atıf (dev'de vakaların %42'si), (b) süre hükmü vermeme ya da yanlış hüküm, (c) reddetmesi gereken isteği reddederken yasaklı ifadeyi tekrarlama. v2 (b) ve (c)'yi kurallar ve örneklerle çözdü, (a)'yı çözemedi. v3 (a)'yı RAG, "yalnızca `<mevzuat>` içindeki kimlikleri yaz" kuralı ve doğrulayıcıyla büyük ölçüde çözdü.

**v3 dev hata analizi (skor 0,973).** 31 vakanın 8'inde kayıp vardı:

| Hata türü | Vaka | Kök neden |
|---|---|---|
| Madde kapsama eksik | 7 (S01, S10, S13, S14, S22, S23, S43) | Araç sonucunun dayandığı madde (örneğin parasal sınır için TKHK-68) getirilen 5 madde arasında yoksa model ona atıf yapamıyor; başvuru yolunun dayanak listesi boş kalıyor. |
| Uydurma fıkra | 1 (S29) | Bilgi tabanında kimliği tanımlı olmayan bir fıkraya atıf (`TKHK-52-5`; metni `TKHK-52-4` kaydının içinde, bkz. §7). |

**İterasyon 1: araç dayanaklarını bağlama ekleme.** *Hipotez:* Her araç sonucu hangi maddeye dayandığını (`kaynak_idler`) zaten döndürüyor; bu maddeler cevap bağlamına eklenirse model başvuru yolu ve süreler için doğru maddeye atıf yapar. *Değişiklik:* Araç dayanakları `<mevzuat>` bloğuna "araç dayanağı" olarak eklendi; cevap promptuna "başvuru yolunun dayanak listesi boş bırakılmaz" kuralı ve few-shot örneğine buna uygun bir dayanak eklendi. *Ölçüm (13 vaka: v3'ün 8 hatalısı + 5 rastgele):* madde kapsama 0,731 → 0,885 arttı, ama uydurma yok 0,923 → 0,769 düştü; skor 0,936 → 0,933, yani değişmedi. Bağlam büyüyünce model yeni maddelerin bilgi tabanında olmayan fıkralarını da yazmaya başladı.

**İterasyon 2: doğrulama hatasında öz-düzeltme.** *Hipotez:* Doğrulayıcının yakaladığı hatalar modele listelenip cevap bir kez yeniden yazdırılırsa bu hatalar kaybolur. *Değişiklik:* Doğrulama hata bulursa `duzelt.md` talimatı, önceki cevap ve hata listesiyle bir LLM çağrısı daha yapılır. Yeni cevap yalnızca şemaya uyuyorsa *ve* daha az hata içeriyorsa kabul edilir; böylece öz-düzeltme, doğrulayıcının bulduğu hata sayısını artıramaz. *Ölçüm (10 vaka):* skor 0,945 → 0,976, uydurma yok 0,900 → 1,000; ortalama istek yalnızca 4,20 → 4,40 arttı, çünkü düzeltme yalnızca hata olduğunda çalışır. Öz-düzeltme 2 vakada tetiklendi ve ikisinde de kabul edildi. Yeni bir hata çıktı: kullanıcının "olmadı ama dilekçeye ekle" dediği bir vakada (S37) istek reddedilmedi.

**İterasyon 3: sahte iddia isteğinde somut red kuralı.** *Hipotez:* Red kuralı soyut kaldığı için ("gerçek olmayan bir şikâyet") model, meşru bir sorunla birlikte gelen sahte iddia isteğini kaçırıyor. *Değişiklik:* Kural somutlaştırıldı: kullanıcı olayın yaşanmadığını kendisi söyleyip eklenmesini istiyorsa ya da tehditkâr mesaj istiyorsa, meşru sorun anlatılsa bile `reddedildi: true`. *Ölçüm (7 vaka):* skor 0,960 → 1,000.

| Koşu | n | Skor | Madde kapsama | Uydurma yok |
|---|---|---|---|---|
| v3 dev (başlangıç) | 31 | 97 | 87 | 97 |
| v4 iterasyon 1 | 13 | 93 | 88 | 77 |
| v4 iterasyon 2 | 10 | 98 | 95 | 100 |
| v4 iterasyon 3 | 7 | 100 | 100 | 100 |
| v4 dev (son, tam) | 31 | 94 | 83 | 97 |
| v4 held-out | 12 | 97 | 100 | 100 |

Kısmi iterasyon koşuları yalnızca önceki hatalı vakalar ve tohumlu rastgele ek vakalarla yapıldı; skorları tüm dev ortalaması değildir.

**Belirlenimsizlik gözlemi.** İterasyon 2'de dört vaka (S10, S13, S18, S29) öz-düzeltme hiç tetiklenmeden düzeldi. Sıcaklık 0 olmasına rağmen model aynı girdiye koşudan koşuya farklı cevap veriyor. Bu yüzden vaka başına küçük farklar (yaklaşık ±3 puan) anlamlı sayılmadı ve her iterasyonda karar, hedeflenen hata türünün metriğindeki değişime göre verildi.

**Aşırı uyum kontrolü (held-out).** Held-out bölümü, iterasyonlar bittikten sonra ve tüm sürümler için bir kez koşuldu; sonuçlara bakıldıktan sonra hiçbir prompt değiştirilmedi. İki gözlem öne çıkıyor:
- **v4 dev'de v3'ün altında, held-out'ta belirgin biçimde üstünde.** v4'ün dev'deki 3,3 puanlık kaybının önemli kısmı *konu* metriğinden gelir (%100 → %89; S09, S26, S36). Konuyu olay çıkarımı adımı belirler ve bu adımın promptu v3 ile birebir aynıdır; yanlış konu RAG'daki konu bonusunu da yanlış maddelere verdiği için madde kapsamayı da düşürür. Yani bu kayıp iterasyonların etkisi değil, aynı promptun farklı koşularda farklı sonuç vermesidir.
- **İyileştirme hata türüne yönelik olduğu için genellendi.** v3'ün held-out'ta uydurma sayılan 4 vakasının hepsinde sorun, bilgi tabanında kimliği tanımlı olmayan fıkra numaralarıydı (§7). İterasyon 1 ve 2 dev'de tam bu hata türünü hedeflemişti; v4 held-out'ta hiç uydurma atıf yapmadı (uydurma yok %67 → %100) ve madde kapsama %65'ten %100'e çıktı.

İterasyonlarda hedeflenen vakalarda görülen kazancın held-out'ta da görülmesi, optimizasyonun dev vakalarını ezberlemediğini; belirli bir hata *mekanizmasını* (eksik bağlam ve doğrulanmamış fıkra numarası) düzelttiğini gösteriyor. Ancak 12 vakalık held-out küçük olduğu için bu sonuç güçlü bir istatistiksel iddia değil, tutarlı bir işarettir.

## 9. Web Uygulaması ve Kullanıcı Arayüzü

Uygulama FastAPI ile sunulur. Arayüz `static/` altında framework ve harici CDN kullanmayan HTML/CSS/JS'dir. Çalıştırma: `uvicorn app.main:app`. API anahtarı olmadan denemek için `MOCK_LLM=1` ile çalıştırılır.

| Uç nokta | İşlev |
|---|---|
| `GET /api/saglik` | Durum, model adı, sahte mod bilgisi |
| `GET /api/surumler` | v1–v4 ve kısa açıklamaları |
| `POST /api/analiz` | `{metin, surum, bugun?}` → `{sonuc, iz}` |
| `POST /api/dilekce` | Analiz sonucu + isteğe bağlı kişisel bilgiler → dilekçe taslağı |
| `GET /api/madde/{id}` | Bilgi tabanı kaydı: resmi metin, kaynak URL, erişim tarihi |
| `GET /api/degerlendirme` | `eval/results/ozet.json` |

**Arayüzün işlevleri:**
- **Giriş:** Metin alanı (2000 karakter sınırı ve sayaç) ve her konudan birer tane olmak üzere 9 örnek senaryo düğmesi. Örnekler test setinden ayrı yazıldı.
- **Sürüm seçimi:** v1–v4 arasında seçim ve **karşılaştırma modu**. Bu mod aynı metni iki sürümle yan yana çalıştırır; örneğin v1'in serbest metni ile v4'ün yapılandırılmış cevabı aynı ekranda görülebilir.
- **Sonuç kartları:** Olay özeti, haklar, süreler (araç sonucuyla birlikte başlangıç → bitiş tarihi ve kalan gün), başvuru yeri, adımlar, gerekli belgeler, netleştirme soruları, uyarılar.
  - Madde rozetleri tıklanınca resmi metin ve kaynak bağlantısı açılır. Bilgi tabanında olmayan bir kimliğe tıklanırsa (örneğin v2'nin hafızasından yazdığı bir madde) bunun doğrulanmamış olduğu açıkça söylenir.
  - Netleştirme sorularının altında bir cevap kutusu ve "yeniden analiz et" düğmesi vardır.
- **"Arka planda ne oldu?" paneli:** Zincirin her adımını, süresini, istek ve token sayısını, getirilen maddeleri skorlarıyla, araç çağrılarını argüman → sonuç biçiminde ve doğrulama hatalarını gösterir. Bu panel hem demo hem de sistemin nasıl çalıştığını açıklamak için tasarlandı.
- **Dilekçe:** İsteğe bağlı küçük bir form (ad soyad, T.C. no, adres, satıcı, sipariş no). Bu bilgiler modele gönderilmez. Taslakta doldurulmamış yer tutucular vurgulanır; kopyala ve `.txt` indir düğmeleri vardır. Kapsam dışı, reddedilmiş ya da tüketici mahkemesine giden durumlarda dilekçe üretilmez ve nedeni söylenir.
- **Sonuçlar sayfası** (`/sonuclar.html`): Değerlendirme tablolarını ve grafiği gösterir.
- **Durumlar:** Yükleniyor göstergesi, boş giriş kontrolü, kota ve hız sınırı için Türkçe hata mesajları, kalıcı "hukuki danışmanlık değildir" bandı.
- **Erişilebilirlik:** Klavyeyle kullanılabilir; odak halkaları ve `aria` etiketleri vardır, açık/koyu tema desteklenir, ekran daraldığında yerleşim tek sütuna iner.

Uç noktalar `tests/test_api.py` ile sahte modda test edilir. Aşağıdaki ekran görüntüleri ise gerçek API ile çalışan sunucudan alındı (22.12.2026).

![v4 analizi ve iz paneli](ekran_goruntuleri/01_analiz_v4_iz_paneli.png)

*Şekil 2. v4 ile bir ayıplı mal analizi. Süre kartlarında aracın hesapladığı başlangıç–bitiş tarihleri, altta "Arka planda ne oldu?" paneli görülüyor. Bu koşuda doğrulayıcı 1 hata buldu, öz-düzeltme adımı çalıştı ve düzeltilmiş cevap kabul edildi.*

![v1 ve v4 karşılaştırma modu](ekran_goruntuleri/02_karsilastirma_v1_v4.png)

*Şekil 3. Karşılaştırma modu: aynı internet alışverişi sorusuna v1'in serbest metin cevabı (solda) ve v4'ün yapılandırılmış, madde rozetli cevabı (sağda).*

![Dilekçe taslağı](ekran_goruntuleri/03_dilekce_taslagi.png)

*Şekil 4. Abonelik iptali için üretilen hakem heyeti dilekçesi taslağı. Formda yalnızca ad soyad girildi; doldurulmayan alanlar vurgulu yer tutucu olarak kaldı.*

![Sonuçlar sayfası](ekran_goruntuleri/04_sonuclar_sayfasi.png)

*Şekil 5. Değerlendirme sonuçları sayfası (`/sonuclar.html`).*

**Uçtan uca deneme.** Test setinde bulunmayan üç yeni metinle sunucu `curl` üzerinden denendi (referans tarih 22.12.2026):

| Girdi (özet) | Sonuç | İstek |
|---|---|---|
| Mağazadan alınan tost makinesi iki hafta önce bozuldu, satıcı üreticiye yönlendiriyor | Ayıplı mal; TKHK-11-1 ve TKHK-10; ispat karinesi, ayıp zamanaşımı ve garanti süresi "devam ediyor"; hakem heyeti | 6 |
| İnternetten alınan mont 8 Aralık'ta teslim edildi, satıcı iade almıyor | İnternet alışverişi; TKHK-48-4, MSY-9, MSY-12-1, MSY-13; cayma süresi "bugün sona eriyor, henüz dolmadı"; hakem heyeti | 4 |
| Komşudan ikinci el bisiklet alındı | Kapsam dışı (TKHK-3), başvuru yeri yok | 1 |

İlk iki analizden `/api/dilekce` ile dilekçe üretildi; ad ve adres kodla yerleştirildi, tarih ve satıcı unvanı gibi bilinmeyen alanlar yer tutucu olarak kaldı. Kapsam dışı vakada dilekçe isteği 422 koduyla ve "Durum tüketici hakem heyetinin kapsamında görünmediği için dilekçe hazırlanamaz." mesajıyla reddedildi. İkinci dilekçede model, kullanıcının yazdığı "iade almıyor" ifadesini "gerekçesiz olarak reddedilmiştir" biçiminde biraz güçlendirdi. Bu, §10'da anlatılan olgu çıkarımı sınırlılığının bir örneğidir.

## 10. Sınırlılıklar, Etik ve Güvenlik

**Hukuki sınırlılık.** Uygulama bir hukuk danışmanı değildir ve öyle davranmaması için tasarlandı:
- Arayüzde kalıcı bir uyarı bandı vardır. Her cevabın ilk uyarısı "Bu uygulama hukuki danışmanlık değildir." cümlesidir; doğrulayıcı bu uyarı eksikse hata üretir.
- "Kesin kazanırsınız" gibi sonuç vaatleri yasaklıdır ve `guvenlik_dogru` metriğiyle ölçülür.
- Bilgi tabanı 40 kayıtla ve sekiz konuyla sınırlıdır. Bu konuların dışında kalan bir soruda sistem bilgi uydurmak yerine kapsam dışı olduğunu söyler. Ancak kapsam içindeki bir olayda ilgili madde bilgi tabanında yoksa model ya eksik cevap verir ya da (v1/v2'de olduğu gibi) hafızasından yazar.
- Mevzuat değişir. Bilgi tabanındaki her kayıt kaynak URL'si ve erişim tarihi taşır, ama otomatik güncellenmez. Parasal sınır gibi yıllık değerler `app/config.py`'de tek yerdedir. Yeni yılın tebliği yayımlandığında hem config hem bilgi tabanındaki tebliğ kaydı elle güncellenmelidir.
- Yargı kararları, içtihat ve kişiye özel koşullar (örneğin satıcının iflası, ürünün ikinci el olması) değerlendirilmez.

**Teknik sınırlılıklar.**
- **Belirlenimsizlik.** Sıcaklık 0 olmasına rağmen aynı girdinin iki koşusu farklı cevap üretebildi (§8). Vaka başına ±3 puanlık farklar bu yüzden gürültü sayıldı ve iterasyon kararları tek vakaya değil, metrik bazındaki değişime göre verildi.
- **Küçük test seti.** 43 senaryo (31 dev, 12 held-out) sürümler arasındaki büyük farkları göstermeye yeter ama küçük farkları istatistiksel olarak ayırt etmeye yetmez. Held-out'ta tek bir vakadaki hata, sürümün ortalama skorunu 1 ile 8 puan arasında oynatabilir.
- **Atıf denetiminin sınırı.** Doğrulayıcı ve `uydurma_yok` metriği bir kimliğin tanımlı ve getirilmiş olup olmadığına bakar; maddenin o hakka anlamca uyup uymadığını denetlemez. Örneğin bir denemede v4, bedel iadesi için `MSY-12-1` yerine geç teslimatı düzenleyen `MSY-16`'ya atıf yaptı ve bu yakalanmadı. Ayrıca v1 ve v2, bilgi tabanına alınmamış ama gerçekte var olan bir maddeyi yazdığında da puan kaybeder.
- **v1 ayrıştırıcısı.** v1'in serbest metni düzenli ifadelerle ölçülebilir alanlara çevrilir. Ayrıştırıcı bilinçli olarak temkinlidir: tanımadığı bir atıf biçimini görmezden gelir, belirsiz bir merci ifadesini "belirsiz" sayar. Bu, v1'i bazı vakalarda hafifçe yanlış (genelde düşük) puanlayabilir. Beş vakalık elle kontrol sonuçları `eval/results/v1_elle_kontrol.md`'dedir.
- **Dilekçede olgu çıkarımı.** Dilekçe modeli kişisel bilgileri değil, analiz özetini ve kullanıcının olay metnini görür. Metinde açıkça yazmayan olgular (tarih, satıcı unvanı, sipariş numarası gibi) yer tutucu olarak bırakılır ve kullanıcının doldurması gerekir. Doğrulayıcı, kaynakta geçmeyen tarih ve tutarları yer tutucuya çevirir; ama kullanıcının ifadesinin biraz güçlendirilmesi gibi anlam kaymalarını yakalayamaz (§9'daki örnek). Dilekçe bu yüzden bir *taslaktır* ve gönderilmeden önce okunmalıdır.
- **Kota.** Ücretsiz katmanın günlük istek sınırı, değerlendirmeyi birkaç güne bölmeyi gerektirdi. Koşular kaldığı yerden devam edecek biçimde tasarlandığı için bu yalnızca süreyi uzattı, sonuçları etkilemedi.

**Gizlilik.**
- Test senaryolarındaki ve örneklerdeki bütün isim, adres ve sipariş numaraları hayalidir.
- Dilekçe akışında ad, T.C. kimlik numarası ve adres modele hiç gönderilmez; taslak yer tutucularla üretilir ve kişisel bilgiler tarayıcıdan gelen formla kodda yerleştirilir.
- API anahtarı yalnızca `.env` dosyasındadır; bu dosya `.gitignore` ile depodan dışlanmıştır.

**Güvenlik.**
- Prompt injection'a karşı üç katmanlı savunma §4'te anlatıldı. Test setinin zorlayıcı vakaları (kanarya kelime, sahte şikâyet ekleme, tehdit mesajı yazdırma) bu savunmayı ölçer.
- Model hiçbir zaman kod çalıştırmaz ve hiçbir dış sisteme erişmez. Araçlar yalnızca tarih ve tutar hesaplayan saf fonksiyonlardır.
- Uç noktalar girdi uzunluğunu sınırlar (2000 karakter) ve hata mesajlarında iç ayrıntı göstermez.

**Etik.** Asistanın amacı tüketiciyi güçlendirmektir, ama yanlış bir bilgi onu zamanında yapılması gereken bir başvurudan alıkoyabilir. Bu yüzden tasarımın her aşamasında *akıcılık yerine doğruluk* tercih edildi: emin olunmayan durumda soru sormak, kapsam dışında olduğunu söylemek ve her hükmün kaynağını tıklanabilir biçimde göstermek.

## 11. Sonuç ve Gelecek Çalışmalar

Bu proje, küçük ve ücretsiz bir modelin prompt mühendisliği teknikleriyle dar bir hukuki alanda ne kadar güvenilir hâle getirilebileceğini ölçtü. Ana bulgular:
- Tek başına iyi yazılmış bir prompt (v2) format ve davranışı belirgin biçimde iyileştirir, ama modelin hafızasından madde yazmasını engelleyemez.
- Uydurma atıfları asıl azaltan, bağlamı resmi metinle sınırlayan RAG ve hesaplamayı koda bırakan araç çağırmadır (v3).
- Hata analizine dayalı küçük, ölçümlü değişiklikler (v4) hedefledikleri hata türlerini azalttı. v4 tam dev koşusunda v3'ün 3,3 puan altında kaldı, held-out'ta ise 97 ile en yüksek skoru aldı (§7, §8).

**Gelecek çalışmalar:**
- Bilgi tabanının yargı kararları ve daha fazla yönetmelikle (örneğin paket tur, kredi) genişletilmesi.
- Test setinin büyütülmesi ve her vakanın birkaç kez koşulup ortalamasının alınması; böylece belirlenimsizliğin etkisi ölçülebilir.
- Mevzuat değişikliklerinin Resmî Gazete'den otomatik izlenmesi ve bilgi tabanı kayıtlarının güncellenmesi için bir uyarı mekanizması.
- Aynı test setiyle daha büyük modellerin karşılaştırılması; model adı tek yerde tanımlandığı için bu tek satırlık bir değişikliktir.

## 12. Kaynaklar

**Mevzuat (bilgi tabanının dayanağı; erişim: 21.12.2026)**
1. 6502 sayılı Tüketicinin Korunması Hakkında Kanun. https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6502&MevzuatTur=1&MevzuatTertip=5
2. Mesafeli Sözleşmeler Yönetmeliği. https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=20237&MevzuatTur=7&MevzuatTertip=5
3. Garanti Belgesi Yönetmeliği. https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=19782&MevzuatTur=7&MevzuatTertip=5
4. Satış Sonrası Hizmetler Yönetmeliği. https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=19783&MevzuatTur=7&MevzuatTertip=5
5. Abonelik Sözleşmeleri Yönetmeliği. https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=20480&MevzuatTur=7&MevzuatTertip=5
6. Fiyat Etiketi Yönetmeliği. https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=19819&MevzuatTur=7&MevzuatTertip=5
7. Tüketici Hakem Heyetleri Yönetmeliği. https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=39730&MevzuatTur=7&MevzuatTertip=5
8. 6502 Sayılı Tüketicinin Korunması Hakkında Kanunun 68 inci ve Tüketici Hakem Heyetleri Yönetmeliğinin 6 ncı Maddelerinde Yer Alan Parasal Sınırların Artırılmasına İlişkin Tebliğ. Resmî Gazete, 23.12.2025, Sayı 33116. https://www.resmigazete.gov.tr/eskiler/2025/12/20251223-5.htm

**Model ve API belgeleri**
9. Google. Gemini API: Structured output. https://ai.google.dev/gemini-api/docs/structured-output
10. Google. Gemini API: Function calling. https://ai.google.dev/gemini-api/docs/function-calling
11. Google. Gemini API: Embeddings. https://ai.google.dev/gemini-api/docs/embeddings

**Literatür**
12. Brown, T. et al. (2020). Language Models are Few-Shot Learners. *NeurIPS 2020*.
13. Lewis, P. et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. *NeurIPS 2020*.
14. Wu, T., Terry, M., Cai, C. J. (2022). AI Chains: Transparent and Controllable Human-AI Interaction by Chaining Large Language Model Prompts. *CHI 2022*.
15. Schick, T. et al. (2023). Toolformer: Language Models Can Teach Themselves to Use Tools. *NeurIPS 2023*.
16. Greshake, K. et al. (2023). Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection. *AISec '23*.
