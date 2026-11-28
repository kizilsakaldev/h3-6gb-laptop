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
