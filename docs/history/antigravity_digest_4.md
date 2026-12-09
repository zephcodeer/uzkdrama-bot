# Digest 4: UzKDrama bot, 2026-11-12 .. 2026-12-02 (checkpoint 24-26 + checkpointsiz davr)

Manbalar: `E:\Temp\agy\group4.txt` (checkpoint 24, 25, 26) va xom transkript (step 17920..22272, 4316 qator, model `gemini-3.8-flash-high`).
Eslatma: commit xeshlari va "tuzatildi" iboralari Gemini'ning o'z hisobotlaridan olingan. Men ularni git bilan tekshirmadim. Xom transkriptda faqat bitta ERROR_MESSAGE bor (step 22216, 2026-12-02: Google API ulanishi uzilgan, attempt 1), bu loyiha xatosi emas.

Asosiy yo'llar:
- Loyiha: `E:\Agent\Drama Bot` (branch `main`, remote `github.com/zephcodeer/uzkdrama-bot`).
- Bot: `@uzkdrama_app`. Majburiy kanal va promo kanal: `@uz_kdramalar`.
- Storage kanal: `-1004336427887` (havolalar `t.me/c/4336427887/<msg_id>`).
- Telethon uchun Python: `C:\Users\MuhammadSodiq\.gemini\antigravity\scratch\TG AI PERSON\.venv\Scripts\python.exe`.

---

## 1) Xronologiya

### A. Checkpoint 24 (step 16108, 2026-11-19)
- Foydalanuvchi ketma-ket yangi qismlar yubordi: Daha 17 (47..50), 100 kunlik yolg'on 10, Mening aybdor insonim 9 (dubbed 5612), Imperatritsaning ikkinchi nikohi (kod 486, id=386) 7-qism (msg 5613).
- "Catalog Migration Wave 1" (`@Dramalar_Catalogi`dan 15 ta yangi dorama, kodlar 507..521, 225 qism, msg 5387..5611), commit `54fe411`. Kanalga 5 ta 4K kollaj `@uz_kdramalar` imzosi bilan chiqarilgan (msg_id 58..62). Watermark avval `@dramalar_uzb` bo'lgan, `@uz_kdramalar` ga to'g'rilangan.
- `/update` avtomatikasi `scripts/update_bot_corecod.py` orqali TG AI PERSON sessiyasi bilan tiklangan. Eski `ojiz_session`, `premium_session`, `session_name` sessiyalari `AuthKeyUnregisteredError` bergan.
- Bot-Hosting.net serveri 22-noyabrda tugashi uchun eslatma taymeri 21-nov 20:00 (+05:00) ga qo'yilgan.

### B. Checkpoint 25 (step 16533, 2026-11-19 kech)
- Foydalanuvchi 169 ta Telegram dialogini (kanal ro'yxati) berdi. Ulardan 88 ta toza donor kanal filtrlandi: `donor_channels_filtered.json` (keyin 89 ta). Talab: faqat O'zbek tilidagi dublyaj, subtitr kerak emas. Mini-dramalar (1-2 daqiqalik, "1-11" qismli) ham bo'lishi mumkin.
- `scripts/autopilot_donor_listener.py` qurildi, 3 agentli qo'mita bilan: Error Hunter, Second Verifier, Adversarial Arbiter (foydalanuvchining "1-agent xato topadi, 2-agent ikkinchi tekshiradi, 3-agent birinchi ikkisi xato emasligiga ishonch hosil qiladi" talabi bo'yicha).
- Catalog Wave 2: kodlar 522..536, 15 dorama, 219 qism, msg 5616..5834, 5 agent bilan. Commit `3882997`.
- Xato: `database is locked` (`user_account.session`), yechim: alohida `autopilot.session` nusxasi. `pythonw.exe` da `sys.stdout is None` xatosi, yechim: `if sys.stdout is not None` himoyasi. `git push` 403, sabab: faol `gh` akkaunti `ucorecod`, yechim: `gh auth switch --user zephcodeer`.
- Foydalanuvchi: "search juda ko'p vaqt olyapti". Sabab `database.py: search_doramas`: har so'rovda 436 dorama to'liq o'qiladi, regex va `difflib.SequenceMatcher` bilan Python'da aylantiriladi. Inline rejimda har harfda chaqiriladi.

