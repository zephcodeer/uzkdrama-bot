# Digest 3: checkpoint 19-23 (2026-11-01 .. 2026-11-12)

Manba: E:\Temp\agy\group3.txt. Faqat faylda bor narsa yozilgan. Sirlar ko'chirilmagan ([yashirilgan]).

## 0. Doimiy kontekst (shu davrda)
- Foydalanuvchi: MuhammadSodiq, Admin ID `7141955036`, Telegram username `@corecod`. Bot: `@uzkdrama_app`. Ko'rinadigan kanal: `@uz_kdramalar` / ID `-1003845843606` (`config.REQUIRED_CHANNEL_ID`; 23-checkpointda `@dramalar_uzb` deb ham yozilgan, nomuvofiqlik). Storage kanal: `-1004336427887` (`config.STORAGE_CHANNEL_ID`).
- Workspace: `E:\Agent\Drama Bot`. Asosiy fayllar: `bot.py`, `database.py`, `keyboards.py`, `config.py`, `doramas.db`, `userdata.db`, `posters/`, `scripts/`, `tests/`.
- Bot hosting: bot-hosting.net (masofaviy). Lokal polling `TelegramConflictError` beradi.
- Epizod URL formati: `https://t.me/c/4336427887/<msgid>` -> `episodes.channel_message_id`.

## 1. Xronologiya
- 11-01 (CP19): "8-qism karochi yaxshilab", premium emojilar nega yo'q ("rasm dek bo'lsin"), kanalda aytish shart emas. Bechoralar serialiga qismlar (msg 5064-5105, 42 qism). /boost: poster xatolarini fix qil. "Sendan o'zga muhabbat" (5062, 5063). "Ispaniyadagi yomg'ir (The Rain in España)" Code 482, ID 382, 10 qism (5109-5118) ingest qilindi; rasmiy IMDb poster 2731x4096 -> 600x900 (`posters/ispanivadagi-vomgir-the-rain-in-espana.jpg`); kanalga e'lon (msg ID 30), deep link `https://t.me/uzkdrama_app?start=482`. Admin `/send <user_id> <kino_kodi|matn>` qo'shildi (commit `99662e9`); ingest commit `f4c6b24`. Admin statistika talabi: kim qancha faol va h.k.
- 11-02 (CP20): Statistika dashboard (commit `76364e1`, DAU/WAU/MAU). "Yashirin niqobdagi sevgi (Love in Disguise)" Code 483, ID 383, eps 5119-5120 (commit `e1e2a26`); Feruza (`8212915048`) taklifi #17/#18 hal qilindi. "Erta bahor (The Early Spring / 早春晴朗)" Code 484, ID 384, eps 5121-5126, poster `posters/erta-bahor-the-early-spring.jpg` (Wikipedia, 600x900), commit `59c610b`. Foydalanuvchi: "shu botda e'lon qiladigan funksiya bormi?"
- 11-03 (CP21): Erta bahor 7-8 qism (5167, 5168); Bechoralar 46-qism (5169); "Yuragim otashinlari (Fireworks of My Heart)" Code 485, 40 qism (5127-5166; 28+ qismi uzbsub). Foydalanuvchi: "hech narsa ishlamayapti ku!" (skrinshot). VIP aksiya: 102 ta odamdan tashqari hammaga VIP pullik bo'lsin, o'sha 102 taga 3 oy tekin, hammaga xabar "aksiyamizda 3 oylik VIP ga ega bo'ldingiz". /boost: "botning zaif joylarini, xatolarini, ishlamayotgan joylarini top". Audit: 18 ta muammo, `audit_report_full.md` (18 928 bayt, Antigravity brain papkasida). Commitlar: `9428734` (Code 419 poster WONDERfools 1200x1779), `86d601d` (Erta bahor 7-8), `75ecf42` (/post da `1-8` diapazon), `742b738` (100 ta erta foydalanuvchiga 3 oy VIP + broadcast + `/finish_promo`), `d552543` (Bechoralar 43-46 Code 481 msg 5106-5108, 5169; Yuragim otashinlari Code 485 eps 1-40).
- 11-06 (CP22): "Ilk bahor" 22-qism (5222). "Qayta turmush" 3-qism (5223). "G'alati hisoblagich" 2-fasl: 1 HD 5224, 1 FullHD 5225, 2 HD 5226, 2 FullHD 5227. Foydalanuvchi: "nega yangi dorama fikr (feedback) ga o'tib ketdi?" Code 486 "Qayta turmush qurgan qirolicha" 4-qism (5228), kanalga post (Message ID 37), commit `fdd195e`; "kanalga ham xabar yubor", "keyin botga /update deb yubor". "Muhabbatim sen uchun" eps 1-33 (5229-5261) -> Code 500; dastlab noto'g'ri "Only for Love" (Dylan Wang, Bai Lu) deb qo'yilgan, foydalanuvchi to'g'rilagan: "Love for You" (2026, 野狗骨头 / Wild Dog Bones), Song Weilong + Zhang Jingyi. Reminder task-14303 (8-noyabr 22:00, bot-hosting 9-noyabrda tugashi haqida).
- 11-12 (CP23): G'alati hisoblagich 2-fasl (5306), Doktor X 8-qism (5307), "Mening Aybdor Insonim" 6-qism (5308), #100_Kunlik_yolgon 7-qism (5309), "Yuz kunlik yolg'on" 8-qism (5310), Qo'shnim Franchesko 2-qism (5311), Erta bahor 23-qism (5312, "qolib ketibdi"), Nanyang jumbog'i 1-10 (5313-5322), Qayta turmush qurgan qirolicha 5-qism (5323), Bechoralar 51 (5324), Nanyang jumbog'i 11 (5325). Bot hosting `11/15/2026` da tugaydi. Oldingi ishlar: forensik DB tekshiruvi + collision guard (commit `479d216`), ingest commit `e168061`.

