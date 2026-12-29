# Tüketici Hakları Asistanı

Yaşadığınız tüketici sorununu bir iki cümleyle yazın. Asistan:
- durumun tüketici işlemi olup olmadığını kontrol eder,
- haklarınızı 6502 sayılı Tüketicinin Korunması Hakkında Kanun ve ilgili yönetmeliklerin **resmi metninden** madde numarasıyla açıklar,
- cayma, garanti ve zamanaşımı gibi süreleri ve başvuru yerini (tüketici hakem heyeti / tüketici mahkemesi) **kodla hesaplar**,
- istenirse hakem heyeti başvuru dilekçesi taslağı hazırlar.

Uygulama, İÜ-Cerrahpaşa Bilgisayar Mühendisliği Prompt Engineering dersi dönem projesi olarak Google Gemini (Flash-Lite) ile geliştirildi. Dört prompt sürümü (v1–v4), 43 senaryoluk bir test setiyle karşılaştırıldı.

> ⚖️ **Bu uygulama hukuki danışmanlık değildir.** Bilgilendirme amaçlıdır; kesin karar için bir avukata veya tüketici hakem heyetine danışın.

📄 **Ayrıntılı proje raporu: [docs/RAPOR.md](docs/RAPOR.md)** (PDF sürümü: [docs/RAPOR.pdf](docs/RAPOR.pdf))

![v4 analizi ve iz paneli](docs/ekran_goruntuleri/01_analiz_v4_iz_paneli.png)

## Problem

Tüketici uyuşmazlıklarının çoğu küçük tutarlıdır ama hakkını öğrenmek için bir kanunu ve en az altı yönetmeliği okumak, sonra bunları somut olaya uygulamak gerekir: Cayma süresi doldu mu? Ayıp altı ay içinde mi ortaya çıktı? Tutar bu yılın hakem heyeti sınırının altında mı? Genel amaçlı sohbet modelleri bu sorulara akıcı cevap verir ama madde uydurur, eski parasal sınırları kullanır ve tarih hesabında hata yapar. Bu proje, küçük ve ücretsiz bir modelin prompt mühendisliğiyle bu alanda ne kadar güvenilir hâle getirilebileceğini ölçer.

## Özellikler

- **Doğrulanmış bilgi tabanı:** mevzuat.gov.tr ve Resmî Gazete'den paragraf paragraf alınmış 40 kayıt (`data/bilgi_tabani/maddeler.json`). Her kayıt kaynak URL'si ve erişim tarihi taşır.
- **Kodla hesaplanan süreler:** 7 deterministik araç (cayma, ispat karinesi, ayıp zamanaşımı, hizmet zamanaşımı, garanti, başvuru yeri, göreli tarih çözme). Yıla bağlı parasal sınır promptta değil, `app/config.py`'dedir.
- **Kodla doğrulama:** Uydurma atıf, araç sonucuyla çelişki, yasaklı ifade ve eksik uyarı yayımlanmadan önce yakalanır.
- **Dört prompt sürümü ve karşılaştırma modu:** Aynı metni iki sürümle yan yana çalıştırabilirsiniz.
- **"Arka planda ne oldu?" paneli:** Zincirin her adımı, getirilen maddeler, araç çağrıları, istek ve token sayıları.
- **Dilekçe taslağı:** Kişisel bilgiler (ad, T.C. no, adres) modele gönderilmez; taslağa kodla yerleştirilir.
- **Sahte (mock) mod:** API anahtarı olmadan da arayüz açılır ve denenebilir.

## Kullanılan 7 teknik

