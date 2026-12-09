# Digest 2 — checkpoint 13-18 (2026-10-30 .. 2026-11-01)

Manba: E:\Temp\agy\group2.txt (to'liq o'qildi, 1705 qator). Sirlar [yashirilgan] deb belgilangan.

Umumiy kontekst: Foydalanuvchi MuhammadSodiq (Admin ID 7141955036), repo github.com/zephcodeer/uzkdrama-bot (branch main), workspace E:\Agent\Drama Bot. Bot @uzkdrama_app (ID 8965224954), saqlash kanali (storage) -1004336427887 (havola formati https://t.me/c/4336427887/<msg_id>), yangi ommaviy kanal @uz_kdramalar (-1003845843606).

## 1. Xronologiya

- 2026-10-30 (CP13, step 9172):
  - To'liq 11 quyi tizimli audit (commit 123cb63): WAL, ro'yxatdan o'tish, referral, `increment_views`, bookmark, bildirishnoma, promo/VIP, qidiruv shovqin filtri, Telegram copy yetkazish tekshirildi.
  - "Hovli (Avlu) 1-2 fasl": kod 340, 123 qism (msg 3208..3329), "10-11-qism" birlashtirilgan, HD poster posters/hovli-avlu.jpg (d7a6477).
  - Search Aliases arxitekturasi (511be10).
  - Marvel: [341] Vanda va Vijn (WandaVision) 9 qism (3330..3338); [342] Vijnning izlanishi / Vijinning jumbog'i (Vision Quest 2026) davom etmoqda, 2 qism (3340..3341) (11f2dde).
  - Smart Season Switcher / Franchise Navigation (117c9da).
  - Deep stress diagnostika (8de7c1a).
  - What If...? S1 [343] (3342..3350), S2 [344] (3351..3359).
  - "Samoviy ishq" chalkashligi: 3371..3390 qismlari kod 121 (Crash Landing on You) emas, boshqa drama ekan -> kod 121 (dorama_id=21) 0 qismga qaytarildi.
- 2026-10-31 (CP14, step 9678):
  - Foydalanuvchi "mana shumi? shu bo'lishi kerak" -> 3391..3410 qabul qilindi: Samoviy ishq kod 121, 20 qism, 1080p WEB-DL, aslida Stairway to Heaven (2003); Crash Landing on You bilan chalkashlik hal qilindi, poster 1000x1500 HD bilan almashtirildi (5d34672).
  - Qimor reklamasiga qarshi huquqiy/axloqiy disclaimer (8de770d, 422bd61).
  - 12 ta animatsion custom emoji ID integratsiyasi (395c353).
  - "Superqiz (Supergirl 2026)" kod 345, 108 daqiqa film (msg 3411), CW Melissa Benoist posteri (ef9b9d5, 1cc26dc).
  - "Doktor X, Oq Mafia" (kod 101): 'Tugallangan' -> 'Ongoing' (kutilgan 10, yuklangan 5) (1318441).
  - "Yuragimni quvvatla" (kod 242) 9-qism msg 3412, jami 10 (5701984).
  - "Agent Kimning qaytishi / Menejer Kim 2025" kod 346, 10 qism (3413..3422), So Ji-sub (66f9903).
  - scripts/build_poster_curator.py yozildi (OMDb orqali 189/246 muqobil poster).
- 2026-10-31 (CP15, step 10492):
  - Foydalanuvchi poster curator g'oyasini rad etib, barcha dramalar ro'yxatini so'radi.
  - Xalk 1 (4590), Xalk 2 / The Incredible Hulk 2008 (4591), Ayol Halk / She-Hulk 2022 (4592..4600) qo'shildi (kod 348 = Incredible Hulk, CP17 dan ma'lum).
  - Qidiruv/imlo tuzatish (da6ea9e); drama_links_2026-10-31.md dan 129 ta yangi Kdrama: kodlar 351..479, 1608 qism, katalog 379 drama / 4894 qism (04cb3a6).
  - "Yuragimni quvvatla" 9-qism msg 3412 -> 5051 (612797d).
  - 129 ta curated HD poster qo'llandi (scripts/apply_129_curated_posters.py), faqat kod 467 AsianWiki 403 xatosi.
