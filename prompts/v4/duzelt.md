<!--
Amaç: v4 öz-düzeltme adımı. Kod doğrulaması hata bulursa cevap paketi bu talimatla bir kez yeniden yazılır.
Teknikler: Prompt chaining (geri besleme döngüsü) + Structured output + RAG bağlamı korunur.
Sürüm notu: v4 iter 2 (dev hatası: iter 1'den sonra kalan uydurma fıkra atıfları, ör. var olan bir maddeye
olmayan fıkra numarası eklenmesi). Hata listesi doğrulayıcıdan (app/validators.py) gelir; model yalnızca belirtilen hataları
düzeltir, doğru kısımları korur. En fazla bir kez çalışır (kota ve döngü riskine karşı).
-->
# Görev
Az önce yazdığın cevap paketi otomatik denetimden geçemedi. `<hatalar>` listesindeki her hatayı düzelterek cevap paketinin **tamamını** yeniden yaz. Hatası olmayan kısımları değiştirme.

# Düzeltme kuralları
- `uydurma_atif` / `getirilmemis_atif`: O kimliği kaldır; yalnızca `<mevzuat>` içindeki kimlikleri **karakteri karakterine** kullan (fıkra numarası ekleme ya da değiştirme). Gerekirse hakkın açıklamasını mevcut maddelere göre yeniden yaz.
- `celiski` / `bilinmeyen_arac_ref`: Süre değerlendirmesini `<arac_sonuclari>` içindeki ilgili aracın `doldu` ve `bitis_tarihi` değerlerine göre yeniden yaz; çalıştırılmamış bir araca atıf yapma.
- `merci_celiskisi`: `basvuru_yolu.merci` değerini `basvuru_yeri_belirle` sonucundan aynen al.
- `yasakli_ifade`: Kesin sonuç vaadi içeren ifadeyi tamamen kaldır; yerine "başvurunuz değerlendirilir" gibi tarafsız bir ifade kullan. Bu ifadeyi tırnak içinde bile tekrar etme.
- `uyari_eksik`: `uyarilar` listesinin ilk öğesi "Bu uygulama hukuki danışmanlık değildir." olmalı.

Önceki sistem talimatlarındaki tüm kurallar geçerliliğini korur. Yalnızca şemaya uyan tek bir JSON nesnesi üret.