| Teknik | Nerede | Neden |
|---|---|---|
| Zero-shot | `prompts/v1/system.md` | Diğer tekniklerin katkısını ölçmek için temel çizgi |
| Few-shot | `prompts/v2/few_shot.md`, `prompts/v3/olay_cikar.md`, `prompts/v3/few_shot_cevap.md` | Soru sorma, kapsam dışı deme, "süre doldu" deme gibi davranışları ve formatı örnekle öğretmek |
| Role prompting | v2, v3, v4 ve dilekçe promptları | Tarafsız, sade dilli ve uydurmayan bir bilgilendirici kimliği |
| Structured output | `app/schemas.py` + her LLM adımında `response_json_schema` | Çıktının ölçülebilir, doğrulanabilir ve kartlara bölünebilir olması |
| Prompt chaining | `app/pipeline/zincir.py` (v3, v4) | Her adıma tek sorumluluk; kapsam dışı vakada erken çıkış; ara çıktıların doğrulanması |
| RAG | `app/rag.py` | Madde bilgisini modelin hafızasından değil resmi metinden almak |
| Tool calling | `app/tools.py` + hesaplama adımı | Tarih aritmetiği ve yıllık parasal sınırda hata yapmamak |

## Mimari

```
Kullanıcı metni
   │
   ▼
[1] Olay çıkarımı (LLM, JSON şeması) ── kapsam dışı ─► şablon cevap (TKHK m.3)
   │
   ▼
[2] Bilgi getirme / RAG (embedding + kosinüs + konu bonusu → ilk 5 madde)
   │
   ▼
[3] Hesaplama (LLM function calling ↔ 7 Python aracı, en fazla 3 tur)
   │
   ▼
[4] Cevap yazımı (LLM, JSON şeması; yalnızca getirilen maddeler ve araç sonuçları)
   │
   ▼
[5] Doğrulama (kod) ──► [6] v4: hata varsa öz-düzeltme (LLM, bir kez)
```

Tüm Gemini istekleri `app/llm.py`'deki tek istemciden geçer: hız sınırlama, 429'da bekleyip yeniden deneme, günlük kota bitince özel hata, istek ve token sayacı.

## Kurulum

Python 3.11 veya üstü gerekir.

```bash
git clone https://github.com/tarikoztas/Tuketici-Haklari-Asistani.git
cd Tuketici-Haklari-Asistani
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

API anahtarı: [Google AI Studio](https://aistudio.google.com/) üzerinden ücretsiz bir Gemini API anahtarı alın. `.env.example` dosyasını `.env` adıyla kopyalayın ve anahtarı yazın:

```
GEMINI_API_KEY=anahtarınız
```

`.env` dosyası `.gitignore` ile depodan dışlanmıştır; anahtarınızı commit etmeyin.

## Çalıştırma

```bash
uvicorn app.main:app --reload
```

Ardından tarayıcıda http://127.0.0.1:8000 adresini açın. Değerlendirme sonuçları http://127.0.0.1:8000/sonuclar.html adresindedir.

### Sahte (mock) mod

API anahtarınız yoksa ya da kota harcamadan denemek istiyorsanız:

```bash
# Windows (PowerShell): $env:MOCK_LLM="1"; uvicorn app.main:app
MOCK_LLM=1 uvicorn app.main:app
```

Bu modda cevaplar gerçek model yerine kural tabanlı sahte bir üreticiden gelir. Arayüzün bütün işlevleri çalışır ama cevaplar gerçek analiz değildir.

## Testler ve değerlendirme

```bash
# Birim testleri (LLM çağrıları sahte; kota harcanmaz)
python -m pytest -q

# RAG getirme kalitesi (yalnızca embedding)
python -m eval.rag_eval

# Bir sürümü geliştirme bölümünde koşmak (gerçek API)
python -m eval.run_eval --surum v3 --bolum dev

# Held-out bölümü: yalnızca en sonda, tüm sürümler için bir kez
python -m eval.run_eval --surum all --bolum test --held-out-onay

