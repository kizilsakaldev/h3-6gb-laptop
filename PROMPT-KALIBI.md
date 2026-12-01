# Prompt kalıbı

Her klipte aynı kalıbı kullanıyoruz. Önce karelerin videonun hangi saniyesine denk geldiğini yazıyoruz, sonra hareketi saniye saniye anlatıyoruz.

## İlk + son kare videosu (FL2VA)

```text
How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the target video; Picture 2 (from Shot 1) aligns with the 6.00-second mark of the target video.

integrated_multimodal_description: [Shot 1] Silent film. One single continuous shot, locked-off camera, no cuts, no zoom. <Karakteri bir cümleyle tarif edin> begins exactly as Picture 1. [0–2 s] <ilk iki saniyede ne oluyor>. [2–5 s] <sonra ne oluyor; hareket 5. saniyede biter>. [5–6 s] he stays still. In the background <küçük bir hareket: perde kıpırdar, buhar yükselir, ışık titrer>. His mouth stays closed. The shot settles into the composition of Picture 2 at the end.

overall_soundscape: <ortam sesi>

non_diegetic_music: none
```

- `6.00` yerine klibin süresini yazın (en fazla 10 sn).
- Arka plana küçük bir hareket ekleyin; yoksa karakterin arkası resim gibi duruyor.
- Konuşmayan karakterde tarife `Silent film.` ile başlayın. Prompta konuşma olmasa bile model ağzı oynatabiliyor, ağzı kapalı tarif edin.

## Konuşmalı klip (yalnız 32B kodlayıcı)

Repliği `<d>` etiketiyle yazın:

```text
... She looks at the camera and says clearly and at a normal pace, in Turkish: <d>[Turkish] Yağmur dinmeden çıkma. Sana bir çay daha koyayım.</d> ...
```

`<d>` etiketi yalnız 32B kodlayıcıda çalışıyor; 4B bu etiketi kabul etmiyor. 4B'de repliği tırnak içinde yazarsanız Türkçeyi çok bozuk söylüyor.

## Kare (H3-Image) ve karakter referansı

4 referans veriyoruz: önden, çaprazdan, yandan ve tam boy. Kare promptunun başı:

```text
<Picture 1>, <Picture 2> and <Picture 3> show the same character's head from the front, in three-quarter view and in side profile; <Picture 4> shows the same character full-body from the front. This character is <Subject 1>. <Subject 1> keeps exactly this design: <kafa, saç/sakal, kıyafet, renkler; kısa ve somut>. Only his pose, expression, lighting and surroundings change; the background of the references is not used.
```

Ardından sahneyi kısa yazın. Işık sahnedeki kaynaklardan gelsin, ölçek gerçekçi olsun. Son kare için ilk kareyi referans olarak geri verin ve yalnız tek bir şeyi değiştirin.
