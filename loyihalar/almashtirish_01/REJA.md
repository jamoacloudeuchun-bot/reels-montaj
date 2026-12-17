# almashtirish_01 — videodagi 3 odamni to'liq almashtirish

Manba: `asl/video.mp4` (60 s, 720x900, 30 fps, musiqa bilan). Media git'ga kirmaydi.

## Vazifa
Odamlarning harakati va musiqa qoladi; odamlarning o'zi (yuz + gavda + kiyim) yangi odamlarga almashadi.
Foydalanuvchi: almashtiriladigan odamlar 100% rozi.

## Raqamlash (foydalanuvchi bilan kelishilgan, o'zgarmaydi)
Foydalanuvchi "1", "2", "3" deb yozib rasm yuboradi:
- **1** → kepkali odam, qora "GO UZBEKISTAN" futbolka, jinsi shim (videoda chapda boshlaydi)
- **2** → yosh yigit, oq-ko'k sport futbolka, qora shim (o'rtada)
- **3** → to'q ko'k "GO UZBEKISTAN" futbolka, kalta jinsi shim (o'ngda)
Har biri uchun: yuz rasmi + uzoqdan kiyimi bilan to'liq rasm.

## Ish tartibi
1. Avval 10 soniyalik sinov -> foydalanuvchi "zo'r" desa, qolgan 50 s.
2. Model: Wan 2.2 Animate (replace), pullik API (WaveSpeed, ~$0.08/s 720p, har odam = alohida o'tish).
3. Natijaga "AI bilan yaratilgan" belgisi tavsiya qilinadi.

## Rasmlar (2026-12-17 keldi)
- 1 (kepkali) <- `asl/odamlar/1a.png` (yuz+yarim gavda, yashil kaska, jigarrang kurtka), `1b.jpg` (yuz)
- 2 (yosh yigit) <- `asl/odamlar/2a.jpg` (to'liq gavda, ko'k kurtka, oq do'ppi-shapka), `2b.jpg` (yuz)
- 3 (to'q ko'k futbolkali) <- `asl/odamlar/3a.jpg` (to'liq gavda, chiziqli ko'ylak, oq shim), `3b.jpg` (yuz)
Model uchun asosiy referens: `kesh/ref_1.jpg` (1a, pastki izoh paneli kesilgan), `kesh/ref_2.jpg`, `kesh/ref_3.jpg`.
1-odamning to'liq gavdali rasmi yo'q: oyoq/shim qismini model o'zi to'qiydi.

## Holat
- api.wavespeed.ai tarmoqqa qo'shildi. API kaliti hali yo'q (foydalanuvchi muhit sozlamalarida qo'shadi).