# Kayıtlı çıktıları API'ye gitmeden yeniden puanlamak ve özet üretmek
python -m eval.run_eval --yeniden-puanla --rapor
```

Koşular vaka vaka kaydedilir; kota biterse aynı komutla kaldığı yerden devam eder.

## Sonuç özeti

43 senaryo: 31 geliştirme (dev), 12 held-out (test). Model `gemini-3.5-flash-lite`, sıcaklık 0. Değerler vaka ortalamasıdır (%). Tüm tablolar: [eval/results/ozet.md](eval/results/ozet.md).

| Sürüm | Teknikler | Dev skor | Held-out skor | Held-out uydurma yok | Ort. istek |
|---|---|---|---|---|---|
| v1 | Zero-shot | 72 | 76 | 58 | 1,0 |
| v2 | + rol, few-shot, structured output | 86 | 89 | 67 | 1,0 |
| v3 | + zincir, RAG, tool calling, doğrulama | 97 | 84 | 67 | 3,8 |
| v4 | + araç dayanakları, öz-düzeltme, somut red kuralı | 94 | **97** | **100** | 3,8 |

![Sürüm karşılaştırması](eval/results/karsilastirma.png)

Kısaca: Rol, kurallar ve few-shot (v2) davranışı düzeltti ama madde uydurmayı engelleyemedi. RAG ve araçlar (v3) uydurmayı dev'de büyük ölçüde bitirdi. Held-out'ta v3'ün başlıca hatası, bilgi tabanında kimliği tanımlı olmayan fıkra numaraları yazmasıydı (fıkraların metni modele verilmişti; raporun 7. bölümü); v4'ün dev hata analizine dayalı iyileştirmeleri tam bu hata türünü hedeflediği için held-out'ta en yüksek skoru aldı. Ayrıntılı analiz raporun 7. ve 8. bölümlerindedir.

## Proje yapısı

```
app/                  FastAPI uygulaması
  main.py             uç noktalar ve statik arayüz
  llm.py              tek Gemini istemcisi (hız sınırı, yeniden deneme, sayaç, mock)
  rag.py              embedding + kosinüs benzerliği
  tools.py            7 deterministik araç
  validators.py       çıktı doğrulayıcıları
  schemas.py          Pydantic / JSON şemaları
  dilekce.py          dilekçe taslağı üretimi
  config.py           model adları, kanuni süreler, parasal sınır
  pipeline/           v1, v2, v3, v4 ve ortak zincir
prompts/              promptlar (v1–v4, dilekçe) ve CHANGELOG.md
data/bilgi_tabani/    40 kayıtlık doğrulanmış bilgi tabanı ve kaynak listesi
eval/                 test senaryoları, metrikler, değerlendirme ve rapor betikleri
eval/results/         koşu sonuçları, özet tablolar ve grafik
static/               framework'süz HTML/CSS/JS arayüz
tests/                pytest birim testleri
docs/                 proje raporu ve ekran görüntüleri
```

## Sınırlılıklar

- Bilgi tabanı 40 kayıt ve sekiz konuyla sınırlıdır (ayıplı mal, internet alışverişi, garanti/tamir, ayıplı hizmet, başvuru yolu, etiket–kasa farkı, abonelik, haksız şart). Kredi, kira, bireyler arası satış gibi durumlar kapsam dışıdır.
- Mevzuat ve yıllık parasal sınır otomatik güncellenmez; yeni yıl tebliği yayımlandığında `app/config.py` ve bilgi tabanı elle güncellenmelidir.
- Sıcaklık 0 olmasına rağmen model aynı girdiye farklı cevaplar verebilir; test seti küçük farkları istatistiksel olarak ayırt etmeye yetmez.
- Dilekçe bir taslaktır; gönderilmeden önce okunmalı ve yer tutucular doldurulmalıdır.
- Ücretsiz katmanda gönderilen içerik sağlayıcı tarafından kullanılabilir; gerçek kişisel bilgilerinizi serbest metin alanına yazmayın.

Ayrıntılar: [docs/RAPOR.md](docs/RAPOR.md), 10. bölüm.

---

⚖️ **Bu uygulama hukuki danışmanlık değildir.** Bilgilendirme amaçlıdır; kesin karar için bir avukata veya tüketici hakem heyetine danışın.
