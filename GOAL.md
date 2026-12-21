# GOAL: Tüketici Hakları Asistanı

Bu dosya `/goal` komutunun yol haritasıdır. **Her turda işaretsiz ilk aşamayı bul, yalnızca onu bitir**, kabul kriterlerini komut çıktısıyla göster, kutuları `[x]` yap, Türkçe mesajla commit et ve push et.

Kurallar `CLAUDE.md`'de, tasarım `docs/PROJE_PLANI.md`'de. Hedef: yönergedeki her kriterden tam puan (`docs/YONERGE.md`, eşleme tablosu `docs/PROJE_PLANI.md` §14).

**Tamamlanma tanımı:** Aşama 0–9'un tüm kutuları işaretli · `python -m pytest -q` hatasız · `python scripts/teslim_kontrol.py` "TÜM KONTROLLER GEÇTİ" yazıp 0 koduyla bitiyor · çalışma ağacı temiz ve her şey push edilmiş.

---

## Aşama 0: Hazırlık ve iskelet
- [x] `git remote -v` origin'in `tarikoztas/Tuketici-Haklari-Asistani` olduğunu gösteriyor. Dal adı `main`.
- [x] `git config user.name` ve `git config user.email` gösterildi ve Tarık'a ait (değilse dur, sor).
- [x] Klasör yapısı kuruldu: `app/` (`pipeline/` dahil), `prompts/`, `data/bilgi_tabani/`, `eval/results/`, `tests/`, `static/`, `scripts/`, `docs/ekran_goruntuleri/`. `app/`, `app/pipeline/` ve `eval/` paket (`__init__.py` var); `python -m eval.run_eval` ve `python -m app.rag` çalışabilir.
- [x] `scripts/teslim_kontrol.py` hazır geldi ve **değiştirilmez**. Hangi dosyaları beklediğini oku (`ZORUNLU_DOSYALAR`), plan buna göre yapılır.
- [x] `requirements.txt` yazıldı ve sürümleri sabitlendi: fastapi, uvicorn, google-genai, pydantic, numpy, python-dotenv, httpx, pytest, matplotlib.
- [x] `.gitignore` ve `.env.example` mevcut. `.claude/settings.json`'da `attribution.commit` ve `attribution.pr` boş.
- [x] `scripts/anahtar_kontrol.py` yazıldı (anahtarın değerini asla yazdırmaz, yalnızca var/yok).
- [x] `docs/TARIK_YAPACAKLAR.md` oluşturuldu (bölüm 11'deki şablonla).
- [x] İlk commit ve push: `chore: proje iskeleti`. `git log -1 --format=full` çıktısında imza/trailer yok.

## Aşama 1: Model keşfi ve duman testi
- [ ] `scripts/anahtar_kontrol.py` "var" diyor (diyorsa devam et, demiyorsa dur ve Tarık'tan `.env` oluşturmasını iste).
- [ ] `scripts/modelleri_listele.py` erişilebilir modelleri listeliyor. Ücretsiz katmandaki en güncel Flash-Lite üretim modeli ve bir metin embedding modeli seçildi.
- [ ] `docs/MODEL_SECIMI.md`: seçilen kimlikler, gerekçe, structured output / function calling / embedding desteği, ücretsiz katman sınırları (RPM/RPD; bilinmiyorsa Tarık'tan AI Studio "Rate limits" değerlerini iste ve `ISTEK_ARALIGI_SN`'yi buna göre ayarla), gizlilik notu.
- [ ] `app/config.py` ve `app/llm.py` (tek istemci: hız sınırlama, 429'da bekle-tekrar dene, istek ve token sayacı, `MOCK_LLM` modu) hazır.
- [ ] Duman testi: tek bir JSON şemalı çağrı ve tek bir function calling çağrısı başarılı. Çıktılar gösterildi.
- [ ] Commit + push.

## Aşama 2: Bilgi tabanı (`docs/BILGI_TABANI_TALIMATI.md`)
- [ ] `data/bilgi_tabani/maddeler.json` (25–40 kayıt) ve `KAYNAKLAR.md` hazır. Metinler resmi kaynaktan kelimesi kelimesine.
- [ ] Süre ve parasal sınır sabitleri `app/config.py`'de kaynak kimlikleriyle.
- [ ] `tests/test_bilgi_tabani.py` geçiyor (şema, tekillik, konu kapsaması, config kaynaklarının varlığı).
- [ ] `app/rag.py` indeksleme ve arama çalışıyor. `python -m app.rag --ara "kargo hasarlı geldi"` örnek çıktısı gösterildi.
- [ ] Doğrulanamayan kayıtlar `docs/TARIK_YAPACAKLAR.md`'ye eklendi.
- [ ] Commit + push.

## Aşama 3: Test seti (`docs/TEST_SETI_TALIMATI.md`). Promptlardan ÖNCE.
- [ ] `eval/test_senaryolari.json`: en az 42 senaryo, kategori dağılımı tablodaki gibi, tohumlu bölme (12 test / kalanı dev).
- [ ] `tests/test_senaryolar.py` geçiyor (şema, kimlikler bilgi tabanında, dağılım, her kategoriden test bölümünde en az 1).
- [ ] Commit + push.

## Aşama 4: Çekirdek modüller
- [ ] `app/schemas.py` (OlayCikarim, CevapPaketi, DilekceTaslagi), `app/tools.py` (PROJE_PLANI §8'deki 7 araç), `app/validators.py` (§10).
- [ ] `tests/test_tools.py`: sınır durumları dahil (cayma 14. ve 15. gün, artık yıl, iş günü, tam 186.000 TL, config'te olmayan yıl).
- [ ] `tests/test_validators.py`: uydurma atıf, getirilmemiş atıf, çelişki, yasaklı ifade, dilekçede uydurma numara.
- [ ] Commit + push.

## Aşama 5: Promptlar ve zincirler
- [ ] `prompts/v1/system.md` (zero-shot; sonda `Konu:` / `Dayanak:` satırı isteği).
- [ ] `prompts/v2/system.md` + `prompts/v2/few_shot.md` (rol, kurallar, şema, 3–4 örnek; örnekler test setinden bağımsız).
- [ ] `prompts/v3/`: `olay_cikar.md`, `hesapla.md`, `cevap_yaz.md` (+ gerekirse `few_shot_*.md`).
- [ ] `prompts/v4/`: başlangıçta v3'ün kopyası (optimizasyon Aşama 7'de).
- [ ] `prompts/dilekce/system.md`.
- [ ] `app/pipeline/v1.py … v4.py` ortak arayüzle: `analiz_et(metin, bugun) -> {sonuc, iz}`. `app/dilekce.py`.
- [ ] Her promptun başında kısa bir yorum bloğu: amaç, kullanılan teknikler, sürüm notu.
- [ ] `tests/test_pipeline.py`: mock LLM ile her sürüm uçtan uca çalışıyor, iz kaydı doğru.
- [ ] `prompts/CHANGELOG.md` başlatıldı (v1–v3'ün tasarım gerekçeleri).
- [ ] Gerçek API ile her sürüme 1 örnek çalıştırıldı, çıktılar gösterildi.
- [ ] Commit + push.

## Aşama 6: Değerlendirme altyapısı
- [ ] `eval/run_eval.py`, `eval/metrics.py`, `eval/metin_ayristir.py`, `eval/rag_eval.py`, rapor üretimi (`--rapor`).
- [ ] `tests/test_metrics.py` ve `tests/test_metin_ayristir.py` (sahte çıktılarla) geçiyor. Devam etme (resume) davranışı test edildi.
- [ ] Commit + push.

## Aşama 7: Koşular ve optimizasyon (kota bitebilir, kalanı "Durum notları"na yaz)
- [ ] `rag_eval` dev ve test sonuçları alındı.
- [ ] v1, v2, v3 dev koşuları tamam.
- [ ] Hata analizi: dev sonuçlarından hata türleri ve sayıları çıkarıldı.
- [ ] v4 iterasyonları (en fazla 3; hipotez → değişiklik → ölçüm) yapıldı ve `prompts/CHANGELOG.md`'ye işlendi. Son v4 tüm dev'de koşuldu.
- [ ] Held-out: tüm sürümler test bölümünde **bir kez** koşuldu (bundan sonra prompt değişmez).
- [ ] `python -m eval.run_eval --rapor` ile `ozet.md`, `ozet.csv`, `ozet.json`, `karsilastirma.png`, `hata_ornekleri.md` üretildi.
- [ ] v1 ayrıştırıcısı 5 vakada elle kontrol edildi, sonuç `ozet.md`'ye not edildi.
- [ ] Commit + push.

## Aşama 8: Web uygulaması (`docs/PROJE_PLANI.md` §11–12)
- [ ] FastAPI uç noktalarının hepsi çalışıyor. `tests/test_api.py` (TestClient + mock) geçiyor.
- [ ] Arayüz §11'deki 9 maddenin hepsini karşılıyor: örnek düğmeleri, sürüm seçici + karşılaştırma modu, sonuç kartları, madde açılır penceresi, iz paneli, dilekçe formu (kopyala/indir), sonuçlar sayfası, hata durumları, uyarı bandı.
- [ ] `MOCK_LLM=1` ile uygulama API anahtarı olmadan da açılıyor ve demo yapılabiliyor.
- [ ] Gerçek API ile 3 farklı senaryo uçtan uca denendi (uvicorn çalıştır, `curl` ile `/api/analiz` ve `/api/dilekce`), çıktılar gösterildi.
- [ ] Ekran görüntüsü alınabiliyorsa `docs/ekran_goruntuleri/`'ne en az 3 PNG kaydedildi. Alınamıyorsa hangi ekranların çekileceği `docs/TARIK_YAPACAKLAR.md`'ye yazıldı.
- [ ] Commit + push.

## Aşama 9: Dokümantasyon
- [ ] **README.md:** proje adı ve tek paragraflık özet · problem · özellikler · kullanılan 7 teknik (tablo: teknik → nerede → neden) · mimari şeması · kurulum (venv, `.env`, `GEMINI_API_KEY`) · çalıştırma · mock mod · testler ve değerlendirme komutları · sonuç özeti (ozet tablosundan kısa tablo + grafik) · proje yapısı · sınırlılıklar · "Hukuki danışmanlık değildir" uyarısı · rapor bağlantısı.
- [ ] **docs/RAPOR.md** (en az 2.500 kelime, akademik ama okunur), başlıklar:
  1. Problem Tanımı ve Özgünlük
  2. Model Seçimi
  3. Sistem Mimarisi
  4. Prompt Tasarımı (sistem promptlarının bölümleri, şemalar, injection savunması, few-shot seçimi; kısa alıntılarla)
  5. Uygulanan Prompt Engineering Teknikleri (7 tekniğin her biri: ne, nerede, neden, örnek)
  6. Test Metodolojisi (veri seti, kategoriler, metrikler, dev/held-out, RAG değerlendirmesi)
  7. Sonuçlar ve Karşılaştırma (tablolar + `karsilastirma.png`)
  8. Prompt Optimizasyonu (v1→v4 hata analizi, iterasyonlar, held-out ile aşırı uyum kontrolü)
  9. Web Uygulaması ve Kullanıcı Arayüzü (ekran görüntüleri)
  10. Sınırlılıklar, Etik ve Güvenlik
  11. Sonuç ve Gelecek Çalışmalar
  12. Kaynaklar
  - Sayılar `eval/results/` dosyalarından alınır, elle yazılmaz.
- [ ] **docs/SOZLU_HAZIRLIK.md:** en az 20 soru `### S1: …` biçiminde, her birinin kısa ve kendi kodumuza atıf yapan cevabıyla. Konular: problem seçimi, model seçimi, 7 teknik, zero-shot ve few-shot farkı, zincir neden ayrı adımlar, embedding ve kosinüs benzerliği, RAG ve fine-tuning farkı, araçlar neden, structured output nasıl zorlanıyor, injection savunması, metrikler nasıl hesaplanıyor, dev/held-out neden, v3→v4'te neyin neden değiştiği, sınırlılıklar, kota ve maliyet, mevzuat değişirse ne olur, bir isteğin kodda baştan sona yolculuğu.
- [ ] **docs/TESLIM_EPOSTASI.md:** Alıcı `eisenkul@iuc.edu.tr`; konu satırı; gövdede proje adı, "Ad Soyad: Tarık [Soyad]", "Öğrenci No: [doldurulacak]", repo bağlantısı `https://github.com/tarikoztas/Tuketici-Haklari-Asistani`; "dosya eki yoktur" notu; son teslim hatırlatması.
- [ ] **prompts/CHANGELOG.md** son hali, **docs/TARIK_YAPACAKLAR.md** güncel.
- [ ] Commit + push.

## Aşama 10: Son kontrol
- [ ] `python -m pytest -q` çıktısı (hatasız).
- [ ] `python scripts/teslim_kontrol.py` çıktısı: "TÜM KONTROLLER GEÇTİ" (UYARI'lar `docs/TARIK_YAPACAKLAR.md`'de listeli).
- [ ] `git status -sb` temiz ve senkron; `git log --oneline -5` gösterildi.
- [ ] Tarık'a kısa özet: ne yapıldı, ana sonuçlar (v1 → v4 skorları), kendisinin yapması gerekenler.

---

## 11. `docs/TARIK_YAPACAKLAR.md` şablonu (Aşama 0'da oluştur)

```markdown
# Tarık'ın yapması gerekenler
- [ ] .env dosyasına GEMINI_API_KEY ekle (AI Studio → Get API key)
- [ ] AI Studio → Rate limits: seçilen modelin RPM/RPD değerlerini Claude'a söyle
- [ ] Bilgi tabanı: dogrulandi=false olan kayıtları resmi metinle karşılaştır (liste aşağıda)
- [ ] Arayüzden ekran görüntüleri (gerekirse)
- [ ] docs/TESLIM_EPOSTASI.md: soyad ve öğrenci numarasını yaz
- [ ] Repo görünürlüğünü kontrol et (hoca erişebilmeli: public ya da hocaya erişim ver)
- [ ] SOZLU_HAZIRLIK.md'yi oku, uygulamayı bir kez kendin baştan sona dene
- [ ] E-postayı 30 Aralık 2026 09.00'dan önce gönder (ek yok)

## Doğrulanacak kayıtlar
(Aşama 2'de doldurulur)
```

---

## Durum notları
(Claude Code buraya kesintileri, kota durumunu ve devam komutlarını yazar.)