### C. Checkpoint 26 (step 17919, 2026-11-20 09:44)
- Search tezlashtirish, "views" hisoblagichi muammosi, nazoratsiz promo broadcast.
- Views ildiz sabablari: `views` faqat git'dagi `doramas.db` da edi va har `git reset --hard` (`/update`, `auto_git_update_loop`) uni o'chirib yuborgan. `increment_views` har qismga debouncesiz chaqirilgan. Dorama kartasini ochish view hisoblamagan. `increment_views` va `save_last_watched` bitta try-blokda bo'lgani uchun SQLite lock watch history'ni yo'qotgan.
- Yechim: `userdata.db` (git'da emas) ichida `dorama_views` va `dorama_view_debounce` jadvallari, `sync_views_to_doramas_db(_sync)()`, 1 soatlik 2 darajali debounce (xotira + DB), `execute_git_update()` da reset'dan keyin sinxron chaqiriladi. Testlar `tests/test_views_counter.py`, jami 58 ta test yashil.
- Avariya: foydalanuvchi admin paneldagi `admin_broadcast_promo` tugmasini adashib bosdi ("100% bepul VIP" xabari 400+ odamga ketdi). `bot.py` da `cb_admin_broadcast_promo` o'chirildi (alert + return), bot `/update` bilan qayta ishga tushirildi. Telegram Bot API xabarni foydalanuvchi chatidan o'chira olmagani uchun (`/clean_promo`: 0 o'chirildi, 553 xato) o'rniga "G'alati hisoblagich 2" (kod 499) premyera kartasini hammaga yuborish (`/broadcast_premiere`, `/premiere_499`, poster `posters/code_499.jpg`, commit `7ab41e2`). Fon vazifasi `task-17893` checkpoint paytida ~250/554 da edi.

### D. Checkpointsiz davr (step 17920..22272)

**2026-11-20**
- 17949: "Shartnoma asosidagi er..." (kod 421) da tugma 2 bosilsa 3-qism chiqyapti. Sabab: donor `@Dramalar_Catalogi` 119266-topikda 68 ta video 12 soniyada ommaviy tashlangan, Telegram message_id lari serial tartibidan ajragan. `auto_migrate_catalog.py` captionsiz videolarni `ep_num = seq_idx` bilan ko'r-ko'rona raqamlagan. Haqiqiy 2-qism (msg 5868) topildi, qolganlari +1 surildi, 69 qism (step 18172).
- 18173-18247: `/swarm` (pipeline_auditor, vision_gate_engineer, catalog_sweeper, monitor-4). Yaratildi `scripts/episode_vision_validator.py` (FFmpeg + RapidOCR/Windows OCR videoning 2-4 soniyasidan "X-qism" yozuvini o'qiydi, monoton ketma-ketlik tekshiruvi, Auto-Sort / karantin). 92 test o'tdi.
- 18248-18431 (`/goal` + `/swarm`, 11 agent: finder-1/2, analyzer-1..4, solver-1/2, fixer-1..3 + monitor): kod 421 ning 68 videosi OCR bilan qayta indekslandi (masalan ep 35 va 36 bitta video msg 5607, tugma `35-36-qism`; ep 78 `78-final` msg 5596). Mini-dramalar bo'limi: `database.py` dagi `WHERE total_episodes BETWEEN 2 AND 12` olib tashlandi, "Mini va Micro-Dramalar" ga 189 ta dorama kirdi. 520/521 mamlakati Xitoyga, 482 (Filippin) `foreign` ga o'tkazildi. Kod 531 da 7 va 8 teskari bo'lgani to'g'rilandi, 528 da begona 17..23 qismlar o'chirildi (16 qism qoldi), 522 da 64 qism 24 videoga guruhlangan tugmalar (`1-6-qism`, ... `31-64-qism`). Kod 517 ga tegilmadi (u almashmagan edi). 60-100 qismli seriallar uchun sahifa indikatori `📄 2/5`, ixcham raqamlar, pleyer sahifani eslab qoladi. 99 test o'tdi.
- 18432-18548: Doktor X (kod 101) 12-qism (msg 5869, 1080p, ~844 MB). Kanalga post berildi (`@uz_kdramalar` post 63). **Yangi QATIY QOIDA**: avval botga joylanadi (DB + push + `/update`), 1 daqiqadan keyin kanalda targ'ib. `scripts/fast_ingest.py` yozildi. Keyin foydalanuvchi: "kanalga post qo'yish shart emas" (listener kanalga e'lon bermaydigan qilindi).
- 18549-18669: "auto ishlayaptimi?": yo'q, avtopilot 18:31 da `WinError 1232` dan keyin to'xtab qolgan edi. `/swarm` 4 agent (postchecker, epchecker, refiner, auditor). Natija: Doktor X 12 qism `Tugallangan`; Bechoralar (481) ga 57..60 qism (msg 5870..5873, jami 60, 55 va 56 donorda yo'q); 538 "Mening sevgilim o'zga sayyorali 2": 30 qism (msg 5880..5909), 1080p, metadata to'ldirildi; 537 "Gullash ortidagi halokat": 1..6 qism (msg 5874..5879), 6/40; 517 `total_episodes=16`; 508 "Taqdir tig'lari" (Fangs of Fortune) 34. Listener: startup warm-up (89 kanal entity keshi), gibrid real-time + incremental catch-up (`last_msg_id`). Supervisor fonda ishga tushdi. 89/89 kanal. 99 test.
- 18670-18678: foydalanuvchi: 4 agent 1.5-2 soat oldi. Sabab tahlili: LLM navbatma-navbat ishlagan va mexanik ishni qo'lda qilgan. Yechim: 2 agentli "turbo" arxitektura + `scripts/auto_heal_pipeline.py` (438 doramani 0.05 s da skanerlaydi).
- 18679-18725: `/swarm` Obsidian integratsiyasi: `c:/Users/MuhammadSodiq/Desktop/Antigravity Upgrade/tools/obsidian_fast_recall.py`, `E:\OBSIDIAN\obsidian_knowledge_index.sqlite` (SQLite FTS5, 2164 nota, 6 vault), `C:\Users\MuhammadSodiq\.gemini\config\commands\obsidian.toml`. Gemini ~5 ms va 95% token tejash deb hisobot qilgan (men bu raqamlarni tekshirmadim).

**2026-11-21**
- 18726-18807: VIP referal aksiyasi. G'oya: birinchi 50 kishi, 5 do'st=1 oy, 8=2 oy, 10=3 oy. Gemini avval 4/10 baho berdi (yuqori to'siq, fake akkauntlar, VIP qadrsizlanishi) va 3/7/15 pog'onali variant taklif qildi, foydalanuvchi o'z shartini qoldirdi. Xabar avval faqat foydalanuvchining shaxsiy chatiga yuborildi (ID 11439, 11440, 11443), keyin ixcham variant, foydalanuvchining 6 ta premium custom emoji ID si bilan. Foydalanuvchi ruxsat berdi ("barchaga yubor, aksiyalar bo'limini ham qil").
- 18976: commit `feat(promo): 1-day VIP flash promo section...`. Asosiy menyuda "🔥 1 Kunlik VIP Aksiya (50 ta joy)" tugmasi. Broadcast: 585 ta, 397 yetkazildi, 188 yetkazilmadi (bloklagan).
- 19207-19217: "Qonli gul" xatosi. Donor `__Drama nomi: Qonli gul` yozgan, `clean_dorama_title` prefiksni tozalamadi, yangi kod 539 ochildi. Qo'shimcha: kanal nomi "Drama Box" bo'lgani uchun 53 daqiqalik SUBTITR video "Duanju" deb tasniflanib dublyaj tekshiruvidan o'tib ketgan (`@REDSKY_UZBSUB1`, `Seoulland`). Tuzatish: 539 va storage msg 5910 o'chirildi, `clean_dorama_title` kuchaytirildi, 15 daqiqadan uzun video hech qachon micro-drama emas, yetim dorama (1-qismsiz) ochish taqiqlandi. Commit `4ed6b1a`.

**2026-11-22**
- 19218-19270: "Qonli gul" (413) 3..8-qism msg 5914..5919 (1080p), 413 ga ulandi.
- 19271-19383: bot hostingda qotib qolgan. Yaratildi `scripts/bot_failover_watchdog.py` (har 45-60 s `/ping`, 2 marta javob bo'lmasa Saved Messages ga ogohlantirish + noutbukda `bot.py` ni zaxira sifatida ishga tushiradi, shunda laptop PID 5328). `bot.py` ga `/ping` (javob `PONG_HEALTH_OK`). Commit `feat(watchdog)...`.
- 19412-19491: foydalanuvchi boshqa AI/agent bilan bajarilgan ishning hisobotini yopishtirdi (avtopilot 3 uzilishi tuzatildi, `catalog_sync.py` bilan katalog GitHub orqali, 14 test). Gemini uni commit qildi: `50506b3` (`fix(autopilot): harden listener, add catalog sync, clean watchdog ping and tests`), `origin/main` ga rebase, `scripts/trigger_live_update.py` bilan `/update` yuborildi. Hostingdagi baza: 438 dorama, 5704 qism. Eslatma: watchdog `/ping` bilan chatni to'ldirgan, faqat `PONG_HEALTH_OK` tasdiq deb olinadigan va ping/javobni o'chiradigan qilindi.

**2026-11-23**
- 19492-19642: "100 kunlik yolg'on" 11 (kod 168, msg 5920), "Mening aybdor insonim" 10 (kod 483, msg 5921). Sabab nega avtopilot olmagan: (1) noutbuk 00:11..08:24 uyquda, (2) subtitr filtri ortiqcha qat'iy edi (`seoulland` qora ro'yxatda, havola `section_e_uzb_dub_sub` dagi `_sub` regexga tushgan, `proff dub` `RE_UZB_DUB` da yo'q), (3) `@seoulland_1` va `@section_e_uzb_dub_sub` donor ro'yxatda yo'q.
- 19643-19739: "Aqldan ozdiruvchi o'yinlar (Kakegurui)" kod 539 (qayta ishlatilgan raqam), 10 qism (storage msg 5924, 5925, 5926...), poster `posters/code_539_kakegurui.jpg`, 2018, Yaponiya, Tugallangan. Ketma-ket `/update` lari "cannot lock ref" bergan.
- 19740-19878: "1 kunlik aksiyani olib tashla"; kim foydalandi? Foydalanuvchi ruxsati bilan VIP berildi: `@zanggorioy` (7 do'st, 60 kun), `@Jaylovovass` (6 do'st, 30 kun), keyin qolgan 5 kishiga (7, 5, 5, 5, 5 do'st) 60/30 kun. Foydalanuvchi "nega avtomatik berilmadi?" dedi, sabab: `bot.py` start qismida 5/8/10 ga yetganda `grant_vip()` chaqirilmagan edi. Avtomatik berish qo'shildi. Yangi admin buyrug'i `/view` (tablar: Faollar, Yangilar, Top Ref, VIP, qidiruv `/view <id|@user>`, batafsil kartochka, `+30 kun VIP` / bekor qilish / shaxsiy xabar).

**2026-11-24**
- 19879-20068: foydalanuvchining uzun ingliz tilidagi prompti (ROLE & MISSION): (1) subtitr sizib kirishi (`Crash 2`, `O'rinbosar`), (2) "Niqobdagi" va "Doktor X" o'tkazib yuborilgan. Sabablar: `if has_explicit_sub and not has_dub` (matndagi "O'zbek Tilida(uzb sub)" `has_dub=True` qilgan), hashtag nomlari (`#niqobdagi_muhabbat`) `clean_dorama_title` da bo'sh qator bo'lib qolgan, `@Choson_tv` va `Özbek` imlosi tanilmagan. Yechim: `is_subtitle_release()` (deny-first), `tests/test_subtitle_leak_prevention.py`, commit `1040226`. Promptdagi qoida: DB va storage'da mavjud qatorlarni ro'yxatsiz va tasdiqsiz o'chirma.
- 20069-20091: aksiya tugadi, tugma menyudan olib tashlandi (`keyboards.py main_menu_kb`), eski tugma uchun "Aksiya yakunlandi!" alerti. Commit `f8cddb0`.
- 20092-20198: foydalanuvchi: "avtopilot chota musr". Yaratildi "Dramalar Direct Drop Hub": `Dramalar` kanaliga (`-1004336427887`) 1 dan 22 tagacha qism tashlansa yoki botga lichkada tashlansa, aniqlab bazaga ulaydi, 5 s debounce bilan bitta push + bitta `/update`. Choson nikoh agentligi (355) 13-qism msg 5936.
- 20198-20293: "tashladim, hech narsa bo'lmadi": caption `(1-qisim)` (ikki "i") bilan edi, regex `qis[i]?m` va nomdan `(N-qisim)` tozalash. Natija: kod 544 "Qayta tug'ilgan ruhlar (Abyss)" 16 qism msg 5937..5952. 20294-20357: poster va metadata (2019, tvN), commit `feat(metadata)...`.
- 20358-20561: rasmdagi 26 ta Ongoing dorama skanerlandi. `Tugallangan` ga o'tdi: 101, 486 (8 qism), 501 (4), 509 (2), 510, 511, 512 (3). Yangi qismlar: 502 (13-14) va 517 (3). Qolganlari donorda faqat subtitr yoki hali chiqmagan, Ongoing qoldi.
- 20562-20625: tugallanganlarda "Yangi qismlarni kuzatish" tugmasi yashirildi (`dorama_detail_kb(is_ongoing)`).
- 20626-20676: "NIMA BU?" shunday narsalarni topib yo'q qil: 0 qismli "arvoh" doramalar o'chirildi: `[543] Yuz Kunlik Yolg'On 100`, `[542] (Https://T.Me/Section E...)`, `[546] Tempted Buyuk Fitnachi`. Autopilot endi yangi dorama yozuvi ochishdan oldin storage ID boshqa serialga birikkanligini tekshiradi. Commit `fix(autopilot): prevent orphan dorama creation...`.

**2026-11-25**
- 20677-20735: Daha 17 45-qism posti pastki reklama qatori "1-50-qismlar botga joylandi" ni diapazon deb o'qidi va ikkinchi dorama `[546] Daha 17 Seriali` (50 soxta qator) ochildi. `RE_PROMO_LINE`, sarlavhadagi aniq qism ustuvorligi, `seriali/doramasi/dramasi/filmi` suffikslarini tozalash, `find_dorama_id` qavssiz nom bilan solishtiradi. 546 va 50 qator o'chirildi.
- 20736-20786: `/swarm /goal /keenable-web` autopilot to'liq audit: `auditor-logs`, `auditor-code`, `fixer`, `verifier`. NFKC normallashtirish (matematik bold `𝟏𝟑-𝐪𝐢𝐬𝐦`), apostrof himoyasi, `RE_YEAR_RANGE_FILTER`, `determine_quality` vertikal video uchun `min(w,h)`, `_open_db()` (WAL + `busy_timeout=30000`), `STORAGE_CHANNEL_ID` offseti `autopilot_state.json` da, 16 test.
- 20786-20846: foydalanuvchi "hohlaysizmi qo'shish" tasdig'ini so'radi. Qo'shildi "Qo'shilsinmi?" admin tasdiqlash: `dd_new:`, `dd_attach:` (kod kiritiladi), `dd_cancel:`. Aynan `/goal` xavfsizlik qoidasi sababli `main` ga avtomatik push va `/update` qilinmagan edi, shuning uchun foydalanuvchi "hali ham fix qilmadingmi?" deb g'azablandi (20887).
- 20846-20886 (`/goal /swarm`, 5 agent: auditor-logs, auditor-code, auditor-db, fixer, verifier): `bot.py`/`keyboards.py` P0 va P1: yetim tugmalar (`admin_panel` -> `menu_admin`, `toggle_bookmark:` -> `toggle_bm:`), `html.escape` hamma dinamik matnda, `_parse_cb_ints`, `_PENDING_DROPS_LOCK`. Commit `d9dff77`, `/update` yuborildi. "Yuz kunlik yolg'on 100" 11 (msg 5962) va 12 (msg 5961) kod 168 ga ko'chirildi.
- 20901-20913: foydalanuvchi: matnni menga shunchaki ber va kanalga yaxshiroq style'da tashla. `@uz_kdramalar` post 64 (poster, expandable syujet, 2 tugma) + nusxalash uchun matn.

**2026-11-26 .. 11-29**
- 20914-20947: "qaysi papkada ishlayapsan?" `E:\Agent\Drama Bot`. 11-26: kod 486 10-qism FINAL msg 5966 (2.08 GB, 1080p), kanal post 65.
- 21087: yil 2026 savoli (The Remarried Empress premyerasi 2026-11-03 degan javob, foydalanuvchi Saved Messages dagi Instagram havolalari asosida dorama kodlari ro'yxati (207, 460, 483, 125, 129, 128 ...) so'radi (21095). Gemini ro'yxat berdi (qaysi maqsadda ishlatilishi, masalan postga, transkriptda aniq emas).
- 21233-21511 va 21703: "Artifaktlar Hukmdori" kod 666 (vertikal micro-drama, `mini_drama`): ep 1..10 msg 5967..5976, poster msg 5977, 11..25 (20 manbada yo'q), 26..77 (34 yo'q). Kanal post 66. Foydalanuvchi muammolari: 21-qismda "Oldingi qism" bosilsa "Ushbu qism hozircha bazaga yuklanmagan" (eski kod `current_ep - 1`), tugmalarda xom `<tg-emoji>` HTML. Tuzatish: eng yaqin mavjud qismga o'tadi (21 -> 19), tugmalar `📁 Doramaga qaytish` / `🏠 Bosh menyu`. Keyinroq (step 22063/22160) 20 va 34-qism "o'z o'rniga qo'yildi", 1..75 uzluksiz deb aytilgan, bu oldingi "20 va 34 manbada yo'q" bayoniga zid, transkriptda aniq tushuntirilmagan.
- 21704-21748: "G'alati hisoblagich" 1-fasl kod 175, 16 qism msg 6047..6062, 1080p (Minxo_Tv).
- 21749-21891: "Choson nikoh agentligi" 14-qism (msg 6063) "Bu so'rov eskirgan" xatosi. Sabab: `pending_drops.json` lokal avtopilotda, tugma esa hostingdagi botga boradi. Fallback qo'shildi (xabar matnidan Nomi/Qism/Sifat/Storage ID). 21832: foydalanuvchi "Giper pichoq" tasdiqida adashib Dorama ID `453` ni kino kodi deb yozdi, 2-qism "Yovuz va badavlat 2-fasl" (453) ga ulanib ketdi. Tuzatish: 453 tiklandi (1..10), "Giper pichoq" kod 669, ep 1..8 msg 6064..6071, Tugallangan.
- 21892-21937: avtomatik `/update` bo'lmadi, sabab `catalog_sync` da `gh: Not Found (HTTP 404)` (faol gh akkaunt `ucorecod`). `git remote origin` ga tasdiqlangan `zephcodeer` tokeni qo'yildi ([yashirilgan]), 483 11-qism (msg 6072) push + `/update`.
- 21938-22160: 447 ta dorama skanerlandi: posteri/tavsifi bo'sh 540 (O'rinbosar), 541 (Crash 2), 545 (Kvartira talonchiligi), 667 (Sichqon/Mouse), 668 (Buyuk tush), 669, `[214] Gyeonwoo va pari` 0 qism, noto'g'ri yil `2026` (101 asli 2012, 171 asli 2018). `@[plugin:parallel] @[plugin:keenable]` bilan 7 ta dorama (441, 442, 446, 450, 451, 452, 453) uchun poster, yil, janr, annotatsiya kiritildi, commit `fix(catalog): update verified metadata and posters for 7 doramas`, `/update` bildirgan.

**2026-12-01**
- 22161-22173: yangi qismlar: 100 kunlik yolg'on 13 (msg 6075), Sendan o'zga bir sevgi 11 (msg 6076), Mening aybdor insonim 12 (msg 6077), commit `1fe3162`, lekin `/update` yuborilmagan (lokal sessiyalar chiqib ketgan).
- 22161b-22171: foydalanuvchi "nega hali ham davom etmoqda?" (hammasi yuklangan doramalar Ongoing turibdi). `database.py add_episode` oxirgi qismda statusni `Completed` ga avtomatik o'tkazadigan qilindi, 5 ta dorama (483, 502, 515, 517, 666) `Completed`. Commit `8be2ff0`.
- 22172-22178: foydalanuvchi: Nanyang jumbog'i 14 ta emas va Buyuk fitnachi ham. 502 `total_episodes=33`, Ongoing; 517 Ongoing (`total_episodes` 0). Commit `9d4f4f1`.
- 22179-22189: "kanallardan olmayapti, nega update yuborolmayapsan?" Sabab: `Telethon session is not authorized` (`autopilot.session` va `temp_cmd.session`). Foydalanuvchi o'zi qayta login qildi (22186 "bo'ldimi?", 22189 "Ha, ulandi", listener 100 kunlik yolg'on 12-qismni topdi).
- 22190-22210: foydalanuvchi: avtopilot donor kanallardagi unread xabarlarni sekin, odamga o'xshab o'qisin. `send_read_acknowledge` 2-5 s pauza bilan, startda hamma donor kanallar 1.5-3 s oraliq bilan. 22200 "bo'lmayaptiku": sabab `import random` yo'q (NameError), qo'shildi.

**2026-12-02**
- 22211-22224: "nega yo'q 53 va hkz": `catalog_sync.py` `gh api --method PUT` HTTP 400, Daha 17 51..54 GitHub'ga chiqmagan. Lokal baza `git push` bilan yuklandi (`f5fb2c1`), `catalog_sync.py` endi `git add/commit/push` ishlatadi (commit `chore(catalog): publish latest episodes (Daha 17 51-54 etc)`).
- 22225-22232: foydalanuvchi bot xabarini yopishtirdi: "Doktor X: Oq Xalatli Mafia (Kod: 670)" 1..N-qism avtomatik qo'shilgan (Drama Box kanalidan, 720p), ya'ni 101 ning dublikati. 670 va 10 ta qism o'chirildi, 101 ga aliaslar qo'shildi (`Doktor X: Oq Xalatli Mafia, Doctor X: Mafia in White, Doktor X`), commit `19a58e6`. Ildiz: `SequenceMatcher < 0.88`, `xalatli` so'zi ortiqcha. 3+ so'zli nomlarda biri ikkinchisining ichida bo'lsa (fasl raqamlari bir xil) darhol ulanadi. Avtopilot qayta ishga tushirildi, commit `dd59d34` (`fix(autopilot): improve donor matching and human-like read ack`).
- 22246-22260: mini-dramalar: 1..20-qism hamma uchun bepul, 21+ VIP yoki referal. Oddiy doramalar: 1-3 bepul. Commit `c204a8d` (`feat(micro-drama): allow episodes 1-20 free...`).
- 22261-22272: foydalanuvchi skrinshot yubordi ("berdi devoti hammasida barchasini fix qil"). `bot.py` da `send_episode` va `cb_get_ep` `d` ni bazadan olmasdan `d.get("category")` ishlatgan (NameError). `d = await db.get_dorama_by_id(...)` qo'shildi, commit `2a2ca35` push qilindi. 22271: "update ni nega o'zing yubormayapsan?". Javob: `temp_cmd.session` chiqib ketgan, `autopilot.session` listener tomonidan band.

---

## 2) Qarorlar va sabablari

- Faqat O'zbek tilidagi dublyaj. Subtitr (`uzb sub`) rad etiladi. `is_subtitle_release()` deny-first, dublyaj indikatorlari (`o'zbek tilida`, `proff dub`, `Choson_tv`, `Minxo_Tv`, `ovoz berilgan`) majburiy.
- Eng muhim tartib: BIRINCHI botga joylanadi, KEYIN 1 daqiqadan so'ng kanal e'loni. Keyinroq foydalanuvchi "kanalga post qo'yish shart emas" degan (avtopilot kanalga yozmaydi). Faqat so'ralganda qo'lda e'lon.
- Views hisoblagichini `userdata.db` ga ko'chirish: git `reset --hard` dan himoya (`doramas.db` git'da kuzatiladi, userdata.db yo'q).
- Telegram'da yuborilgan broadcast'ni o'chirib bo'lmaydi, shuning uchun uni "ko'mish" strategiyasi (yangi premyera kartasi).
- Hosting uzilsa noutbukdagi zaxira bot (failover watchdog) va `/ping` salomatlik tekshiruvi.
- Donor message_id tartibiga ishonmaslik: videoni OCR bilan o'qib raqamlash (Vision Quality Gate).
- 15 daqiqadan uzun video micro-drama emas. Micro-dramalar `category='mini_drama'`.
- Yangi dorama faqat 1-qism kelganda ochiladi; boshqa holatda "Qo'shilsinmi?" admin tasdiqlash (`dd_new/dd_attach/dd_cancel`). Boshqa mavjud doramaga fuzzy match (aliaslar, 3+ so'z qoidasi).
- `catalog_sync.py` GitHub'ga `git push` orqali (API HTTP 400/404 dan voz kechildi).
- `/goal` rejimi `main` ga avtomatik push/`/update` qilmaydi (xavfsizlik qoidasi). Bu foydalanuvchini bir necha marta g'azablantirgan, shuning uchun push/update'ni so'ralsa darhol qilish kerak.
- Agent soni (foydalanuvchi talabi): xato topuvchi, ikkinchi tekshiruvchi, uchinchi arbitr (3 agent) yoki `/swarm` 4-11 agent. Keyin vaqt uzayib ketgani uchun 2 agent + deterministik skript.
- Mini-dramalar bepul chegarasi 20 qism (foydalanuvchi: "20 chi qism gacha tekin bo'lsin, keyin VIP yoki odam qo'shish").

## 3) Aniq fayl / funksiya / komanda nomlari

Fayllar: `bot.py`, `database.py`, `keyboards.py`, `notifications.py`, `config.py`, `doramas.db` (git'da), `userdata.db` (git'da emas), `donor_channels_filtered.json`, `scripts/autopilot_donor_listener.py` (eng ko'p tahrirlangan, 41 marta), `scripts/autopilot_supervisor.ps1`, `scripts/start_autopilot.ps1`, `start_autopilot.bat`, `scripts/autopilot.log`, `scripts/autopilot_state.json`, `pending_drops.json`, `scripts/catalog_sync.py`, `scripts/bot_failover_watchdog.py`, `scripts/watchdog.log`, `scripts/fast_ingest.py`, `scripts/auto_heal_pipeline.py`, `scripts/episode_vision_validator.py`, `scripts/trigger_live_update.py`, `scripts/update_bot_corecod.py`, `scripts/send_compact_promo.py`, `scripts/send_promo_preview_to_admin.py`, `scripts/notify_vip_winners.py`, `scripts/notify_remaining_vip.py`, `scripts/add_artifaktlar_episodes_26_77.py`, `scripts/fix_giper_pichoq_complete.py`, `scripts/update_hisoblagich_1080p.py`, `scripts/cleanup_539.py`, `scripts/cleanup_ghost_doramas.py`, `posters/code_<kod>.jpg`.
Testlar: `tests/test_views_counter.py`, `tests/test_subtitle_leak_prevention.py`, `tests/test_direct_storage_drop.py`, `tests/test_autopilot_comprehensive.py`, `tests/test_catalog_sync.py`, `tests/test_watchdog_ping.py`, `tests/test_autopilot_new_dorama.py`, `tests/test_autopilot_triggers.py`, `tests/test_collision_and_catalog.py`.
Funksiyalar: `search_doramas`, `increment_views`, `sync_views_to_doramas_db(_sync)`, `get_top_doramas`, `get_stats`, `add_episode` (statusni avtomatik `Completed`), `execute_git_update`, `show_dorama_detail`, `send_episode`, `cb_get_ep`, `cb_admin_broadcast_promo` (o'chirilgan), `is_user_channel_member`, `check_and_reward_qualified_referral`, `grant_vip`, `dorama_detail_kb(is_ongoing)`, `main_menu_kb`, `clean_dorama_title`, `parse_episodes`, `find_dorama_id`, `is_subtitle_release`, `is_uzbek_dubbed`, `determine_quality`, `normalize_for_filter`, `process_direct_storage_message`, `process_direct_user_msg`, `_open_db`, `_parse_cb_ints`, `cb_dd_new/cb_dd_attach/msg_dd_attach_code`. Regexlar: `RE_UZB_DUB`, `RE_SUBTITLE`, `RE_PROMO_LINE`, `RE_YEAR_RANGE_FILTER`.
Buyruqlar: `/update`, `/ping` (`PONG_HEALTH_OK`), `/view`, `/broadcast_premiere`, `/premiere_499`, `/clean_promo`, `/swarm`, `/goal`. Callbacklar: `admin_broadcast_promo`, `dd_new:`, `dd_attach:`, `dd_cancel:`, `toggle_bm:`, `menu_admin`.
Git: `gh auth switch --user zephcodeer`; `git checkout --theirs doramas.db` (konfliktlarda doramas.db uchun), bir marta `git reset --hard origin/main` + skriptni qayta ishga tushirish (step 21681).
Commitlar (Gemini hisobotidan): `7ab41e2`, `4ed6b1a`, `50506b3`, `1040226`, `f8cddb0`, `d9dff77`, `1fe3162`, `8be2ff0`, `9d4f4f1`, `f5fb2c1`, `19a58e6`, `dd59d34`, `c204a8d`, `2a2ca35`.

Doramalar kodlari (asosiylari): 101 Doktor X, 168 100 kunlik yolg'on, 171 Daha 17, 175 G'alati hisoblagich 1, 241 Sendan o'zga bir muhabbat, 355 Choson nikoh agentligi, 383 id / 483 kod Mening aybdor insonim, 413 Qonli gul, 421 Shartnoma asosidagi er, 453 Yovuz va badavlat 2 / Giper pichoq (id 453, kod 669), 481 Bechoralar, 486 Imperatritsaning ikkinchi nikohi, 499 G'alati hisoblagich 2, 502 Nanyang jumbog'i, 517 Buyuk fitnachi, 537/538, 539 Kakegurui, 544 Abyss, 666 Artifaktlar Hukmdori, 667/668/669. Eslatma: `id` va `code` ikki xil raqam (adashish bo'lgan).

## 4) Foydalanuvchi qoidalari va g'azablangan joylar

Qoidalar:
- Til: o'zbek, lo'nda va amaliy. Anti-overthinking / Fast-Path (1-2 qadamda).
- Subtitr yo'q, faqat O'zbek dublyaj. Mini-dramalar ham kerak.
- Tartib: bot avval, kanal 1 daqiqadan keyin. Ko'pincha: kanalga e'lon shart emas ("buni kanalga aytishing shart emas", "tarjima, subtitr emas").
- Aksiya/promo xabarlari avval FAQAT unga ko'rsatiladi, u tasdiqlagandan keyingina boshqalarga ketadi. Premium custom emoji, samimiy va qisqa, formal emas.
- Xatolarni "ildizi, bakteriyasi, virusi bilan" top (`/swarm`, `/goal`, 4-11 agent). Agentlar vaqtni cho'zmasin.
- Tugallangan doramada "yangi qismlarni kuzatish" tugmasi bo'lmasin. Mini-dramalar 20 qismgacha ochiq.
- Kanalga e'lon: avvalgisidan yaxshiroq style'da, unga esa matnni shunchaki berish.
- Avtopilot odamga o'xshab donor kanallarni sekin "read" qilsin.
- Auto-ishlamasa uni yoki noutbukda ishlatish yoki xabar berish kerak (19271).
- DB'dan qator o'chirishdan oldin ro'yxat va tasdiq (foydalanuvchi promptida), lekin real ish jarayonida u o'zi "yo'q qil" deb buyurgan holatlarda o'chirilgan.

G'azab / keskin joylar:
- Adashib broadcast tugmasi: "tezda to'xtat va o'chirib yubor!!! 400+ odamga borib bo'ldi".
- "hech narsa bo'lmadi" (11-20), "yana xatolar bor!" (11-20), "juda ko'p vaqt oldi" (2 marta: 11-20 va 1.5-2 soat), "Qilishing kerak bo'lgan ish juda oddiy edi, nega qilmading?" (avtopilot).
- "avtopilot chota musr ishlayapti" (11-24), "NIMA BU??? yo'q qil" (0 qismli arvoh doramalar), "avtopilot musr ishlavoti" (Daha 17 dublikat), "fix qila olmading mi hali ham", "buni hali ham fix qilmadingmi?" (/goal push qilmagan).
- "nega bunday narsa???" va "nega hali ham davom etmoqda???" (Ongoing status), "nega update qilolmayapsan?" va "update ni nega o'zing yubormayapsan?" (2 marta, 12-01 va 12-02), "qaysi miyabilan avto narsa bularni qo'shib 2 ta qilib qo'yvoti?" (Doktor X 670), "berdi devoti hammasida barchasini fix qil!!!".

## 5) Xatolar va tuzatishlar (qisqa)

| Xato | Sabab | Tuzatish |
|---|---|---|
| Tugma 2 = 3-qism (421) | donor ommaviy yuklash tartibi + captionsiz raqamlash | OCR bilan qayta indekslash, `episode_vision_validator.py` |
| Views nolga tushadi | git reset hard, debouncesiz, lock | `userdata.db`, 1 soat debounce, sync |
| Adashib broadcast | admin tugmasi | handler o'chirildi, ko'mish uchun premyera yuborildi |
| Qonli gul 539 | `__Drama nomi:` prefiksi, "Drama Box" -> duanju | `clean_dorama_title`, 900 s qoida, 539 o'chirildi |
| 5920/5921 olinmagan | uyqu, subtitr filtri ortiqcha qat'iy | filter yumshatildi, kanallar qo'shildi |
| Crash 2 / O'rinbosar subtitr | `not has_dub` aylanib o'tish | deny-first `is_subtitle_release` |
| Niqobdagi o'tkazilgan | hashtag nom bo'sh qoldi | hashtag parser |
| Qisim (ikki "i") | regex | `qis[i]?m` |
| 0 qismli arvoh doramalar | yozuv ochish tekshiruvdan oldin | oldindan storage ID tekshiruvi |
| Daha 17 Seriali 546 | reklama qatori diapazon, `seriali` suffiks | `RE_PROMO_LINE`, suffiks tozalash |
| "Bu so'rov eskirgan" | pending_drops lokalda, bot hostingda | matndan fallback |
| 21-qismda "Oldingi qism" | `current_ep-1` | eng yaqin mavjud qism |
| 453 ga adashib ulandi | foydalanuvchi ID ni kod deb kiritgan | 453 tiklandi, Giper pichoq 669 |
| `/update` ketmadi | gh akkaunt `ucorecod`; sessiya chiqib ketgan; `catalog_sync` HTTP 400 | `gh auth switch`, remote'ga token, relogin, `git push` ga o'tish |
| Avtopilot 12 s da qayta-qayta to'xtaydi | `session is not authorized` | foydalanuvchi qayta login qildi |
| Read ack vazifasi o'lgan | `import random` yo'q | qo'shildi |
| 670 Doktor X dublikat | fuzzy < 0.88 | 3+ so'z qoidasi, aliaslar |
| `send_episode`/`cb_get_ep` NameError (`d`) | `d` olinmagan | `d = await db.get_dorama_by_id(...)`, commit `2a2ca35` |

## 6) OXIRGI HOLAT va yarim qolgan ishlar

Suhbat 2026-12-02 14:02 UTC (19:02 +05:00) da shunday tugadi: foydalanuvchining oxirgi xabari (step 22271): "update ni nega o'zing yubormayapsan?". Gemini javobi (22272): `/update` yubora olmayapman, chunki `temp_cmd.session` Telegram'dan chiqib ketgan (`not authorized`), `autopilot.session` esa fonda listener tomonidan band, bir sessiyani ikki skript bir vaqtda ochsa Telegram sessiyani chiqarib yuboradi. Taklif: foydalanuvchi `temp_cmd.session` ga telefon raqami bilan 1 marta kirib qo'ysa, keyin har safar o'zi avtomatik `/update` yuboradi. Foydalanuvchi javob bermagan (transkript shu yerda tugaydi).

Yarim qolgan / ochiq:
1. **Hostingdagi bot hali eski kodda bo'lishi mumkin.** GitHub'ga push qilingan, lekin `/update` yuborilmagan: `2a2ca35` (NameError fix: `send_episode`/`cb_get_ep`), `c204a8d` (mini-drama 1-20 bepul), `dd59d34` (avtopilot matching/read ack), `19a58e6` (670 o'chirildi, aliaslar), `f5fb2c1` (Daha 17 51..54). Foydalanuvchi `/update` ni qo'lda yuborishi kerak. Eng yomoni: hosting hozir NameError bilan qism ochmasligi mumkin (foydalanuvchi skrinshot yuborgan xato). Yuborilganini transkript tasdiqlamaydi.
2. `/update` yuborish yo'li buzilgan: `temp_cmd.session` autorizatsiyadan chiqqan. Yechim kutilyapti (foydalanuvchining telefon login'i; kodni va parolni foydalanuvchi o'zi kiritishi kerak, men ularni so'ramayman va yozmayman). `autopilot.session` ni boshqa skript bilan bir vaqtda ishlatish xavfli.
3. `relogin.bat` (22185) taklif qilingan, lekin yaratilmagan (foydalanuvchi o'zi qayta login qilgan ko'rinadi). Keyin sessiya yana chiqib ketgan.
4. Skrinshotdagi (step 22261) aniq xato matni transkriptda ko'rinmaydi (rasm). Faqat NameError tuzatilgani ma'lum; "hammasini fix qil" talabi umumiy edi.
5. Foydalanuvchi talab qilgan: "donor avtopilotni yaxshila" qisman bajarilgan (matching, read ack), lekin to'liq audit emas. `22190` "bu xabarlarni sekin o'qisin" bajarildi (import random xatosi bilan, keyin tuzatildi).
6. Tuzatishning real yangi qism bilan ishlashi tekshirilmagan (22 noyabr: "hali kuzatilmadi"). Bu davrda 539 (Kakegurui) kodining qayta ishlatilishi, `[214] Gyeonwoo va pari` (0 qism) va Wave 2 / 666 ning 20-34 qismlar holati aniq yopilmagan.
7. Noutbuk uyquga o'tmasligi va `autopilot_supervisor.ps1` orqali avtomatik ishga tushish sharti. Failover watchdog (`bot_failover_watchdog.py`) 11-23 da qayta ishga tushirilgan (step 19638), keyingi holati noma'lum. Agar u noutbukda ikkinchi `bot.py` ni ishga tushirgan bo'lsa, hosting bilan ikkita bot bir tokenda polling qilishi xavfi bor (transkriptda tekshirilmagan).
8. Bot-Hosting.net serveri 22-noyabrda tugashi kerak edi, uzaytirish tasdig'i ko'rinmaydi. Keyinroq (11-22) hosting qotib qolgan, ammo 12-02 gacha ishlagan.
9. Git holati (hozirgi worktree'da): kuzatilmaydigan `doramas.db-shm`/`doramas.db-wal`; Gemini'ning `E:\Agent\Drama Bot` repo'si va bu worktree o'rtasidagi sinxronlik tekshirilmagan.

Xavfsizlik eslatmasi: Gemini `git remote origin` URL'iga GitHub tokenini yozgan ([yashirilgan]); `.env`, API ID/HASH, Telethon `*.session` fayllari va telefon login'i loyihada. Bularni qayta ishlatish va git'ga kiritmaslikka e'tibor.
