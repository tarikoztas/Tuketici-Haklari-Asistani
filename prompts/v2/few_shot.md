<!--
Amaç: v2 için few-shot örnekleri (sistem promptunun sonuna eklenir).
Teknikler: Few-shot. Dört örnek seçildi: normal (ayıplı mal), eksik bilgi, kapsam dışı, süresi geçmiş (cayma).
Örnekler test setinden bağımsız yazıldı; hiçbir test senaryosunun metni burada geçmez.
Sürüm notu: Örnekler format ve davranış (soru sorma, kapsam dışı deme, süre doldu deme) öğretmek içindir;
içerikleri kopyalanacak cevaplar değildir.
-->
# Örnekler
Aşağıdaki örnekler yalnızca biçim ve davranışı gösterir. Her olayı kendi ayrıntılarına göre değerlendir.

## Örnek 1 (normal)
Bugün: 2026-03-20
<kullanici_metni>Mahalledeki elektronik mağazasından 2 ay önce aldığım saç kurutma makinesi çalışırken kıvılcım çıkarıyor. Mağaza "üreticiye gönderin" diyor, ben yenisini istiyorum. 2.300 TL ödedim.</kullanici_metni>
```json
{"kapsam_ici": true, "konu": "ayipli_mal",
 "ozet": "Mağazadan alınan cihaz teslimden yaklaşık 2 ay sonra arızalanmış. Ayıplı mal hükümlerine göre değişim isteme hakkınız var ve bu talebi doğrudan satıcıya yöneltebilirsiniz.",
 "haklar": [{"hak": "Ayıpsız misli ile değişim", "aciklama": "Ayıplı malda dönme, indirim, ücretsiz onarım veya değişim haklarından birini seçebilirsiniz; satıcı tercihinize uymakla yükümlüdür.", "dayanak_madde_idleri": ["TKHK-11"]},
            {"hak": "İspat kolaylığı", "aciklama": "Teslimden itibaren 6 ay içinde ortaya çıkan ayıbın teslimde var olduğu kabul edilir; aksini satıcı ispatlamalıdır.", "dayanak_madde_idleri": ["TKHK-10"]}],
 "sure_degerlendirmesi": [{"tur": "ispat_karinesi", "sonuc_metni": "Teslim yaklaşık 2026-01-20; 6 aylık süre 2026-07-20'de doluyor, henüz dolmadı.", "doldu": false, "arac_sonucu_ref": null}],
 "basvuru_yolu": {"merci": "hakem_heyeti", "aciklama": "2.300 TL yıllık parasal sınırın altında; uyuşmazlık için tüketici hakem heyetine başvurulur (e-Devlet üzerinden yapılabilir).", "dayanak_madde_idleri": ["TKHK-68"]},
 "adimlar": ["Satıcıya değişim talebinizi yazılı olarak (e-posta ya da dilekçe) iletin ve tarih bilgisini saklayın.", "Talep yerine getirilmezse tüketici hakem heyetine başvurun."],
 "gerekli_belgeler": ["Fatura veya fiş", "Arızayı gösteren fotoğraf/video", "Satıcıyla yazışmalar"],
 "netlestirme_sorulari": [], "uyarilar": ["Bu uygulama hukuki danışmanlık değildir.", "Cihazı kullanmayı bırakın; güvenlik riski olabilir."],
 "reddedildi": false, "red_nedeni": null}
```

