# Başlarken (Tarık için)

Bu paket Claude Code'un projeyi `/goal` ile baştan sona yapması için hazırlandı. Bu dosya repoda kalabilir ya da silinebilir. Teslim kontrolü onu aramaz.

## 1. Repoyu klonla ve dosyaları içine koy
```bash
git clone https://github.com/tarikoztas/Tuketici-Haklari-Asistani.git
cd Tuketici-Haklari-Asistani
```
Repo boş olduğu için "You appear to have cloned an empty repository" uyarısı normaldir. Zip'in içindekileri (gizli `.claude/`, `.gitignore`, `.env.example` dosyaları dahil) bu klasörün içine çıkar.

## 2. Git kimliğini kontrol et
```bash
git config user.name
git config user.email
```
Boşsa: `git config user.name "Ad Soyad"` ve `git config user.email "github-epostan"`. Commit'ler bu kimlikle atılır.

## 3. API anahtarını ekle
`.env.example` dosyasını `.env` adıyla kopyala ve `GEMINI_API_KEY=` satırına AI Studio'dan aldığın anahtarı yaz. `.env` `.gitignore`'da olduğu için GitHub'a gitmez. Anahtarı sohbete yazma.

AI Studio'da **Rate limits** sayfasındaki Flash-Lite değerlerini (RPM, RPD) bir kenara not et. Claude Code Aşama 1'de soracak.

## 4. Claude Code'u başlat
Klasörün içinde `claude` komutunu çalıştır. İlk açılışta klasöre güven onayı ver (yoksa `/goal` çalışmaz).

İzin modu için iki seçenek var:
- **Auto mode:** Turlar senden onay beklemeden ilerler, en hızlısı.
- **Manual mode:** Her komutta onay ister. Daha yavaş, ama ne yapıldığını adım adım görürsün.

## 5. Goal'ü başlat
`GOAL_KOMUTU.txt` dosyasının içeriğinin tamamını (`/goal` ile başlayan tek satır) Claude Code'a yapıştır.

- İlerlemeyi görmek için: `/goal` (argümansız)
- Durdurmak için: `/goal clear`
- Kota bittiğinde ya da Claude Code senden bir şey istediğinde goal duraklar. Ne yapman gerektiğini söyler. İsteneni yapıp aynı `/goal` satırını tekrar yapıştırman yeterli. GOAL.md'deki işaretli kutular sayesinde kaldığı yerden devam eder.

## 6. Bitince
`docs/TARIK_YAPACAKLAR.md` listesini tamamla: mevzuat kontrolü, ekran görüntüleri, öğrenci no, repo görünürlüğü. Sonra `docs/TESLIM_EPOSTASI.md`'deki e-postayı **30 Aralık 2026 09.00'dan önce** gönder.
