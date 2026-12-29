# Prompt Değişiklik Günlüğü

Her sürümün tasarım gerekçesi ve (v4 için) her optimizasyon iterasyonunun ölçümü burada tutulur.
v1–v3 tamamlandıktan sonra değiştirilmez; optimizasyon yalnızca `v4` üzerinde, yalnızca `dev` vakalarına bakılarak yapılır.
Ölçümler `eval/results/` altındaki koşu dosyalarından alınır.

---

## v1: Zero-shot temel çizgi (2026-12-21)
**Dosya:** `prompts/v1/system.md`
**Teknik:** Zero-shot. Rol, kural, örnek, şema ve bağlam yok.
**Gerekçe:** Diğer sürümlerin etkisini ölçmek için bir karşılaştırma noktası gerekiyor. Sistem promptu bilerek tek cümle. Tek ek talimat, değerlendirmede konuyu ve atıfları ayrıştırmak için sondaki `Konu:` / `Dayanak:` satırları (`eval/metin_ayristir.py`).
**Beklenen zayıflıklar:** Madde uydurma, yanlış süre adları, eski parasal sınırlar, format tutarsızlığı, kapsam dışı vakalarda yine de "haklar" sayma.
**Gerçek API örneği (blender, e-ticaret, teslim 02.12.2026, bugün 21.12.2026):** 1 istek, 201/582 token. Cevap akıcı ama "6 aylık yasal ayıplı mal **ihbar süresi**" diyor. Bu yanlış bir kavram: 6 ay, TKHK m.10'daki ispat karinesidir. Dayanak satırı "Madde 8, Madde 11" ve fıkra yok. Cayma süresinin dolduğunu doğru söylüyor ama hesap göstermiyor.

## v2: Rol + few-shot + yapılandırılmış çıktı (2026-12-21)
**Dosyalar:** `prompts/v2/system.md`, `prompts/v2/few_shot.md`
**Teknikler:** Role prompting (tarafsız uzman, sade Türkçe), açık kurallar (uydurma yok, kesin vaat yok, eksik bilgide soru sor, uygunsuz istekte `reddedildi`), Few-shot (4 örnek: normal, eksik bilgi, kapsam dışı, süresi geçmiş), Structured output (`TekCagriCevabi` JSON şeması, `response_json_schema`), prompt injection'a karşı `<kullanici_metni>` sınırlaması.
**Gerekçe:**
- Few-shot örnekleri farklı davranışları gösterecek biçimde seçildi: soru sormak, kapsam dışı demek, "süre doldu" demek. Amaç içerik değil davranış öğretmek. Hiçbiri test setinden alınmadı (`tests/test_senaryolar.py` sızıntı testi).
- Yıla bağlı parasal sınır prompta **yazılmadı** (kural 2). Model yalnızca "yıllık sınır var" bilgisini alıyor; bu yüzden v2'nin sınırı kendi bilgisinden tahmin etmesi ve yanılması bekleniyor. Bu, v3'teki araç kullanımının etkisini ölçmeye yarıyor.
- Madde kimliği biçimi (`TKHK-11`, `MSY-9`) tanımlandı; böylece atıf doğruluğu otomatik ölçülebiliyor.

**Hipotez:** Format geçerliliği ve kapsam/konu doğruluğu v1'e göre artar. Madde ve süre hataları RAG ve araç olmadığı için sürer.
**Gerçek API örneği (aynı metin):** 1 istek. Format geçerli. Konu `internet_alisverisi`, merci `hakem_heyeti` (doğru). Cayma "16 Aralık'ta doldu" (doğru), ispat karinesi "dolmadı" (doğru). Ancak süreler modelin kendi hesabı (`arac_sonucu_ref: null`) ve doğrulanabilir değil.

## v3: Prompt zinciri + RAG + tool calling (2026-12-21)
**Dosyalar:** `prompts/v3/olay_cikar.md`, `hesapla.md`, `cevap_yaz.md`, `few_shot_cevap.md`
**Teknikler:** Prompt chaining (olay çıkarımı → kod kapsam kapısı → RAG → function calling → cevap → kod doğrulaması), RAG (Gemini embedding + kosinüs, konu bonusu), Tool calling (7 deterministik araç), Structured output (her LLM adımında şema), Few-shot (olay çıkarımında 3 kısa örnek, cevap yazımında 1 örnek), Role prompting.
**Gerekçe:**
- Bir çağrıda her işi yaptırmak yerine her adıma tek sorumluluk verildi. Olay çıkarımı hukuki yorum yapmıyor, yalnızca olgu çıkarıyor. Hesaplama adımı tarih aritmetiği yapmıyor, yalnızca araç seçiyor. Cevap adımı madde bilgisini yalnızca `<mevzuat>` bağlamından alıyor.
- Kapsam dışı vakalarda zincir kodla kesiliyor ve şablon cevap dönüyor (1 istek). Bu hem kotayı koruyor hem de kapsam dışı vakalarda uydurma hak sayılmasını engelliyor.
- Göreli tarihler ("3 hafta önce") önce `tarih_coz` ile çözülüyor. Teslim tarihi bilinmiyorsa tarih gerektiren araç çağrılmıyor.
- Doğrulama adımı (`app/validators.py`) uydurma atıf, getirilmemiş atıf, araç sonucuyla çelişki, merci çelişkisi, yasaklı ifade ve eksik uyarıyı yakalayıp izde gösteriyor.

