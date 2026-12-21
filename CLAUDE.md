# Tüketici Hakları Asistanı: Claude Code Kuralları

Bu dosya her oturumda okunur. Ayrıntılar `docs/` altında.

## Proje
Prompt Engineering dersi dönem projesi (İÜ-Cerrahpaşa Bilgisayar Mühendisliği, bireysel, öğrenci: Tarık).

Kullanıcı yaşadığı tüketici sorununu bir iki cümleyle yazar. Uygulama:
1. Durumun tüketici işlemi olup olmadığını kontrol eder.
2. 6502 sayılı Kanun ve ilgili yönetmeliklerden doğru maddeleri getirip haklarını madde numarasıyla açıklar.
3. Süreleri ve başvuru yerini (hakem heyeti / tüketici mahkemesi) araçlarla hesaplar.
4. İstenirse hakem heyeti başvuru dilekçesi taslağı üretir.

Notun %70'i prompt tasarımı, teknikler, test ve optimizasyondan gelir. Kriterler: `docs/YONERGE.md`. Mimari ve kararlar: `docs/PROJE_PLANI.md`. İş sırası ve kabul kriterleri: `GOAL.md`.

## Yeni oturumda okuma sırası
1. `GOAL.md`: işaretsiz ilk aşama ve "Durum notları"
2. `docs/PROJE_PLANI.md`: ilgili bölüm
3. Aşamaya göre `docs/BILGI_TABANI_TALIMATI.md` veya `docs/TEST_SETI_TALIMATI.md`

## Teknoloji (değiştirme)
- Python 3.11+, FastAPI + uvicorn. Arayüz: `static/` altında framework kullanmayan HTML/CSS/JS.
- LLM: Google Gemini, `google-genai` SDK, ücretsiz katmandaki Flash-Lite modeli. Model adları yalnızca `app/config.py`'de tanımlanır (.env ile ezilebilir).
- RAG: Gemini embedding + numpy kosinüs benzerliği. Vektör veritabanı yok.
- Birim testleri: pytest. LLM çağrıları mock'lanır, kota harcanmaz.
- Değerlendirme: `eval/run_eval.py`, gerçek API ile.

## Değişmez kurallar
1. **Kanun maddesi, süre veya tutar uydurulmaz.** Hukuki içerik yalnızca `data/bilgi_tabani/maddeler.json`'dan gelir. Oradaki her kayıt resmi kaynağa (URL + erişim tarihi) dayanır. Doğrulayamadığın metni `dogrulandi: false` bırak ve `docs/TARIK_YAPACAKLAR.md`'ye yaz.
2. **Yıla göre değişen değerler prompta yazılmaz.** Hakem heyeti parasal sınırı gibi değerler `app/config.py`'de tutulur ve araçlar üzerinden kullanılır. Kanuni süreler (14 gün, 2 yıl vb.) de config'te kaynak madde kimliğiyle birlikte durur.
3. **Promptlar kodun içine gömülmez.** `prompts/<sürüm>/` altında `.md` dosyalarıdır, kod onları okur. v1–v3 tamamlandıktan sonra değiştirilmez. Optimizasyon v4'te yapılır ve her iterasyon `prompts/CHANGELOG.md`'ye ölçümüyle birlikte yazılır.
4. **Few-shot sızıntısı yasak.** `eval/test_senaryolari.json`'daki hiçbir girdi `prompts/` altında geçemez. Few-shot örnekleri ayrıca yazılır.
5. **Held-out (`bolum: "test"`) vakalara bakarak prompt düzeltilmez.** Optimizasyon yalnızca `dev` vakalarıyla yapılır. Held-out koşusu en sonda, tüm sürümler için bir kez yapılır.
6. **API anahtarı yalnızca `.env`'dedir (`GEMINI_API_KEY`).** `.env` dosyasını okuma ve commit etme. Anahtar kodda, logda ya da raporda görünmez. Varlığını `python scripts/anahtar_kontrol.py` ile kontrol et (yalnızca "var" veya "yok" yazar).
7. **Kota.** Tüm istekler `app/llm.py`'deki tek istemciden geçer: hız sınırlama, 429'da bekle ve tekrar dene, istek sayacı. Değerlendirme sonuçları vaka vaka kaydedilir ve yarıda kalan koşu kaldığı yerden devam eder. Arayüz geliştirirken `MOCK_LLM=1` kullan.
8. **Dil.** Kullanıcıya dönük her metin Türkçe. Yorumlar ve docstring'ler Türkçe. Tanımlayıcılar ASCII.
9. **Uyarı.** Arayüzde ve her cevapta "Bu uygulama hukuki danışmanlık değildir" uyarısı bulunur.
10. **Gerçek kişisel veri kullanılmaz.** Test ve örneklerdeki isim, adres ve sipariş numaraları hayalidir.
11. **Kontroller gevşetilmez.** Testleri veya `scripts/teslim_kontrol.py`'yi geçmek için senaryoları, metrikleri ya da kontrol betiğini zayıflatma. Bir kontrol yanlışsa Tarık'a sor.

## Git kuralları (kesin)
- Commit ve push yalnızca Tarık'ın git kimliğiyle yapılır. İlk commit'ten önce `git config user.name` ve `git config user.email` çıktısını göster. Boşsa ya da Tarık'a ait görünmüyorsa dur ve sor.
- Commit mesajlarına `Co-Authored-By`, `Generated with`, `Claude-Session` veya başka bir imza/trailer ekleme. Claude hiçbir commit veya PR'da yazar, ortak yazar ya da committer olarak görünmez. `.claude/settings.json`'daki `attribution` ayarı bunu destekler, ama mesajı yine de temiz yaz.
- Her aşama sonunda Türkçe ve anlamlı bir commit at (`feat: v3 zinciri ve RAG eklendi` gibi), ardından `git push`. Push başarısız olursa nedenini göster.
- `reset --hard`, `push --force` ve geçmişi yeniden yazan komutlar yasak.

## Komutlar
- Kurulum: `python -m venv .venv`, etkinleştir, `pip install -r requirements.txt`
- Çalıştırma: `uvicorn app.main:app --reload`, ardından http://127.0.0.1:8000
- Birim testleri: `python -m pytest -q`
- Değerlendirme: `python -m eval.run_eval --surum v3 --bolum dev` (ayrıntı: `docs/TEST_SETI_TALIMATI.md`)
- Teslim kontrolü: `python scripts/teslim_kontrol.py`

## Durma noktaları (işi commit et, durumu GOAL.md "Durum notları"na yaz, Tarık'a sor)
- `.env`'de `GEMINI_API_KEY` yok
- Günlük kota bitti: tamamlananları kaydet, kalanı ve devam komutunu yaz
- Bir mevzuat metni resmi kaynaktan doğrulanamıyor
- Git kimliği belirsiz ya da push yetkisi yok
