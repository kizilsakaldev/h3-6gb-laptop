# İlk ve son kareyle H3 video kuralları

Bir haftada yaptığımız hatalardan çıkan kurallar.

1. **Sanal bellek:** Windows'ta sanal belleği sabit 32–48 GB yap. Bir modeli kapatınca diğerini açmadan önce 20–30 sn bekle.
2. **Kamera:** Promptu `one single continuous shot, locked-off camera, no cuts, no zoom` ile aç. Hareketi kaba tarif et. Dönen nesne koyma.
3. **Uzuvlar:** İki karede gövde aynı yöne baksın, aynı anda tek uzuv hareket etsin. Prompta `exactly two arms, two hands` yaz.
4. **Ağız:** Konuşmayan karakterde promptu `Silent film.` ile aç. Ağzı kapalı tarif et; son karede diş ya da açık gülüş gösterme.
5. **Oran:** Kareyi videonun oranına önceden kırp (`gece.py` bunu kendisi yapıyor).
6. **Süre:** Hareketi süreye göre kur ("hareket 5. saniyede biter, sonra dur"). Uzun hareketi ara kareyle ikiye böl.
7. **Canlı sahne:** Küçük tetik → ortamın büyük tepkisi → iki farklı duygu. İlk kare olaydan önceki, son kare sonraki hâl. Ama her sahneye aynı kalıbı basma; olayı cümlenin anlamına göre seç.
8. **Fizik:** İlk ve son kare gerçekte mümkün olsun. Değişen her nesnenin son hâlini yaz ("kum saati boş" değil, "üst hazne boş, kumun hepsi altta"). İlk karede olmayan şey son karede belirmesin.
9. **Kare promptu:** Kısa tut. Işık sahnenin içindeki kaynaklardan gelsin, ölçek gerçekçi olsun.
10. **Ölç:** Rakamı kendin ölç (Görev Yöneticisi). Programın gösterdiği tepe VRAM gerçek doluluğu göstermiyor.
11. **Sunucuyu yeniden başlat:** Art arda üretimde sunucu RAM'i tam boşaltmıyor; bizde üçüncü klip 12 dakikadan 56 dakikaya çıktı. Her klipten sonra sunucuyu kapatıp aç (`gece.py` bunu kendisi yapıyor; kendi scriptini yazıyorsan Claude'a bunu ekletmeyi unutma).
12. **Süre sınırı:** Bir klip en fazla 10 sn; 12 sn'de bellek hatası alıyoruz. Uzun sahnede zincir kurun: bir klibin son karesi sonrakinin ilk karesi.
13. **Kodlayıcı:** Varsayılan 4B (görselde referansa daha sadık). Konuşmalı sahnede 32B: `<d>` etiketi yalnız onda çalışıyor, 4B tırnakla yazılan Türkçeyi bozuk söylüyor.
14. **Laptop:** Ekranı dahili grafiğe verin (Standart / Hybrid / MSHybrid). Bizde %98 dolu, 87 °C kart 65 °C'ye indi ve yarım GB VRAM açıldı.
15. **Sıra:** Görsel ve video modeli 6 GB'a birlikte sığmaz. Önce bir grubun karelerini, sonra videolarını üretin.
16. **Puan ve not:** Her klibe 1–7 puan verin, beğenmediğinize not yazıp yeniden isteyin. Her klibi etiketleyip indeksleyin.