- 2026-11-01 (CP16, step 10979):
  - Dorama 480 "Mukammal ish / Dead-End Job 2026", 1-6 qism msg 5057, 5052, 5053, 5054, 5055, 5056 (62201ad).
  - Inline Query rejimi (27fbf72), "Allaqachon mavjud" 1-klik taklif tizimi (e9f94ee), tugma format glitchi tuzatildi (dc7d237).
  - 6-qismlar: kod 168 "100 kunlik yolg'on" -> 5058, kod 101 Doktor X -> 5059 (33ae5f5). Katalog 380 drama / 4902 qism.
  - @uz_kdramalar kanali ochildi, bot admin qilindi, 10 flagman drama + pinned xush kelibsiz post joylandi (scripts/publish_10_doramas.py).
- 2026-11-01 (CP17, step 11410):
  - Foydalanuvchi kanaldagi postni qo'lda tahrirlaganda tugmalar yo'qolishi muammosi (premium emoji uchun edit qilgan). 10 drama quote/blockquote uslubida qaytadan joylandi (msg 15..24, pinned 25) (scripts/publish_10_doramas_quotes.py).
  - Majburiy obuna + `/post` + `edited_channel_post` hook (af28872); chuqur audit (5fb0b70); server crash (can't parse entities) ildiz tuzatish (7efe98d).
- 2026-11-01 (CP18, step 11726):
  - Barcha 317 custom emoji telegram_emojis_preview.html dan emojis.py ga kiritildi, `ce()` qayta faollashtirildi (86eae20, cddfe70; 7a1df02).
  - Mukammal ish 7 (msg 5060) va 8 (msg 5061, final) qismlar, status "Tugallangan (8/8 qism)", @uz_kdramalar post ID 28.
  - So'nggi so'rov: o'zbek seriali "Bechoralar" (Davom etmoqda), 42 qism msg 5064..5105, poster fayli berilgan; kanalda e'lon QILINMASIN.

## 2. Arxitektura/dizayn qarorlari va sabablari

- Search aliases: doramas jadvaliga `aliases TEXT DEFAULT ''`, `search_doramas` aliasni ham qidiradi. Sabab: kod 111 ("Aqldan ozgan ammo hammasi joyda") foydalanuvchilar fansub/TV nomlari ("telba bo'lsa ham mayli", "it's okay to not be okay") bilan qidiradi; qidiruvda ham chiqsin deb. Ko'p so'zli so'rovlarda soxta moslik oldini olish uchun `min_req_informative` `f"{title} {aliases}"` bo'yicha saqlandi.
- Season Switcher: `series_group TEXT DEFAULT ''` ustuni, `get_related_seasons(dorama_id)` (database.py), `dorama_detail_kb` (keyboards.py) epizodlar tepasida `[ 🟢 1-fasl (9) ] [ 2-fasl (9) ]` tugmalari. Bog'langanlar: what-if (343, 344), squid-game (311, 312, 315), wednesday (319, 320).
- Aliaslar UI captionida ko'rsatilmaydi (CP17): ichki qidiruv kalitlari, captionga 150 belgigacha qo'shib 1024 limitdan oshiradi. (Eslatma: CP13 da `show_dorama_detail` "📜 Boshqa nomlari" ko'rsatardi — keyin olib tashlangan.)
- HTML ni hech qachon slice qilmaslik: `caption[:1015]` teglarni kesib "Can't find end tag ..." beradi. Yechim: ravshan matnni (`raw_desc` <= 170 belgi) avval qisqartirib, keyin escape qilib teg o'rash; huquqiy disclaimer qisqartirildi; HTML parse xatosida teglarsiz plain-text fallback (`show_dorama_detail`, `render_text_screen`). Barcha 380 caption maks 848 belgi (scripts/test_all_captions.py).
- Poster standarti: 500x750 Lanczos RGB JPEG, `posters/code_{code}.jpg`; curated 129 poster AsianWiki/TMDB dan.
- Kanal strategiyasi: butun 380 dramani kanalga tashlamaslik; bot = bosh baza/qidiruv, kanal = vitrina (10 flagman + pinned navigatsiya + yangi qism e'lonlari). Sabab: spam oldini olish, viral o'sish.
- Majburiy obuna `@uz_kdramalar`: bot foydalanuvchilarini kanalga o'tkazish uchun; a'zolik tekshirilgach darrov maqsadga redirect.
- Kanal postlari: `<blockquote>`, `<blockquote expandable>` sinopsis, davlat bayroqlari, deep-link `https://t.me/uzkdrama_app?start={code}`. Sabab: foydalanuvchi premium emoji ishlatmoqchi, qo'lda edit tugmani o'chirgani uchun botning o'zi qayta joyladi.
- Tugma matni: `InlineKeyboardButton.text` da HTML ishlamaydi -> oddiy matn + `icon_custom_emoji_id`.
- Poster curator (HTML, A/B tanlash, Arounda palitrasi #FF6D29/#453027/#161316/#BABABA/#FFFFFF, PUBLIC kenglikdagi grotesk) yaratildi, lekin foydalanuvchi CP15 boshida "bu bo'lmas ekan" deb rad etdi va o'rniga drama ro'yxati so'radi; keyin foydalanuvchi o'zi HTML da 129 poster tanladi.

## 3. Aniq nomlar

Fayllar: bot.py, database.py, keyboards.py, emojis.py, config.py, userdata.db (jadval `dorama_subscribers`), doramas.db, posters/, YANGI_DRAMALAR_ROYXATI.txt, DRAMALAR_ROYXATI.txt, poster_curator.html.
Skriptlar (scripts/): deep_bot_diagnostics.py (6 bosqichli; 3956 -> 5762 inline tugma tekshiruvi, 64 bayt callback, qatorda <=8 tugma, 19 qidiruv edge-case), build_poster_curator.py, apply_curated_posters.py (rejalashtirilgan), apply_129_curated_posters.py, publish_10_doramas.py, publish_10_doramas_quotes.py, test_all_captions.py, patch_all_escapes.py (yozilgan, ishga tushirilmagan), fix_467_poster.py (rejalashtirilgan).
Funksiyalar: database.py: `search_doramas`, `match_token` (x<->h uyg'unlashuvi: rux<->ruh, "guruh" ≠ "ruh"), `UZBEK_NUM_WORDS`, `DIGITS_TO_UZBEK`, `COMMON_STOPWORDS` (+ta, dona, nafar), `get_related_seasons`, `increment_views`, `apply_sqlite_pragmas` (+`PRAGMA busy_timeout = 30000`), `add_episode`. bot.py: `show_dorama_detail`, `send_episode`, `cb_view_dorama`, `cb_get_ep`, `render_text_screen`, `is_user_channel_member`, `sub_required_kb`, `send_sub_required_notice`, `cb_sub_check`, `is_admin_user`, `@router.edited_channel_post()`. keyboards.py: `dorama_detail_kb`. emojis.py: `ce()` -> `<tg-emoji emoji-id="...">`.
Config: REQUIRED_CHANNEL_ID, REQUIRED_CHANNEL_USERNAME, REQUIRED_CHANNEL_URL, STORAGE_CHANNEL_ID.
Jadval/ustunlar: doramas (id, code, title, slug, genre, year, country, category, status, total_episodes, poster_url, description, aliases, series_group), episodes (kanonik ustun `file_id`, `telegram_file_id` YO'Q), dorama_subscribers (userdata.db).
Admin komandalar: `/update` ("✨ GitHub'dan Yangilash"), `/send <user_id> <code_yoki_nom>`, `/msg <user_id> <matn>`, `/post <kod|so'rov> [qism]`; foydalanuvchi tugmasi "[🎬 Allaqachon bor ({kod}-kod)]"; inline qidiruv `@uzkdrama_app <query>` (jsDelivr CDN thumbnail).
Animatsion emoji ID lar (foydalanuvchi bergan 12 ta) emojis.py/keyboards.py/bot.py ga kiritilgan; tugma ikoni icon_custom_emoji_id="5348125953090403204".
Kanal post ID lari: birinchi to'plam: 103->3, 104->4, 106->5, 109->6, 227->7, 274->8, 242->9, 101->10, 168->11, 480->12; qayta joylash msg 15..24 + pinned 25; Mukammal ish final posti 28.
Flagman 10 drama kodlari: 103 Alvon yuraklar, 104 Biz barchamiz o'likmiz, 106 Darbadar ruh, 109 Biznes taklifi, 227 12 Farishta, 274 Yovuz ruh, 242 Yuragimni quvvatla, 101 Doktor X, 168 100 kunlik yolg'on, 480 Mukammal ish.
Katalog o'lchamlari: 244/3242 -> 246/3274 -> 379/4894 -> 380/4902 (+Bechoralar kutilmoqda).
Eslatma: OMDb API kaliti (CP14 da) [yashirilgan].

## 4. Foydalanuvchi qoidalari, afzalliklar, g'azab joylari

- Til/ohang: o'zbek, jonli, erkin, texnik; aniq, tezkor, lo'nda, xolis sparring-partner, no-slop, sycophancy yo'q; "Brutal Evaluator" (zaif farazlarni fosh qil, kanalni spamdan himoya qil).
- Tekshirish qoidasi: dorama bog'langan/ishlayapti deb real kanal msg ID larini tekshirmay va test so'rovlarsiz aytma.
- Ma'lumot yaxlitligi: message ID, file_id, callback data tuzilmasini buzma.
- Dizayn: foydalanuvchi bergan 2 rasmga (Arounda va PUBLIC) qat'iy amal qil.
- HTML sanitizatsiya: formatlangan HTML ni slice qilma; dinamik matnni `html.escape` qil.
- Foydalanuvchi qoidalari/xohishlari: qimor reklamali dramalar ostida "biz targ'ib qilmaymiz" disclaimeri; oddiy emoji emas, animatsion ID lar; kanalda "Bechoralar" haqida AYTILMASIN; kanalda faqat Janubiy Koreya/Xitoy kabi Osiyo dramalari; animatsiyasi yo'q emojilarni foydalanuvchiga ber (ro'yxat so'ragan); premium emojilar karta ko'rinishida screenshotdagidek bo'lsin ("rasm dek bo'lsin"); yangi qism chiqsa kanalga "8-qism joylandi" deb yuborilsin, Telegram API orqali bot o'zi boshqarsin.
- G'azablangan joylar: (a) botdagi posterlar noto'g'ri tanlanishi ("sen posterlarni xato qo'yvosan"); (b) "Samoviy ishq" noto'g'ri drama ulangani; (c) "Doktor X tugallanmagan!" (status xato edi); (d) kanalda postni edit qilsa tugmalar yo'qolishi; (e) premium emojilar "nega yo'q?"; (f) foydalanuvchi poster curator g'oyasini rad etdi ("bu bo'lmas ekan"); (g) "100 kunlik yolg'on" takroriy so'rovga "ruxsat berish" xatosi sabab javob yozish kerak bo'ldi.
- Foydalanuvchi "hozircha hech narsa qilma"/rejalashtirish tartibi bu davrda eslatilmagan; amaliy ish uslubi: tez ingest, test, commit+push, `/update` eslatmasi.

## 5. Xatolar va tuzatishlar (Errors & Fixes)

- UnicodeEncodeError charmap/cp1252 (Windows terminal): `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`, yoki emoji print qilmaslik / UTF-8 faylga yozish.
- PowerShell `python -c` qo'shtirnoq/`<` operatori xatosi: murakkab kod alohida scripts/*.py fayllarda.
- `AttributeError: 'MessageId' object has no attribute 'caption'`: `bot.copy_message` MessageId qaytaradi; `bot.forward_message` ishlatildi (to'liq Message).
- `AssertionError: old_bot_fetch not found`: bot.py da \r\n; ishlashdan oldin aniq baytlarni tekshirish, xom UTF-8 o'qish.
- CRLF vs LF git diff shishishi (database.py): `.replace(b'\r\n', b'\n')` bilan git indeksiga moslash.
- Qidiruv aliaslarda soxta moslik: `min_req_informative`.
- `telegram_file_id` ustuni yo'q: kanonik `file_id`.
- AsianWiki 403 (kod 467 HEAVENLYFORESTPOSTER.JPG): Wikimedia URL Tada,_Kimi_wo_Aishiteru.jpg (hali yuklanmagan edi).
- Server `git pull` doramas.db overwrite: `git checkout doramas.db` dan keyin `git pull origin main`.
- `<tg-emoji>` inline tugma matnida xom chiqdi: `icon_custom_emoji_id` (dc7d237).
- Telegram klienti qo'lda edit paytida reply_markup tashlaydi: `edited_channel_post` handler `Kodi: <num>` ni topib tugmani qayta qo'yadi; msg 12 `edit_message_reply_markup` bilan tiklandi.
- Server crash "can't parse entities: Can't find end tag ... \"b\"/\"tg-emoji\"" (bot.py ~747/755 `show_dorama_detail`, `cb_view_dorama` ~1054): ildiz sabab `caption[:1015]` + kod 348 (Incredible Hulk) caption 1129 belgi; 7efe98d bilan hal qilindi.
- `cb_get_ep` referral qulfini kanal obunasidan oldin tekshirardi: tartib tuzatildi (5fb0b70).
- `ModuleNotFoundError: No module named 'config'` scripts/ dan: `sys.path.insert(0, os.getcwd())`/base_dir.

## 6. Hal bo'lmagan / yarim qolgan ishlar

- scripts/patch_all_escapes.py yozilgan, lekin ishga tushirilmagan: `user.first_name`, `call.from_user.first_name`, `query`, `suggestion_text`, `text_to_send`, inline qidiruv elementlariga `html.escape`; keyin `python -m py_compile bot.py`, commit "fix(security): sanitize all user-controlled inputs...", push, foydalanuvchiga `/update`.
- Kod 467 posteri (Wikimedia URL) yuklanishi, deep_bot_diagnostics qayta ishga tushirish va 129 poster commit/push (CP15 oxirida kutilgan; CP16 da Git Head 33ae5f5 — bajarilgani aniq yozilmagan).
- scripts/apply_curated_posters.py (poster curator eksport kodini qabul qilish) hech qachon yaratilmadi; poster_curator.html generatsiyasi ham kerak bo'lmay qoldi.
- 3371..3390 xabarlari (boshqa "#SAMOVIY_ISHQ" seriali, 20 qism) hali biriktirilmagan; ehtimol kod 345 ga (lekin 345 keyin Superqiz bo'ldi) — qaysi drama ekani noaniq.
- Yangi qism chiqqanda avtomatik kanal-post hook (add_episode/admin panelda toggle) — rejalashtirilgan, `/post` qo'lda bor; avtomatik toggle yozilgani tasdiqlanmagan.
- "Bechoralar" (42 qism, msg 5064..5105, poster CleanMedia\www.youtube.com\Images\maxresdefault.webp.webp) hali kiritilmagan: poster ko'chirish, keyingi bo'sh kod (kod 481 bo'lishi mumkin, tasdiqlanmagan), doramas.db yozuvi (category o'zbek seriali, status "Davom etmoqda", year 2026, country O'zbekiston), 42 `add_episode`, test copy (5064, 5105), admin ga detail karta, commit/push, `/update` eslatmasi; kanalga e'lon QILMASLIK.
- Animatsiyasiz emojilar ro'yxatini foydalanuvchiga berish topshirig'i (CP17) natijasi aniq yozilmagan.
- Poster aniqligi: ayrim avtomatik tanlangan posterlar noto'g'ri bo'lishi ehtimoli (foydalanuvchi shikoyati) to'liq hal bo'lgani yozilmagan.

## Eng muhim xulosa
1. Katalog bu davrda 244 -> 380 dramaga (4902 qism) o'sdi; qism ID lari storage kanal (-1004336427887) xabarlariga bog'langan, "file_id" kanonik ustun.
2. Qidiruv: aliases, o'zbekcha raqam so'zlari va x/h uyg'unlashuvi; fasllar `series_group` + `get_related_seasons` bilan bog'lanadi.
3. Eng og'ir xato: formatlangan HTML captionni slice qilish (can't parse entities) — hech qachon HTML slice qilma, dinamik matnni `html.escape` qil; patch_all_escapes.py hali ishga tushirilmagan.
4. @uz_kdramalar kanali + majburiy obuna + `/post` + `edited_channel_post` hook ishlaydi; kanalga faqat flagman/yangi qism e'lonlari, "Bechoralar" kanalda aytilmasin.
5. Ochiq: Bechoralar (42 qism) kiritish, 3371..3390 yetim qismlar, escape patch, kod 467 posteri; Windows/PowerShell uchun murakkab kodni scripts/*.py da yoz, \r\n va cp1252 ga e'tibor ber.
