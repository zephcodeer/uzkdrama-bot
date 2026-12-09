# Digest 0 — Checkpoint 0–6 (2026-10-25 .. 2026-10-26)

Manba: group0.txt (7 ta checkpoint). Loyiha: Telegram dorama bot, papka `E:\Agent\Drama Bot` (eslatma: checkpoint'larda yo'l `E:\Agent\Drama Bot` deb yozilgan). Foydalanuvchi: MuhammadSodiq, Admin ID `7141955036`. Bot username avval `@uzdramalar_bot`, CP2 dan boshlab `@uzkdrama_app` (nomi "uz Dramalar (Doktor X)"). Maxfiy "vault"/storage kanal ID: `-1004336427887`. Sirlar (bot token, OMDb kalit, API hash) [yashirilgan].

## 1. Xronologiya
- 10-25 (CP0, ~15:20Z): Stek: aiogram 3 + SQLite + Telethon. Doktor X (Oq Mafia, kod 101) ning 1–3 qismi yuklangan (CDN 4–12 qism 404). 12 ta custom emoji. Poster muammosi: `minxo.tv` suv belgisi, foydalanuvchi aktrisa rasmini rad etdi, "haqiqiy dorama posteri (sarlavha tipografiyasi bilan)" talab qildi. OMDb kaliti `.env` ga qo'shildi [yashirilgan].
- 10-25 (CP1, ~16:37Z): Poster OpenCV Telea inpaint bilan tozalandi (`posters/doktor_x_clean_poster.jpg`, 768x960, 118 KB). Karta metama'lumoti (janr, status Ongoing, Jami/Yuklangan). 4–5 qism uzmovi/sherlar.net/k1.qnbuz.net dan olindi. `turbo_downloader.py` (16 oqim Range). `nvenc_upscaler.py` (RTX 3060 h264_nvenc 1080p). Referral qulf, VIP tizimi dizayni, `database.py` migratsiyasi.
- 10-25 (CP2, ~18:16Z): Raqobatchi `@dramalar_bot` narxlari (10k/40k/60k/100k) skrinshotidan narxlar qayta belgilandi. Referral "qism bilan hisoblanadi" qoidasi. Ep 4–5 1080p ga NVENC bilan upscale qilindi, 1–5 DB da 1080p qilindi. Foydalanuvchi 24 ta animatsion custom emoji ID berdi. 4 ta skrinshot-bug fix (ikki emoji, qidiruv jim qolishi, "Raqobatchida 40,000" matni oshkor bo'lib qolgani).
- 10-26 (CP3, ~02:24Z): Oracle (bepul server) ishlamadi; foydalanuvchi 3 skrinshotdagi 33 ta K-drama ni botga avtomatik joylashni topshirdi ("/boost", 6 soat, uxlaydi, noutbuk uxlamasin). `populate_all_doramas.py` bilan 33 drama (kod 101–134). `keep_awake.py`. Ovchi itlar 1-fasl (ID 18, kod 118) ok.ru dan yuklandi/yuklanmoqda; 2-fasl havolalari berildi.
- 10-26 (CP4, ~10:32Z): `failed to get HTTP URL content` xatosi tuzatildi, to'liq audit. Foydalanuvchi: internet qotgan, "kechqurungacha Telegramga video yuklama" (upload pauza). Ep 6–8 va S2 Ep 1–5 diskda tayyor, yuklash to'xtatilgan.
- 10-26 (CP5, ~13:38Z): Reply keyboard olib tashlandi, menu tugmasi (set_my_commands/set_chat_menu_button), safe_answer. Ovchi itlar S1 8/8, S2 5/5 yuklandi. FreeKino PlayerJS dekodlandi. Keyingi vazifa: Ojiz qahramon 1-fasl (faqat 1-fasl).
- 10-26 (CP6, ~15:23Z): 1xbet reklamali uzmovi nusxalar o'chirildi, toza iDUB.TV nusxa bilan almashtirildi. Ojiz qahramon 2-fasl (ID 36, kod 136) mover.uz dan: pipeline yozildi, ishga tushirishga tayyor. Ovchi itlar S2 7/7.

## 2. Arxitektura/dizayn qarorlari va sababi
- `copy_message` + `protect_content=True`: forward/saqlash/screenshotni bloklaydi (kontent himoyasi).
- Qisqa raqamli kino kodlari (101...): TikTok/Reels'da ulashish oson; `/start 101` deep-link.
- Telethon turbo uploader: 12 parallel `SaveBigFilePartRequest` + `cryptg`; sabab: oddiy Telethon ~200 KB/s (825 MB = 63 daq), yangisi 4–8 MB/s (1.5–2 daq).
- Video kartasi posterdan (`uploader.get_video_meta_and_thumb`): Telegram'da qora 00:00 thumbnail muammosi (15-soniyada qora intro).
- Poster mahalliy fayl (`FSInputFile`), URL emas: Telegram tashqi URL fetch qilganda 404/blok bo'lsa xato beradi. Mobil lag oldini olish uchun poster ~118 KB va kartada emoji soni cheklangan (RLottie).
- Custom emoji: tugmalarda `icon_custom_emoji_id` (matnda unicode emoji bo'lmasligi shart, aks holda ikki ikon); xabarlarda `ce('nom')` yordamchisi (`<tg-emoji>`). ID'lar foydalanuvchi @TgEmojis orqali beradi; tasdiqlanmagan ID `DOCUMENT_INVALID` beradi.
- Referral qulf: Ep 1–3 bepul; Ep N uchun `required_refs = N - 3` (har qism alohida referral); VIP/Admin hammasini ochadi. Sabab: foydalanuvchi "1 do'st hammasini ochmaydi, qism bilan hisoblanadi" dedi. Havola `t.me/<bot>?start=ref_<user_id>`.
- VIP narxlari (raqobatchidan arzon): 1 oy 9 000, 6 oy 34 000, 1 yil 49 000, Lifetime 79 000 so'm (+ Stars varianti CP1 da 50 Stars). Chek yuklash -> Admin'ga `[Tasdiqlash (+VIP)]/[Rad etish]`. Foydalanuvchi o'zi Payme/Click ulaydi.
- Qidiruv: `StateFilter(None, BotStates.waiting_for_query)`, substring + `difflib.get_close_matches(cutoff=0.55)` (xato yozilgan so'rovlar uchun).
- Raqamli kod handler faqat `StateFilter(None, waiting_for_query)` (boshida `"*"` edi — broadcast/chek FSM'ni bosib olardi; fix rejalangan).
- `render_text_screen`: rasm/matn xabarlar orasida o'tish; media xabarda `edit_text` mumkin emas.
- Alohida Telethon sessiya (`ojiz_session.session`): bot va upload skriptlari bir `.session` SQLite faylda "database is locked" bermasligi uchun.
- 1080p manbalar: ok.ru CDN (~1.5 Mbps, 480–650 MB) qayta kodlashsiz; foydalanuvchi talabi: "3060 ishlatmasdan original Full HD top".
- `keep_awake.py`: `SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED|ES_AWAYMODE_REQUIRED)` — noutbuk uxlamasligi uchun.

## 3. Aniq nomlar
Fayllar: `config.py`, `database.py`, `emojis.py`, `keyboards.py`, `bot.py`, `uploader.py`, `turbo_downloader.py`, `nvenc_upscaler.py`, `ingest_4_5.py`, `populate_all_doramas.py`, `clean_posters.py`, `keep_awake.py`, `auto_pipeline_ovchi_itlar.py`, `auto_pipeline_ovchi_itlar_s2.py`, `master_ovchi_itlar_pipeline.py`, `download_s2_doramalar.py`, `simulate_bot_flow.py` (15 test), `pipeline_ojiz_qahramon_s2.py`. Papkalar: `posters/`, `temp_downloads/`. DB: `doramas.db`; sessiyalar: `premium_session.session`, `ojiz_session.session`.
DB jadvallari: `doramas`, `episodes`, `users`, `bookmarks`, `user_history`, `dorama_subscribers`, `vip_orders`. Ustunlar: `doramas.code` (UNIQUE INDEX `idx_doramas_code`), `poster_url`, `genre`, `status`, `total_episodes`, `country`, `actors`; `episodes.channel_message_id`, `quality` (default '1080p'), file size; `users.referrals_count`, `invited_by`, `is_vip`, `vip_until`.
database.py funksiyalari: `register_user` (referral), `is_user_unlocked` -> `(unlocked, reason, current_refs, required_refs)`, `grant_vip`, `create_vip_order`, `get_vip_order`, `update_order_status`, `search_doramas`.
keyboards.py: `main_menu_kb`, `doramas_list_kb`, `dorama_detail_kb`, `episodes grid`, `episode_player_kb(dorama_id, current_ep, has_next, is_bookmarked, is_subscribed)` (Keyingi qism / Barcha qismlar / Saqlash / Bosh sahifa), `episode_lock_kb(dorama_id, user_id, bot_username)`, `vip_plans_kb`, `vip_payment_method_kb`, `admin_panel_kb`, `admin_order_kb(order_id, user_id, days)`.
bot.py: `cmd_start`, `show_dorama_detail`, `render_text_screen`, `send_episode`, `cb_get_ep`, `cb_view_dorama`, `process_search_query`, `cb_menu_vip`, `cb_buy_vip`, `cb_admin_approve/reject`, `process_broadcast`, `cb_menu_search`, `cb_menu_stats`, `admin_panel_handler`, `cb_admin_broadcast`, `safe_answer`. FSM: `BotStates.waiting_for_query`, `VipStates.waiting_for_receipt`. Komandalar: `/start /menu /search /top /bookmarks /vip /stats /help`, admin: `/admin` (broadcast).
Emoji nomlari (emojis.py, ~36): action, sparkles, crown, popcorn, fire, search, stats, bell, bookmark, code, broadcast, play, bulb, point_right, lightning, green_circle, tray, globe, masks, memo, lock, unlock, friends, target, party, user, diamond(+diamond_red), card, camera, package, cash, calendar, check_green, cross_red, home, arrow_left, arrow_right, back, clipboard, red_circle, bell_off, mailbox.
Katalog: Doktor X (ID 1, kod 101, 12 qism, 1–5 yuklangan); Ovchi itlar S1 (ID 18, kod 118, 8 qism, kanal msg 10–17); S2 (ID 35, kod 135, msg 18–22, 29, 41); Ojiz qahramon / "Bezori yigitlar" S1 (ID 12, kod 112, 8 qism, msg 33–40); S2 (ID 36, kod 136, 8 qism). Jami 34 drama (kod 101–134 + 135, 136 keyin qo'shilgan).
Manbalar/texnika: CDN `t.tez-24.top` (Referer `https://uzdrama.tv/` shart), ok.ru (yt-dlp 2026.10.21 kerak; eski 2026.8.19 buzilgan), doramalar.net va freekino.net PlayerJS (`#2` base64, kalitlar jadvali 5 ta, teskari tartibda, Referer shart; b1–b5.video-cdn.org), mover.uz (`https://v.mover.uz/<id>_h.mp4` 720p, `_m.mp4` 360p, Referer `https://mover.uz/` shart), sherlar.net (200 KB/s/ulanish, Range bilan tezlashadi). HLS uchun `yt-dlp -N 16`.

## 4. Foydalanuvchi qoidalari, afzalliklar, g'azab
- Til: o'zbek; ohang aniq, tezkor, "non-agreeable"/shafqatsiz xolis; sycophancy yo'q. Tokenlar/kalitlar chatda ko'rsatilmasin.
- Poster: DORAMA POSTERI kerak, aktrisa rasmi emas; yuqori sifat; suv belgisi/yamoq/tekis rang izi ko'rinmasin ("anti-slop").
- Emoji: bitta ikon (dublikat yo'q); oddiy emoji o'rniga animatsion; telefonlar qotmasligi shart.
- Reply keyboard (pastdagi doimiy) ISTALMAGAN ("bunday joy bolmasin"); native Menu tugmasi kerak.
- Ichki izohlar (raqobatchi narxi) foydalanuvchi UI'ga chiqmasin.
- Sifat: Full HD; "3060 ishlatmasdan original Full HD top"; 900 MB -> sifatni buzmay ~600 MB kerak bo'lsa tezkor siqish; xatosiz ishlash.
- Mutlaq taqiq: 1xbet/qimor/kazino reklamasi hech qayerda ("tezda o'chir", qimorsiz versiya top).
- Faqat so'ralgan fasl (Ojiz qahramon: faqat 1-fasl, keyin 2-fasl alohida berildi).
- Avtonomiya: "men uxlayman, hammasini o'zing qil", noutbuk uxlamasin.
- Internet sekin bo'lsa: video upload pauza, kechqurun davom (CP4 buyrug'i, CP5 da "internet bor joydamiz" deb ochildi).
- Raqobatchidan arzon narx (1 oy 10k dan past = 9k). To'lov integratsiyasini (Payme/Click) o'zi qiladi.
- G'azab/e'tiroz joylari: 1 qism ko'p vaqt olgani (sekin yuklash), "juda sekin download", "jinni qilmabsanu hech narsa", "nega faqat 3 qism", 1xbet reklamali nusxa, jim qolgan qidiruv, reply keyboard, dublikat emoji.
- Foydalanuvchi shuningdek: bepul hosting (Oracle) ishlamadi; ma'lumotlar ochilib qolsa nima bo'ladi / qancha vaqt bepul degan savollar berdi (javob checkpoint'da yo'q).

## 5. Xatolar va fixlar
1. `DOCUMENT_INVALID` (`<tg-emoji>`): noto'g'ri ID -> faqat tasdiqlangan ID, test xabar bilan tekshirish.
2. CDN 403: `Referer: https://uzdrama.tv/` (`DEFAULT_HEADERS`).
3. `UnicodeEncodeError charmap` (Windows): `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` hamma skriptda.
4. SQLite `no such column: code`: `ALTER ... UNIQUE` mumkin emas -> ustun + `CREATE UNIQUE INDEX`.
5. Sekin yuklash 63 daq: `cryptg` + 12 parallel part.
6. `IndentationError` bot.py:207: dublikat qator; `py_compile` bilan tekshirildi.
7. Yamoqli poster: Telea inpaint + morfologik dilatatsiya.
8. `NameError os` bot.py:154: `import os`, `StateFilter`.
9. Kod `101` qidiruv holatida jim: `StateFilter("*")` + `state.clear()` (keyin CP4 da cheklash rejalandi).
10. Status qatorida emoji almashib qolishi: `{ce('lightning')} Holati: {ce('green_circle')} Davom etmoqda`.
11. Sekin yuklash: `turbo_downloader.py` 16 Range oqim (3.7–9.5 MB/s).
12. Qora video thumbnail: poster asosida thumbnail.
13. Qism 1–3 `720p` deb turgan: default `'720p'` edi -> `'1080p'` va yozuvlar yangilandi.
14. Tugmalarda ikki emoji -> matndan unicode olib tashlandi; `Barcha Doramalar` dagi 🎬 olib tashlandi.
15. Qidiruv jim (`XX`, `oq`, `mafa`): `StateFilter(None, waiting_for_query)` + fuzzy.
16. `(Raqobatchida 40,000)` oshkor: tugma matni tozalandi.
17. yt-dlp ok.ru `TypeError JSON object must be str`: yt-dlp 2026.10.21 ga yangilandi.
18. `upload_episode` `NoneType unpack`: `return msg.id, file_id` qo'shildi.
19. uzmovi/fayllar1.ru ulanish rad etdi (10061/400): ok.ru havolalari ishlatildi.
20. PowerShell tirnoq xatolari: alohida `.py` fayllar.
21. Subagent "prohibited content" filtri (Ajal o'yini, Yovuzlar, Qotillar, Do'zax nomlari): Solo rejimga o'tildi.
22. `failed to get HTTP URL content` (bot.py:217 `send_photo`): soxta Amazon/IMDb URL (404) edi -> `try/except` bilan matn fallback, `clean_posters.py` 32 ta URL ni tozaladi, mahalliy JPEG.
23. `KeyError 'total_episodes'` keyboards.py:105 -> `.get()`.
24. Fotoli xabarda `edit_text` ("there is no text in the message to edit") -> `render_text_screen`.
25. Task exit code `1073807364` (server restart): keep_awake va bot qayta ishga tushirildi.
26. `query is too old` -> `safe_answer`.
27. `database is locked` (Telethon): alohida session fayl.
28. `AttributeError: no attribute 'get_db'`: `aiosqlite.connect(db.DB_PATH)`.
29. `curl (35)` mover.uz: `Referer: https://mover.uz/`.
30. 1xbet reklamali nusxa (msg 23–31): kanal va DB dan o'chirildi, iDUB.TV toza nusxa (msg 33–40), nutq tanish bilan tekshirildi.

## 6. Hal bo'lmagan / yarim qolgan
- CP2: `bot.py` da qolgan oddiy emojilarni `ce(...)` ga almashtirish (cb_admin_approve/reject, process_broadcast) — bajarilgani CP3+ da tasdiqlanmagan.
- CP4 "keyingi qadam": `edit_text` ni `render_text_screen` ga (cb_menu_search, cb_menu_stats, admin_panel_handler, cb_admin_broadcast), raqamli kod handlerini FSM'ni bosmaydigan qilish, `episode_lock_kb` dagi `share_text` ni `urllib.parse.quote` bilan kodlash. CP5 da faqat qisman (reply keyboard, safe_answer, 15 test) tasdiqlangan; bu uchtasi aniq yopilgani yozilmagan.
- Doktor X: 6–12 qism yo'q (faqat 1–5 dublyaj); keyin yangi qismlar kutilgan. Fayl eslatmasi: Doktor X 4–5 qism avval 599/589 MB (720p), keyin NVENC bilan 1.44/1.53 GB 1080p.
- 33 drama dan faqat Ovchi itlar (S1, S2) va Ojiz qahramon (S1 tugagan, S2 pipeline tayyor, ishga tushirilmagan) ishlangan; qolgan ~30 drama uchun video/poster/qism hali yo'q (DB da metama'lumot bor, poster URL'lar tozalangan/bo'sh).
- Ojiz qahramon S2: `pipeline_ojiz_qahramon_s2.py` ni ishga tushirish, bot'da `136` bilan tekshirish, vaqtinchalik test fayllarni (`test_vmover.py`, `check_all_mover.py`, `mover_test.html`, `inspect_mover.py`, `fetch_mover_embed.py`, `print_embed.py` ...) tozalash, foydalanuvchiga xabar.
- Ovchi itlar S2: Ep 6–7 yuklandi (msg 29, 41; sifat "1080p/720p" aralash, aniqlanmagan); S2 jami epizod soni va status ("Tugallangan") DB da tekshirilmagan.
- "Bezori yigitlar" nomi: qidiruvda ikkala nom (Ojiz qahramon / Bezori yigitlar) topilishi uchun alias/nom yangilash rejalangan (CP5), CP6 da sarlavha "Ojiz qahramon ..." bo'lib qolgan ko'rinadi, tasdiqlanmagan.
- VIP: to'lov (Payme/Click) foydalanuvchi tomonidan ulanadi; Stars to'lovi holati noaniq (CP2 narx ro'yxatida Stars yo'q).
- Foydalanuvchi so'ragan prompt/matnlar (Telegram bio, logo, kirish banneri/description, Instagram bio) CP2 da so'ralgan; bajarilgani checkpoint'larda aytilmagan.
- Posterlar: 32 drama poster'i yo'q (TMDB/IMDb dan olish kerak); Pinterest eslatilgan, lekin ishlatilgani yozilmagan.
- Qayta tiklash: daemonlar (`bot.py`, `keep_awake.py`) server restartda o'chadi; qo'lda qayta ishga tushirish kerak.

## Eng muhim xulosa (5 qator)
1. Stek: aiogram3 + aiosqlite (`doramas.db`) + Telethon turbo upload (12 part, cryptg) storage kanali `-1004336427887` ga; botga `copy_message` + `protect_content=True` bilan uzatiladi.
2. Monetizatsiya: Ep 1–3 bepul, Ep N uchun N-3 referral yoki VIP (9k/34k/49k/79k so'm), chek -> admin tasdiqlash; raqobatchidan arzon bo'lishi shart.
3. UI qoidalari: tugmada faqat `icon_custom_emoji_id` (matnda emoji yo'q), reply keyboard yo'q, ichki izohlar oshkor bo'lmasin, poster mahalliy fayl, har rasm/matn o'tishi `render_text_screen` orqali.
4. Kontent qoidalari: Full HD, toza dublyaj (1xbet/qimor reklamasi MUTLAQ taqiq, nutq tekshiruvi), faqat so'ralgan fasl, tarmoq sekin bo'lsa uploadni pauza qil; Referer sarlavhalari va yt-dlp -N 16 / 8-16 Range oqim.
5. Holat: Doktor X 1–5, Ovchi itlar S1+S2, Ojiz qahramon S1 yuklangan; Ojiz S2 pipeline tayyor lekin ishga tushirilmagan; ~30 drama kontenti, poster va bir necha kichik bot.py fixlari hali ochiq.
