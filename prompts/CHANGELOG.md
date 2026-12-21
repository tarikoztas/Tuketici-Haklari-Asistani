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

## v4: Optimizasyon sürümü (başlangıç: 2026-12-21)
**Başlangıç durumu:** v3'ün birebir kopyası (`tests/test_pipeline.py::test_v4_baslangicta_v3_ile_ayni`). İterasyonlar Aşama 7'de dev hata analizine göre yapılıp aşağıya ölçümleriyle eklenecek.
**Aşama 5'te not edilen gözlemler (optimizasyon adayları):**
- Dilekçe örneğinde model, satın alma tarihini teslim tarihiyle aynı varsaydı ("aynı tarihte teslim edildi"). Bu küçük bir olgu uydurması ve doğrulayıcı yakalamıyor çünkü tarih kaynakta geçiyor. Dilekçe promptu sürümlenmediği için bu konu v4 kapsamı dışında; RAPOR'da sınırlılık olarak anılacak.
- Kodda hazır bekleyen bir mekanizma var: doğrulama hatasında tek seferlik öz-düzeltme (`ZincirAyarlari.oz_duzeltme`). Etkisi ölçülmeden v4'e eklenmedi.