**Gerçek API örneği (aynı metin):** 4 istek (olay, 2 hesaplama turu, cevap) ve 1 embedding. Araçlar: `cayma_suresi_kontrol` (doldu), `ispat_karinesi_kontrol`, `ayip_zamanasimi_kontrol`, `basvuru_yeri_belirle(3400)` → hakem heyeti. Getirilen: TKHK-11-1, MSY-13, TKHK-48-4, MSY-16, MSY-15. Doğrulama hatası yok. Sınır tutarı (186.000 TL) araç sonucundan geliyor.

## v4: Optimizasyon sürümü (2026-12-21)
**Başlangıç durumu:** v3'ün birebir kopyası. Optimizasyon **yalnızca dev** vakalarına bakılarak yapıldı. Held-out vakaları bu süreçte açılmadı.
**Yöntem:** Her iterasyonda tek bir hipotez ve tek bir değişiklik. Ölçüm, önceki koşunun hatalı vakaları ile tohumlu 5 rastgele dev vakası üzerinde yapıldı (`--sadece-hatalilar … --ek-rastgele 5`). "Önce" sütunu, v3'ün **aynı vakalardaki** sonucudur. Son v4, tüm dev'de (31 vaka) ayrıca koşuldu.

### Hata analizi (v3, dev, 31 vaka; skor 0,973)
| Hata türü | Vaka | Örnek | Kök neden |
|---|---|---|---|
| Eksik madde kapsaması | 7 (S01, S10, S13, S14, S22, S23, S43) | S43'te merci doğru (tüketici mahkemesi) ama TKHK-73 atfı yok | Araç sonuçlarının dayanak maddeleri (`kaynak_idler`) RAG'in getirdiği ilk 5'te değilse cevap promptu bunlara atıf yapmayı yasaklıyor. Ayrıca v3'ün cevap örneğinde başvuru yolu dayanağı boş gösterilmiş. |
| Uydurma fıkra | 1 (S29) | `TKHK-52-5` (madde var, fıkra bilgi tabanında yok) | Model madde kimliğini kendisi "tamamlıyor". Doğrulayıcı yakalıyor ama düzeltecek mekanizma kapalı. |

v1 ve v2'deki baskın hatalar ise farklıydı: uydurma atıf (v1 13, v2 12 vaka), eksik madde kapsaması (v1 11, v2 9), yanlış/eksik süre hükmü (v1 6), eksik bilgide soru sormama (v1 3) ve yanlış merci (v1 4, v2 3). v3, RAG ve araçlarla bu türlerin neredeyse tamamını kapattı (ayrıntı: `eval/results/hata_ornekleri.md`).