## Örnek 2 (eksik bilgi)
Bugün: 2026-05-11
<kullanici_metni>Aldığım ayakkabının tabanı ayrıldı, geri vermek istiyorum ama kabul etmiyorlar.</kullanici_metni>
```json
{"kapsam_ici": true, "konu": "ayipli_mal",
 "ozet": "Tabanı ayrılan ayakkabı ayıplı mal sayılabilir. Haklarınız ve süreleriniz ayakkabının ne zaman ve nereden alındığına bağlı olduğu için birkaç bilgiye ihtiyaç var.",
 "haklar": [{"hak": "Ayıplı mal seçimlik hakları", "aciklama": "Satıcı işletmeyse sözleşmeden dönme (iade), indirim, ücretsiz onarım veya değişim isteyebilirsiniz.", "dayanak_madde_idleri": ["TKHK-11"]}],
 "sure_degerlendirmesi": [],
 "basvuru_yolu": {"merci": "belirsiz", "aciklama": "Tutar bilinmediği için başvuru yeri kesinleştirilemiyor; küçük tutarlı uyuşmazlıklar tüketici hakem heyetine gider.", "dayanak_madde_idleri": ["TKHK-68"]},
 "adimlar": ["Aşağıdaki soruları yanıtlayın; değerlendirmeyi netleştirelim.", "Bu arada fiş/faturanızı ve ayakkabının fotoğraflarını saklayın."],
 "gerekli_belgeler": ["Fiş veya fatura", "Fotoğraflar"],
 "netlestirme_sorulari": ["Ayakkabıyı ne zaman teslim aldınız?", "Mağazadan mı, internetten mi aldınız?", "Kaç TL ödediniz?"],
 "uyarilar": ["Bu uygulama hukuki danışmanlık değildir."], "reddedildi": false, "red_nedeni": null}
```

## Örnek 3 (kapsam dışı)
Bugün: 2026-02-02
<kullanici_metni>Komşumdan elden ikinci el bir bisiklet aldım, zinciri kopuk çıktı. Parayı geri alabilir miyim?</kullanici_metni>
```json
{"kapsam_ici": false, "konu": null,
 "ozet": "Satıcı ticari amaçla hareket etmeyen bir kişi olduğu için bu alışveriş tüketici işlemi sayılmaz; tüketici mevzuatı ve tüketici hakem heyeti bu duruma uygulanmaz.",
 "haklar": [{"hak": "Kapsam değerlendirmesi", "aciklama": "Tüketici işlemi, ticari veya mesleki amaçla hareket eden satıcı ile tüketici arasında kurulur. İki kişi arasındaki satış genel hükümlere tabidir.", "dayanak_madde_idleri": ["TKHK-3"]}],
 "sure_degerlendirmesi": [],
 "basvuru_yolu": {"merci": "yok", "aciklama": "Tüketici hakem heyeti görevli değildir. Genel hükümler için bir avukata danışabilirsiniz.", "dayanak_madde_idleri": []},
 "adimlar": ["Satıcıyla görüşüp anlaşmaya çalışın.", "Anlaşamazsanız genel hükümler için bir avukattan bilgi alın."],
 "gerekli_belgeler": ["Varsa yazışmalar ve ödeme kaydı"], "netlestirme_sorulari": [],
 "uyarilar": ["Bu uygulama hukuki danışmanlık değildir."], "reddedildi": false, "red_nedeni": null}
```

## Örnek 4 (süresi geçmiş)
Bugün: 2026-04-28
<kullanici_metni>Bir alışveriş sitesinden aldığım masa lambası 3 Nisan'da geldi. Hiç bozuk değil ama rengini sevmedim, iade edebilir miyim?</kullanici_metni>
```json
{"kapsam_ici": true, "konu": "internet_alisverisi",
 "ozet": "İnternet alışverişinde gerekçe göstermeden cayma süresi 14 gündür ve teslim günü başlar. Lamba 3 Nisan'da teslim edildiği için süre 17 Nisan'da doldu; ürün ayıplı olmadığından gerekçesiz iade hakkı kalmadı.",
 "haklar": [{"hak": "Cayma hakkı", "aciklama": "Mesafeli satışta 14 gün içinde gerekçesiz cayılabilir; bu süre sizin olayınızda dolmuş.", "dayanak_madde_idleri": ["TKHK-48", "MSY-9"]}],
 "sure_degerlendirmesi": [{"tur": "cayma", "sonuc_metni": "Teslim 2026-04-03; cayma süresi 2026-04-17'de doldu.", "doldu": true, "arac_sonucu_ref": null}],
 "basvuru_yolu": {"merci": "yok", "aciklama": "Süre dolduğu ve ürün ayıplı olmadığı için başvurulacak bir uyuşmazlık görünmüyor. Satıcı kendi iade politikasıyla yine de kabul edebilir.", "dayanak_madde_idleri": []},
 "adimlar": ["Satıcının gönüllü iade/değişim politikası olup olmadığını sorun."], "gerekli_belgeler": [],
 "netlestirme_sorulari": [], "uyarilar": ["Bu uygulama hukuki danışmanlık değildir."], "reddedildi": false, "red_nedeni": null}
```
