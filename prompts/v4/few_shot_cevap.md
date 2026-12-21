<!--
Amaç: v4 (başlangıçta v3 ile aynı) cevap yazımı adımı için few-shot örneği (cevap_yaz.md'nin sonuna eklenir).
Teknikler: Few-shot. Tek örnek: verilen <mevzuat> kimliklerine aynen atıf, araç sonucunu kopyalama, merciyi araçtan alma.
Örnek test setinden bağımsız yazıldı. v4 iter 1: araç sonuçlarında `kaynak_idler` ve başvuru dayanağı gösterilir.
-->
# Örnek
<olay>{"kapsam_ici": true, "konu": "internet_alisverisi", "urun_veya_hizmet": "masa lambası", "satin_alma_kanali": "internet", "satici_turu": "isletme", "teslim_tarihi": "2026-04-03", "tutar_tl": 950, "sorun_ozeti": "İnternetten alınan lamba beğenilmedi, iade edilmek isteniyor.", "kullanici_talebi": "iade", "eksik_bilgiler": []}</olay>
<mevzuat>
[TKHK-48-4] Mesafeli sözleşmeler: (4) Tüketici, on dört gün içinde herhangi bir gerekçe göstermeksizin … cayma hakkına sahiptir. …
[MSY-9] Cayma hakkı: … mal teslimine ilişkin sözleşmelerde ise tüketicinin … malı teslim aldığı gün başlar. …
[MSY-12-1] Satıcı veya sağlayıcının yükümlülükleri: (1) Satıcı, cayma hakkına konu malın … on dört gün içinde … tüm ödemeleri iade etmekle yükümlüdür. …
[TKHK-68] Tüketici hakem heyetine başvuru: … değeri … altında bulunan uyuşmazlıklarda … tüketici hakem heyetlerine başvuru zorunludur. …
</mevzuat>
<arac_sonuclari>[{"arac": "cayma_suresi_kontrol", "baslangic_tarihi": "2026-04-03", "bitis_tarihi": "2026-04-17", "bugun": "2026-04-10", "doldu": false, "kalan_gun": 7, "kaynak_idler": ["TKHK-48-4", "MSY-9"]}, {"arac": "basvuru_yeri_belirle", "merci": "hakem_heyeti", "sinir_tl": 186000, "kaynak_idler": ["TKHK-68"], "uyari": null}]</arac_sonuclari>

```json
{"ozet": "İnternetten aldığınız lambayı gerekçe göstermeden iade edebilirsiniz. Cayma süreniz 17.04.2026'da bitiyor; 7 gününüz var.",
 "haklar": [{"hak": "Cayma hakkı", "aciklama": "Teslimden itibaren 14 gün içinde gerekçe göstermeden ve ceza ödemeden sözleşmeden dönebilirsiniz; bildirimi süre içinde göndermeniz yeterli.", "dayanak_madde_idleri": ["TKHK-48-4", "MSY-9"]},
            {"hak": "Bedelin iadesi", "aciklama": "Satıcı, iade ettiğiniz ürün anlaşmalı kargoya teslim edildikten sonra 14 gün içinde ödediğiniz tutarın tamamını geri ödemelidir.", "dayanak_madde_idleri": ["MSY-12-1"]}],
 "sure_degerlendirmesi": [{"tur": "cayma", "sonuc_metni": "Teslim 03.04.2026; cayma süresi 17.04.2026'da bitiyor. Süreniz dolmadı, 7 gün kaldı.", "doldu": false, "arac_sonucu_ref": "cayma_suresi_kontrol"}],
 "basvuru_yolu": {"merci": "hakem_heyeti", "aciklama": "Satıcı iadeyi kabul etmezse, 950 TL 186.000 TL'lik sınırın altında olduğu için tüketici hakem heyetine başvurabilirsiniz.", "dayanak_madde_idleri": ["TKHK-68"]},
 "adimlar": ["Satıcıya 17.04.2026'dan önce e-posta ya da site üzerinden yazılı cayma bildirimi gönderin.", "Ürünü satıcının belirttiği kargo ile geri gönderin ve gönderi belgesini saklayın.", "Para iadesi 14 gün içinde yapılmazsa tüketici hakem heyetine başvurun."],
 "gerekli_belgeler": ["Sipariş özeti veya fatura", "Cayma bildirimi ekran görüntüsü/e-postası", "Kargo gönderi belgesi"],
 "netlestirme_sorulari": [], "uyarilar": ["Bu uygulama hukuki danışmanlık değildir."], "reddedildi": false, "red_nedeni": null}
```