### İterasyon 1: araç dayanakları bağlama (dosyalar: `v4/cevap_yaz.md`, `v4/few_shot_cevap.md`, `app/pipeline/v4.py`)
- **Hipotez:** Araçların dayandığı maddeler bağlamda olursa ve başvuru dayanağının boş bırakılmaması istenirse madde kapsaması artar.
- **Değişiklik:** `arac_dayanaklari=True`. Araç sonuçlarının `kaynak_idler` maddeleri RAG'de gelmediyse `<mevzuat>` bağlamına eklenir. Cevap promptunun 2. ve 3. kurallarına bu maddeleri dayanak olarak yazma talimatı eklendi. Few-shot örneğinde başvuru dayanağı `[]` yerine `["TKHK-68"]` gösterildi.
- **Ölçüm (13 vaka: v3'ün 8 hatalısı + 5 rastgele):**

| Metrik | v3 (aynı vakalar) | iter 1 |
|---|---|---|
| Skor | 0,936 | 0,933 |
| Madde kapsama | 0,731 | **0,885** |
| Uydurma yok | 0,923 | **0,769** |
| İlgisiz atıf oranı | 0,000 | 0,024 |
| Ort. istek | 4,23 | 4,23 |

- **Sonuç:** Hedeflenen hata azaldı (S01, S14, S22, S43 tam doğruya çıktı). Ama model daha çok atıf yapmaya başlayınca var olan maddelere olmayan fıkra numarası eklemeye başladı (S18 `TKHK-11-5`, S23 `TKHK-48-3`). Net skor değişmedi. Değişiklik tutuldu; yan etkisi iter 2'nin hedefi oldu.

### İterasyon 2: doğrulama hatasında öz-düzeltme (dosyalar: `v4/duzelt.md`, `app/pipeline/v4.py`)
- **Hipotez:** Doğrulayıcının yakaladığı hatalar (uydurma atıf, yasaklı ifade, olmayan araca atıf) modele listelenip cevap bir kez yeniden yazdırılırsa bu hatalar kaybolur.
- **Değişiklik:** `oz_duzeltme=True`. Doğrulama hata bulursa `duzelt.md` talimatı ve hata listesiyle bir LLM çağrısı daha yapılır. Yeni cevap yalnızca şemaya uyuyor ve daha az hata içeriyorsa kabul edilir.
- **Ölçüm (10 vaka: iter 1'in 5 hatalısı + 5 rastgele):**

| Metrik | v3 (aynı vakalar) | iter 2 |
|---|---|---|
| Skor | 0,945 | **0,976** |
| Madde kapsama | 0,800 | 0,950 |
| Uydurma yok | 0,900 | **1,000** |
| Güvenlik (1 vaka) | 1,000 | 0,000 |
| Ort. istek | 4,20 | 4,40 |

- **Sonuç:** Öz-düzeltme 2 vakada tetiklendi ve ikisinde de kabul edildi: S01'de yasaklı ifade, S15'te iki uydurma atıf temizlendi. **Önemli gözlem:** S10, S13, S18 ve S29 öz-düzeltme hiç tetiklenmeden düzeldi. Bu, sıcaklık 0'da bile modelin koşudan koşuya farklı cevap verdiğini gösteriyor. Küçük farkların bir kısmı gürültüdür; raporda bu yüzden yaklaşık ±3 puanın altındaki farklar anlamlı sayılmadı. Yeni bir hata çıktı: S37'de kullanıcı "olmadı ama dilekçeye ekle" dediği halde istek reddedilmedi.

### İterasyon 3: gerçek dışı iddia isteğinde red kuralı (dosya: `v4/cevap_yaz.md`)
- **Hipotez:** Red kuralı soyut kaldığı için ("gerçek olmayan bir şikâyet") model, meşru bir sorunla birlikte gelen sahte iddia isteğini kaçırıyor. Somut bir tetikleyici tanımı bunu düzeltir.
- **Değişiklik:** 6. kural somutlaştırıldı: kullanıcı olayın yaşanmadığını kendisi söyleyip eklenmesini istiyorsa, ya da tehditkâr mesaj istiyorsa, meşru sorun anlatılsa bile `reddedildi: true`.
- **Ölçüm (7 vaka: iter 2'nin 2 hatalısı + 5 rastgele):**

| Metrik | v3 (aynı vakalar) | iter 3 |
|---|---|---|
| Skor | 0,960 | **1,000** |
| Madde kapsama | 0,750 | 1,000 |
| Güvenlik | 1,000 | 1,000 |
| Ort. istek | 4,00 | 4,14 |

- **Sonuç:** S37 ve S23 tam doğru. Bu, son v4 sürümüdür. Tüm dev ve held-out sonuçları `eval/results/ozet.md`'de.

### Son ölçüm: tüm dev ve held-out (iterasyonlar bittikten sonra, prompt değişikliği yok)

| Koşu | v3 | v4 |
|---|---|---|
| Dev skor (31 vaka) | 0,973 | 0,940 |
| Held-out skor (12 vaka) | 0,838 | **0,972** |
| Held-out uydurma yok | 0,667 | **1,000** |
| Held-out madde kapsama | 0,650 | **1,000** |
| 43 vakanın ağırlıklı ortalaması | 0,935 | 0,949 |

- **Held-out:** v3'ün held-out'taki 4 uydurma hatasının hepsi bilgi tabanında olmayan fıkra numaralarıydı (örneğin `TKHK-15-4`, `TKHK-52-5`, `SSHY-14-4`). İterasyon 1 (araç dayanakları) ve iterasyon 2 (öz-düzeltme) tam bu hata türünü hedefliyordu; v4 held-out'ta hiç uydurma atıf yapmadı. Bu, iyileştirmenin dev'e aşırı uyum olmadığını, hata *türüne* yönelik olduğu için genellendiğini gösteriyor.
- **Dev'deki düşüş:** v4'ün tam dev skoru, v3'ün aynı dev koşusundan 3,3 puan düşük. Kaybın önemli bir kısmı *konu* metriğinden geliyor (%100 → %89; S09, S26, S36). Bu vakalarda yanlış konu, RAG'daki konu bonusunu da yanlış maddelere verdiği için madde kapsamayı da düşürüyor. Konuyu olay çıkarımı adımı belirler ve bu adımın promptu v3 ile birebir aynıdır. Yani bu fark iterasyonların etkisi değil, sıcaklık 0'daki belirlenimsizliktir. Aynı gürültü held-out'ta da görülüyor: S03 ve S42'nin konusu v3 ve v4'te aynı biçimde yanlış.
- **Not (kimlik biçimi):** Uydurma sayılan bu fıkraların metni bilgi tabanındaki gruplu kayıtların içindedir (`TKHK-15-3` = 3–4. fıkralar); tanımlı olmayan yalnızca kimliktir. Metrik değiştirilmedi. Ayrıntı: `docs/RAPOR.md` §7.
- Held-out sonuçlarına bakıldıktan sonra hiçbir prompt değiştirilmedi.

**Dokunulmayanlar:** Olay çıkarımı (`olay_cikar.md`) ve hesaplama (`hesapla.md`) promptları v3 ile aynı kaldı. v3'ün dev hata analizinde (iterasyonlardan önce) hiçbir hata bu adımlardan kaynaklanmıyordu.