## 2. Qarorlar va sabablari
- Admin statistikasi: oddiy foydalanuvchi sodda karta ko'radi; admin (`is_admin_user` / `config.ADMIN_ID` / 7141955036) ijroiya dashboard: DAU/WAU/MAU (24 soat/7/30 kun), o'sish, VIP/referal, kontent (jami dorama, qismlar, ko'rishlar, TOP 5), takliflar, tizim (RAM, `doramas.db`/`userdata.db` hajmi). Sabab: foydalanuvchi "qancha odam faol" ni ko'rishni so'radi. Faollik uchun `users.last_active_at` + middleware (`UserActivityMiddleware`, `db.touch_user_activity()`).
- E'lon: bot ichida `admin_broadcast` (barcha userlarga, state `BotStates.waiting_for_broadcast`) bor edi; kanalga e'lon faqat skriptlar (`scripts/post_ep8_channel.py`, `add_episode_and_announce.py`, `publish_10_doramas.py`) orqali edi. Qaror: admin uchun `/post <kino_kodi> [qism|diapazon]` buyrug'i (rasmiy poster `FSInputFile`, custom emoji, deep link tugmasi, `REQUIRED_CHANNEL_ID` ga yuboradi).
- Feedback va taklifni ajratish (CP22): `dorama_feedbacks` jadvali (`database.py` ~197-212, 1743-1793), `dorama_feedback_admin_kb` (`keyboards.py` ~799-815) faqat `[Javob Yozish]` va `[O'qildi]` tugmalari (yo'q: "Allaqachon bor", "Qabul qilish"); state `waiting_for_feedback_reply`; handlerlar `cb_fb_read`, `cb_fb_reply`, `process_feedback_reply` (`bot.py` ~2937-3005). Sabab: foydalanuvchi shikoyati - yangi dorama taklifi bilan fikr aralashib ketgan.
- Avtomatik `/update`: `scripts/auto_bot_update.py` Telethon `ojiz_session` (MuhammadSodiq akkaunti) orqali `@uzkdrama_app` ga `/update` yuboradi, 4 s kutib javobni chop etadi. Sabab: foydalanuvchi qo'lda yozmasin; git push dan keyin doim ishga tushiriladi.
- Collision guard: `database.add_episode(...)` ichida `check_channel_message_collision` boshqa dorama bilan bir xil `channel_message_id` ni `ValueError` bilan rad etadi (`allow_cross_collision=True` bundan mustasno); `doramas.total_episodes = COUNT(*)` har insert/update da qayta hisoblanadi. Test: `tests/test_collision_and_catalog.py` (5/5 o'tgan, 0 cross-dorama collision).
- VIP aksiya: `grant_vip_to_all_existing_users(days=90)`; audit natijasida `WHERE is_vip = 0 OR (vip_until IS NOT NULL AND vip_until < ?)` qo'shish rejalangan (umrbod/1 yillik VIP lar 90 kunga tushib ketmasin). Aksiya `/finish_promo` bilan yopiladi.
- Sifat belgisi: `bot.py` ~907 da `quality == "1080p"` -> "1080p Full HD", aks holda "720p HD"; haqiqiy sifat Telethon orqali caption/fayl nomi/hajmdan aniqlanadi.

## 3. Aniq nomlar
- Jadvallar `userdata.db`: `users` (id, tg_id, username, first_name, is_premium, joined_at, referrals_count, invited_by, is_vip, vip_until; qo'shilishi kerak: `last_active_at DATETIME`), `bookmarks`, `user_history`, `dorama_subscribers`, `vip_orders`, `system_settings`, `dorama_suggestions`, yangi `dorama_feedbacks`. `doramas.db`: `doramas` (id, code, title, slug, year, genre, actors, country, category, total_episodes, status, aliases), `episodes` (dorama_id, episode_number, channel_message_id, file_id, file_size, quality).
- `database.py`: `add_episode(dorama_id, episode_number, channel_message_id, file_id="", file_size=0, quality="720p", allow_cross_collision=False)`, `get_episode`, `get_dorama_by_code(code)`, `check_channel_message_collision`, `touch_user_activity(user_id)`, `get_admin_detailed_stats()`, `grant_vip_to_all_existing_users`, `init_user_db()`; rejalangan `is_vip(tg_id)`.
- `bot.py`: `send_episode` (storage kanaldan `ep["channel_message_id"]` bilan copy), `_render_statistics_screen`, `render_text_screen`, `cmd_start`, `register_user`, `cmd_admin_send`, `/send`, `/post`, `/vip`, `/setvip`, `/finish_promo`, `/stats`, `/update`, callbacklar `admin_broadcast`, `admin_suggestions_list`, `ignore`.
- `keyboards.py`: `admin_stats_kb`, `dorama_feedback_admin_kb`.
- Skriptlar: `scripts/auto_bot_update.py`, `scripts/post_486_to_channel.py`, `scripts/ingest_nov11.py`, `scripts/ingest_483_yashirin_niqob.py`, `scripts/search_mdl_poster.py`, rejalangan `inspect_5323_5325.py`, `ingest_nov12.py`. Poster formati: `posters/code_<kod>.jpg`.
- Kodlar: 381 Bechoralar (ID 381, ongoing, 1..50 tugagan, oxirgisi 5304 -> 51 = 5324), 382 / kod 482 Ispaniyadagi yomg'ir, 383/483 Yashirin niqobdagi sevgi, 384/484 Erta bahor, 485 Yuragim otashinlari, 486 (id 386) Imperatritsaning ikkinchi nikohi / Qayta turmush qurgan qirolicha, 500 Muhabbatim sen uchun (Love for You), 502 (id 402) Nanyang jumbog'i (33 qism, 1..10 mavjud), 419 The WONDERfools, 330 (sarlavhada `&`).
- Fayl nomi/ish: Code 500 metadata: genre Melodrama, Romantika, Yoshlar, Kriminal; Xitoy; category `china`; 33 qism; status `Tugallangan`; sifat 720p HD, ~45 daqiqa.

## 4. Foydalanuvchi qoidalari, afzalliklar, g'azab joylari
- Premium (animatsion) emojilarni doim `ce(...)` orqali ishlat; rasmdagidek chiroyli bo'lsin. Caption <= 1024 belgi, xabar Telegram limitlarida.
- G'azab: "men senga nima qo'sh degan edim? qani fikr bildirish?" (fikr bildirish funksiyasi qo'shilmagan edi); "hech narsa ishlamayapti ku!"; "nega yangi dorama fikr ga o'tib ketdi?" (feedback/taklif aralashuvi); noto'g'ri dorama/poster aniqlash (Only for Love vs Love for You) - foydalanuvchi to'g'rilashi kerak bo'lmasin; poster xatolari (barcha posterlarni tekshir).
- Kanalga e'lon: ba'zan so'raladi ("kanalga ham xabar yubor"), lekin 11-12 da ikki marta "kanal ga post qilma!" / "kanal ga yubor ma!" - ingest qilingan partiyalarni kanalga POST QILMA, faqat so'ralsa (yoki taklif qil).
- Admin `/update`: git push dan keyin `scripts/auto_bot_update.py` ni o'zing ishga tushir.
- Til/uslub: o'zbek, jonli, aniq, lo'nda, texnik; xolis ("shafqatsiz xolis, epistemic honesty"); fluff va keraksiz subagentlar yo'q; Fast-Path ijro.
- Texnik doimiy qoidalar: konsolda UTF-8 (`sys.stdout.reconfigure(encoding='utf-8')`); murakkab inline `python -c` ni PowerShell da ishlatma, `scripts/` ga fayl yoz; schema o'zgarishida orqaga moslik; `.env` token/API ID/hash ni chiqarma; faqat ko'rilgan natijani fakt sifatida ayt.
- Bot-hosting muddati: 9-noyabr, keyin 15-noyabr (11/15/2026) da tugaydi; eslatma taymeri kerak.

## 5. Xatolar va tuzatishlar
- `TelegramForbiddenError` (user 8777393066 botni bloklagan) -> `cmd_admin_send` da ushlandi, adminga xabar.
- Test: `ValidationError` `Message(date=None)` -> `date=datetime.now()`; `RuntimeError: not mounted to any bot instance` -> `bot.send_message(chat_id=...)`; `Instance is frozen` -> `bot.render_text_screen` ni mock qilish.
- `sqlite3.OperationalError near "lib"` (`bo'lib`) -> `bo''lib`.
- `UnicodeEncodeError` charmap -> UTF-8 reconfigure.
- `NameError: datetime` bot.py -> `from datetime import datetime`.
- Edit bir nechta mos kelish (`await db.commit()` 15 marta) -> `git checkout database.py` va Python skript bilan unikal kontekstda patch.
- PowerShell: `<`/`>` ni redirect deb o'qish, ScriptBlock xatosi -> `.py` skriptlar.
- `TelegramConflictError` lokal polling -> to'xtatildi; serverni `/update` yoki panel Restart bilan yangila.
- search_mdl_poster.py "The Perfect Girl" posterini oldi -> Wikipedia `野狗骨头_海报.png` dan to'g'ridan-to'g'ri, 800x1107 ga PIL Lanczos.
- SQLite locking: `sqlite3.connect` va commitlanmagan yozuv `await db.add_episode` dan OLDIN bo'lsa `database is locked`; avval barcha `add_episode`, keyin sqlite3 bilan `total_episodes`/`status` tiklash.
- Audit (18 ta): 7 CRITICAL, 5 HIGH, 4 MEDIUM, 2 LOW:
  1. Referal race: `UserActivityMiddleware` `/start ref_XXX` dan oldin userni qo'shadi -> `register_user` da `is_new: False`, referal yo'qoladi. Fix: `/start ref_` bo'lsa `touch_user_activity` ni o'tkazib yubor.
  2. `db.is_vip` yo'q (`bot.py:193`) -> AttributeError `except: pass` bilan yutilib, VIP lar kanalga a'zo bo'lishga majbur. Fix: `is_vip(tg_id)` qo'shish.
  3. `@router.callback_query(F.data == "ignore")` (`bot.py` ~3963) `asyncio.run(main())` dan keyin -> ro'yxatga olinmaydi. Fix: `__main__` dan yuqoriga.
  4. Command shadowing: user `/vip` (1376) admin `/vip` (1992) ni bosadi (faqat `/setvip` ishlaydi); dorama `/send` (2443) umumiy `/send` (2526) ni bosadi. Fix: `/sendmsg` yoki birlashtirish.
  5. `/post 168 7-8` da `ep_num` aniqlanmagan (`UnboundLocalError`, ~3605).
  6. `admin_stats_kb` `admin_suggestions` ishlatadi, handler `admin_suggestions_list` ni tinglaydi (`keyboards.py:832`).
  7. Dorama 330 sarlavhasidagi `&` HTML parse xatosi -> `html.escape(title)` `send_episode` da.
  8. `grant_vip_to_all_existing_users` WHERE siz (umrbod VIP pasayadi).
  HIGH: `os.execvp` vs `run_bot.bat` ko'p-jarayon to'qnashuvi; `doramas.db` git tracking/lock; `database.py` da `logger` yo'q (fix: `import logging; logger = logging.getLogger(__name__)`); VIP muddati o'tgan belgisi saqlanib qolishi. MEDIUM: FloodWait 429 kaskadi (fix: `TelegramRetryAfter` handler), HTML injection (user nomlari, admin javobi), fuzzy qidiruv asyncio loopni bloklaydi (CPU-bound), `busy_timeout` yo'q. LOW: qattiq yozilgan karta raqami ([yashirilgan]), "Orqaga" tugmasi umumiy emas.
- Code 500 dastlab noto'g'ri metadata (Dylan Wang/Bai Lu) -> to'g'rilandi.

## 6. Hal bo'lmagan / yarim qolgan
- CP19 rejasi (last_active_at migratsiyasi, `get_admin_detailed_stats`, admin dashboard tugmalari `Yangilash`/`Top Doramalar`/`Faol a'zolar`) CP20 da commit `76364e1` bilan bajarilgan ko'rinadi (to'liq tekshiruvi faylda yo'q).
- Audit: 10 ta "Next Steps" fiksining (is_vip, ignore handleri, command shadowing, ep_num, callback nomi, html.escape, VIP WHERE, logger, RetryAfter, py_compile+push) bajarilgani CP22/23 da tasdiqlanmagan; commitlar ro'yxatida alohida "audit fix" commiti ko'rinmaydi.
- CP22 oxiri: Code 500 tuzatishi (`git add doramas.db posters/code_500.jpg`, commit "fix(catalog): correct Code 500 ...", push, `auto_bot_update.py`) rejalangan edi; CP23 da `479d216`/`e168061` bor, aniq tasdiq yo'q.
- CP23 hozirgi partiya (ish boshlanmagan): 486 ep5 -> 5323, 481 ep51 -> 5324, 502 ep11 -> 5325: `scripts/inspect_5323_5325.py` bilan tekshiruv, `scripts/ingest_nov12.py` bilan ingest (avval `add_episode`, keyin `total_episodes`/`status` tiklash; Code 486 aliaslariga "Qayta turmush qurgan qirolicha" qo'shish), `tests/test_collision_and_catalog.py`, `git add/commit/push`, `scripts/auto_bot_update.py`; kanalga POST QILMA.
- Oldingi xabarlardagi qismlar (5306-5312: G'alati hisoblagich 2-fasl, Doktor X 8, Aybdor Insonim 6, Yuz kunlik yolg'on 8, Franchesko 2, Erta bahor 23) ingest holati aniq yozilmagan (CP23 "e168061 gacha 5322 kiritilgan" deydi).
- Bot-hosting taymeri qayta o'rnatilishi kerak: 2026-11-14 21:00 (+05:00), matn: Bot-Hosting.net 15-noyabrda tugaydi, Renew/Extend.
- Muhim nomuvofiqlik: kanal `@uz_kdramalar` vs `@dramalar_uzb`.

## Eng muhim xulosa
1. Bu davrda katalog Code 481-502 gacha o'sdi (Ispaniyadagi yomg'ir, Yashirin niqob, Erta bahor, Yuragim otashinlari, Qirolicha 486, Muhabbatim sen uchun 500, Nanyang 502); ingest = Telethon tekshiruvi + `db.add_episode` + testlar + git push + `scripts/auto_bot_update.py`.
2. Yangi admin vositalar: `/send`, `/post <kod> [qism|diapazon]`, real-vaqt statistika (`last_active_at`, DAU/WAU/MAU), `/finish_promo`, 100 foydalanuvchiga 3 oy VIP aksiya, `dorama_feedbacks` (taklifdan ajratilgan).
3. 18 ta xatolik auditi (referal race, yo'q `is_vip`, `ignore` handler `__main__` dan keyin, `/vip` `/send` shadowing, `ep_num`, `&` HTML, VIP downgrade) - fiks ro'yxati bor, lekin hammasi bajarilgani tasdiqlanmagan.
4. Foydalanuvchi qoidalari: `ce(...)` premium emoji, caption <= 1024, kanalga FAQAT so'ralganda post (oxirgi: post qilma), push dan keyin `/update` ni o'zing yubor, UTF-8, sirlarni chiqarma, lo'nda o'zbekcha, ma'lumotni (dorama/poster) o'ylab topma - noto'g'ri aniqlash g'azablantiradi.
5. Ochiq: 5323/5324/5325 ingesti, 11-14 21:00 bot-hosting (15-noyabrda tugaydi) eslatma taymeri, audit fiks holatini tekshirish, kanal nomi nomuvofiqligi.
