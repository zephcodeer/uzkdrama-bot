# Digest 1: checkpoint 7-12 (2026-10-26 .. 2026-10-28)

Manba: E:\Temp\agy\group1.txt (2270 qator). Eslatma: faylda bir nechta joy "<truncated N bytes>" bilan kesilgan (CP7 ~1.7KB, CP9 ~32KB+6KB+2KB+68KB, CP10 ~66KB+25KB, CP11 ~10KB). Kesilgan qismlardagi foydalanuvchi xabarlari va logi yo'q; faqat qolgan matn va <summary> bloklariga tayandim.

Umumiy kontekst: Admin ID 7141955036 (foydalanuvchi MuhammadSodiq). Bot @uzkdrama_app (bot id 8965224954, nomi 'uz Dramalar (Doktor X)'). Papka E:\Agent\Drama Bot. Maxfiy saqlash kanali -1004336427887 (har qism = shu kanaldagi message_id). DB: doramas.db (katalog), userdata.db (foydalanuvchi holati). GitHub: private repo zephcodeer/uzkdrama-bot, branch main. Hosting: Bot-Hosting.net (Pterodactyl, 256MB RAM/512MB disk, Python 3.14.8, aiogram 3.31.0).

## 1. Xronologiya

- 2026-10-26 (CP7): Foydalanuvchi Telegram kanal havolalari (msg id bo'yicha) bilan ko'p dorama ro'yxatini berdi (Inqirozdagi doktorlar, Yorqin Tarvuz, Biz barchamiz o'likmiz, Oʻlim oʻyini, Qotillar do'koni 1/2, Mening ismim, Qasoskor/Hushyor, Baxt, O'zganing qasosi, Biznes taklifi, Do'zaxdan kelgan sudya, Vinchenzo, Asl go'zallik, Goblin, K2 tansoqchi ...). Skrinshotlar asosida yana doramalar ro'yxati (`doramalar_royxati.md`, Antigravity brain papkasida) tayyorlandi. Talab: hammasi posterlari bilan, mukammal kiritilsin. Holat: 25 ta dorama (294 qism) avval kiritilgan; yangi to'plam: 44 dorama, ~600+ qism, msg 318..967 (Yovuzlarning yovuzi, Pinokkio, Notanish doktor 40 qism, Pentxaus 1/2/3 fasl, Zombilar qirolligi, Jonajon uy, W: Two Worlds, 25 21, 30 lekin 17, Orzular qanotida va h.k.). Buzuq `googlecloudtools.datacloud_telemetry` PreToolUse hook papkasi o'chirildi.
- 2026-10-27 (CP8): 44 dorama deploy qilindi (645 yangi qism) -> katalog 69 dorama / 939 qism. Poster audit (Katta sichqon, Ovchi itlar, Darbadar ruh postrlari almashtirildi). Poster yo'llari nisbiy `posters/<fayl>` qilindi. Hosting tanlash: pythonanywhere, wispbyte ko'rildi, bot-hosting.net tanlandi. Git repo yaratildi, private qilindi, ~80 dev/scraper skript `scripts/` ga ko'chirildi. Serverda `main.py` entrypoint muammosi hal bo'ldi ("Ishladi!"). `/update` komandasi boshlandi.
- 2026-10-27 (CP9): G'alati Hisoblagich, Tanlangan oila, Erimga turmushga chiq, Jilmay... kabi yangi to'plamlar (msg 1026+). VIP bilan bog'liq `ICON_VIP is not defined` va `episodes is not defined` xatolari serverda. Foydalanuvchi animatsion emoji ID ro'yxatini berdi. 142 dorama uchun poster/metadata audit; commit 57df884. Code 241/242 (ongoing) tuzatish.
- 2026-10-28 (CP10): Najot Shifoxonasi 1 fasl (msg 1865-1884). VIP "dnx" xatosi (restartdan keyin VIP yo'qolishi) -> DB ajratish (commit 97c2e33), promo bepul rejim (commit f28c884), `get_promo_free_kb` xatosi -> keyboards.py ga ko'chirish. 🎁 emoji ID berildi.
- 2026-10-28 (CP11): Taklif bo'limi, statistika ishlamasligi, umumiy xatolar tahlili, to'liq stress test, `Qoʻrqinchli muhabbat.md` dan 61 dorama/767 qism (kodlar 244-302, commit b6ccf9a), 12 ta yo'qolgan handler tiklandi (commit cc4a71d), Avengers 1-4 + Avengers Assemble + Ikki Sonata (kodlar 303-308, msg 2655-2700, commit e78f094). Jami 208 dorama, 2599 qism.
- 2026-10-28 (CP12): Posterlar (8 ta HTTP, 8 ta noto'g'ri nisbat), ko'rishlar (views) qayta kalibrlandi, qidiruv dvigateli (o'zbekcha stemming) qayta yozildi, tugma yorliqlari, `/update` mustahkamlandi (commit 899a36c, 458c9e4).

## 2. Arxitektura / dizayn qarorlari va sabablari

- userdata.db ni doramas.db dan ajratish (users, bookmarks, history, orders, settings, system_settings, dorama_suggestions). Sabab: `git reset --hard`/pull VIP va foydalanuvchilarni o'chirib yuborardi (bitta odam VIP olib, restartdan keyin yana VIP so'ralgan). `userdata.db*` .gitignore ga qo'shildi; `init_db()` da eski doramas.db dan avtomigratsiya.
- Promo rejim: `system_settings` jadvali (`promo_free_override='auto'`, `min_users_for_vip=100`). Foydalanuvchi talabi: kamida 100+ foydalanuvchi bo'lguncha VIP vaqtincha o'chiq, hamma bepul. `is_promo_free_mode()`, `get_promo_status()`, `set_system_setting()` database.py da; `is_user_unlocked()` promo da `True, "promo_free", 0, 0` qaytaradi.
- Klaviatura quruvchilar faqat keyboards.py da (bot.py da InlineKeyboardBuilder import yo'q edi, NameError berdi). Doimiy qoida: bot.py da keyboard builder yozilmaydi.
- Poster arxitekturasi: avval lokal fayl (`FSInputFile(posters/<slug>.jpg)`), zaxira HTTP URL. Hamma poster lokal fayl bo'lishi kerak, chunki Telegram serveri upload.wikimedia.org dan olib bo'lmaydi (403/429) -> `TelegramBadRequest` -> matn-only rejim (`render_text_screen`). `poster_url` DB da nisbiy `posters/<fayl>`; bot.py da `os.path.join(config.BASE_DIR, "posters", basename)` resolver.
- Poster manbalari: OMDB (kalit [yashirilgan]) + `._V1_FMjpg_UY1200_.jpg` almashtirishi, TVMaze, Wikipedia REST (`/api/rest_v1/page/summary/<slug>`), TMDB, IMP Awards. Wikimedia uchun maxsus User-Agent kerak (429 oldini olish).
- Hosting: Pterodactyl `/home/container`, entrypoint `main.py` (repo da main.py ham bor, bot.py ham). Process restart: `os.execv(sys.executable, [sys.executable]+sys.argv)`.
- `/update` (admin) + admin paneldagi `admin_git_update` tugmasi: `execute_git_update()`; oxirgi shakl: `GIT_TERMINAL_PROMPT=0` + `git fetch origin main` + `git reset --hard origin/main`, 2 soniyada restart. Sabab: `git pull` serverda "Username for https://github.com" so'rab 90s osilib qolgan; web konsol tez-tez "Connection lost" beradi.
- Qidiruv (database.py): `stem_uzbek_token(w)` (-ligim, -lik, -lar ...), `COMMON_STOPWORDS` (mening, sening, bir, va, bu ...), "informative token constraint" (kamida bitta stopword bo'lmagan token mos kelishi shart), hamma token mos kelsa 90+ ball. Sabab: "mening qiroligim" 10 ta begona "Mening ..." sarlavhani chiqarib, kerakli [245] ni 5-o'ringa tushirgan.
- Tugma yorliqlari: `doramas_list_kb` 35 belgidan oshsa qavsdagi inglizcha nomni olib tashlaydi ("...") kesilmasligi uchun.
- Hostingdagi eski bytecode muammosi: `git reset --hard` dan keyin jarayonni o'ldirish shart (`pkill -9 -f python3`), aks holda xotiradagi eski kod ishlaydi.
- `safe_answer` ga HTML teg tozalagich (`re.sub(r'<[^>]+>','',text)`), chunki alert popupda xom teglar ko'rinardi.
- Ongoing logikasi: status='Ongoing', total_episodes (rasmiy) va yuklangan qismlar alohida; ko'rsatish: "Jami qismlar | Yuklangan qismlar | Holati". Ongoing menyusi yangi qism chiqqanda obunachilarni xabardor qiladi.

## 3. Aniq nomlar

Fayllar: bot.py, main.py, database.py, keyboards.py, emojis.py, config.py (`config.BASE_DIR`), check_ast.py, parse_filled_list.py (vaqtinchalik), deploy_mega_batch.py (vaqtinchalik), `scripts/` (~80 dev skript), `scratch/` (comprehensive_live_test.py, test_keyboards_execution.py, ingest_avengers_and_sonata.py, parse_precise_table.py, update_codes_241_242.py), `posters/`, .gitignore (.env, *.session*, temp_*, media, userdata.db*), .env.example, requirements.txt (aiogram>=3.17, aiosqlite, python-dotenv, aiohttp, pillow), README.md, `ojiz_session.session` (Telethon).
Jadvallar/ustunlar: doramas (code, poster_url, total_episodes, status 'Ongoing'/'Tugallangan', year, actors, views, category: marvel/korea/china...), episodes (channel_message_id, episode_number, quality '1080p'). Kodlar 101..308 (CP12 holati), yangi kodlar 309 dan.
Funksiyalar/handlerlar: send_episode, cb_get_ep, cb_menu_home, cb_menu_latest, cb_menu_top, cb_menu_bookmarks, cb_view_dorama, cb_ep_page, cb_toggle_bm, cb_toggle_sub, cb_menu_search, process_numeric_code, process_search_query, cb_menu_vip, handle_vip_trigger, trigger_dorama_suggestion, execute_git_update, safe_answer; keyboards: build_display_episodes, dorama_detail_kb(bookmarked, subscribed, page, episodes), admin_panel_kb, categories_hub_kb, ongoing_doramas_kb, main_menu_kb, doramas_list_kb, promo_free_kb.
Callback datalar: admin_git_update, menu_latest:0, menu_home.
Komandalar: /update, /vip, /start; "Menu" doimiy tugmasi va buyruqlar o'rnatiladi.
Emoji konstantalari: ICON_VIP (alias, ICON_CROWN ga), ICON_CROWN, ICON_GIFT, ICON_POPCORN, ICON_ARROW_LEFT; `CUSTOM_EMOJIS` dict (emojis.py). Foydalanuvchi bergan animatsion emoji ID lari ro'yxati (CP9 da: 💥 💖 🧠 🔮 😂 🧟 📜 👑 🦸 🇰🇷 🇨🇳 🇹🇷 🎬 ⚠️ ⏳ 🔄 🚀 📁 ℹ️ 1️⃣2️⃣3️⃣) ID larini to'liq keltirmayman; 🎁 = 6024007883966912557 (sirli emas, lekin keyin faylga qarang).

## 4. Foydalanuvchi qoidalari va g'azab joylari

- Hamma dorama POSTER bilan, vertikal HD, rasmiy, bir paytda kiritilsin; "poster esdan chiqmasin" (CP7). Reklamasiz, gambling/1xbet reklamasi umuman yo'q (mutlaq cheklov).
- Ma'lumotlar to'g'ri bo'lsin: yil, aktyorlar (haqiqiy), qismlar soni, ongoing/tugallangan. Foydalanuvchi g'azablangan: "malumotlar ham to'g'ri emas!!!", "koplarnikida daje poster ham yoq", "juda koplarniki hato qoyilgan va korishlar ham".
- Foydalanuvchi aytgan boshqa xato qilgan bo'lishi mumkin: "yana hatolaring ni izla va fix qil", "barcha joyingni tekshir".
- Faqat oddiy Unicode emoji bo'lsa botda ayt; foydalanuvchi animatsion emoji ID beradi. Tugmalarda statik unicode emoji yo'q: faqat `icon_custom_emoji_id` (takroriy "🇰🇷 🇰🇷" kabi ikki emoji = "slop").
- VIP vaqtincha o'chirilsin (100+ foydalanuvchigacha), hamma uchun bepul aksiya. VIP olgan odam restartdan keyin yo'qolmasligi shart.
- Taklif bo'limi (qaysi drama qo'shilsin) bo'lsin; statistika ishlashi kerak.
- Repo PRIVATE (public bo'lmasin; keyin CP11 da foydalanuvchi "public qildim" degan, aniq sababi kesilgan qismda). 
- Doimiy qoidalar (Commitments): Uzbek tili, jonli, aniq, tezkor, xolis ("brutally truthful, non-sycophantic"), anti-slop; token/.env/session hech qachon commit qilinmasin; posterlar majburiy; userdata.db git dan va doramas.db dan mustaqil; yangi kodlar 309 dan; ko'rishlar real ko'rinsin (~3000-5000 yangi uchun); har skript boshida `sys.stdout.reconfigure(encoding="utf-8")`.
- Foydalanuvchi har o'zgarishdan keyin Telegramda `/update` yuborib sinkronlaydi.

## 5. Xatolar va tuzatishlar

1. JSON hook "datacloud_telemetry" modul yo'q -> plagin papkasi o'chirildi.
2. `parse_filled_list.py` "Doona!" ni "!" tufayli o'tkazib yuborgan -> regexga `!` qo'shildi.
3. Serverda `/home/container/main.py` topilmadi -> main.py entrypoint.
4. aiogram 3: `AiohttpSession(connector=...)` TypeError -> `connector` olib tashlandi, main() da qayta urinish tsikli.
5. PowerShell qo'shtirnoq xatolari -> skriptlarni .py faylga yozish.
6. README da haqiqiy bot token commit bo'lib qolgan -> placeholder `your_bot_token_here`, `git commit --amend --no-edit` (push dan oldin).
7. `NameError: ICON_VIP` va `NameError: episodes` (send_episode, cb_get_ep) -> ildizi: `git reset --hard` jarayonni to'xtatmay qilingan (eski bytecode). ongoing_doramas_kb da ICON_CROWN ishlatildi, ICON_VIP alias qoldi; foydalanuvchiga `pkill -9 -f python3`.
8. Windows cp1252 UnicodeEncodeError -> stdout reconfigure utf-8.
9. Code 239 SBS poster birinchi urinishda yiqildi -> reconfigure bilan qayta yuklandi.
10. `InlineKeyboardBuilder` NameError va `get_promo_free_kb() takes 0 positional arguments but 1 was given` -> `promo_free_kb` keyboards.py ga ko'chirilishi kerak (CP10 dagi reja).
11. Bot-Hosting "Console auth failed" / "Connection lost before the command finished" -> zararsiz idle timeout; foydalanuvchi `—` (em-dash) ni `--` o'rniga yozgan; yechim: `/update`.
12. Test mock xatolari: `dorama_detail_kb(is_bookmarked=...)` -> to'g'ri nomlar bookmarked/subscribed/page/episodes; `KeyError channel_message_id`; `cb_menu_suggest` yo'q (haqiqiy nomi trigger_dorama_suggestion).
13. Markdown jadvalda `|` bo'lgan sarlavhalar (`Otashin joziba | Affinity`) -> parse_precise_table.py regex chegara parseri.
14. Wikipedia thumb URL 404/429 -> original URL yoki TMDb/IMP Awards + UzKdramaBot/2.0 User-Agent.
15. `NameError: difflib` database.py -> import qo'shildi.
16. Qidiruvda teskari mantiq (`q_clean.startswith(t_tokens[0])` 94 ball) -> olib tashlandi.
17. Poster muammolari: Katta sichqon (Netflix multfilm posteri -> 2000x3000 rasmiy), Ovchi itlar (16:9 -> 810x1200), Darbadar ruh (1:1 -> 810x1200); CP12 da yana 8 HTTP va 8 noto'g'ri nisbatli (XO Kitty 299, Avengers Assemble 304, Love Untangled 257, Study Group 246, Otashin joziba 250, Sening yorqin mavsumingda 262, Yozilmagan Seul hikoyasi 284, Men bugundan insonman 239).
18. 12 ta handler yo'qolgan edi -> tiklandi (commit cc4a71d).
19. Code 242 "Yuragimni quvvatla": foydalanuvchida 7 qism (msg 1920-1926), rasmiy 10 -> total_episodes=10, Ongoing, 2026, aktyorlar Kim Young-kwang, Chae Soo-bin, Cha Woo-min, Shin Do-hyun. Code 241 "A Love Other Than Yours": jami 14, 7 yuklangan, Ongoing, 2026. Code 174 O'rgimchak Odam: Tugallangan.

## 6. Hal bo'lmagan / yarim qolgan ishlar

- CP10: `promo_free_kb` ni keyboards.py ga ko'chirish, ICON_GIFT ni keyboards.py/emojis.py ga qo'shish, bot.py dagi buzuq `get_promo_free_kb` ni olib tashlash va tekshirish (AST + test) summary da "keyingi qadam" sifatida qolgan; keyingi CP larda bajarilgani aniq yozilmagan.
- CP9: scratch/update_codes_241_242.py ni ishga tushirish, doramas.db commit/push keyingi qadam sifatida qolgan; bajarilishi tasdiqlanmagan.
- Najot Shifoxonasi 1 fasl (msg 1865-1884, 20 qism) kiritilgani CP10-12 summary larida ko'rinmaydi (ulush kesilgan qismda bo'lishi mumkin).
- CP12: foydalanuvchiga `/update` yuborishni va natijalarni (qidiruv, posterlar, views, tugmalar) aytish kerak edi; yangi batch kelsa kod 309 dan.
- Taklif bo'limi va statistika tuzatishi foydalanuvchi talabi sifatida CP11 da bor, lekin summary lari aniq natijasini yozmaydi (faqat `dorama_suggestions` jadvali va trigger_dorama_suggestion ko'rinadi).
- "Fix emojilar" bo'yicha foydalanuvchi bergan to'liq animatsion emoji xaritasini kodga to'liq qo'llash holati noaniq.
- Foydalanuvchi "public qildim" degan (CP11), repo ochiq bo'lsa sir ochilib ketmasligi uchun tarixni tekshirish kerak (README dagi token amend qilingan, lekin shu faylda tasdiq yo'q).

## Eng muhim xulosa

1. Bot aiogram+SQLite; katalog doramas.db (git da), foydalanuvchi/VIP/sozlamalar userdata.db (git dan tashqarida), CP12 da 208 dorama / 2599 qism, kodlar 101-308, keyingi kod 309.
2. Yetkazish: GitHub private repo -> Bot-Hosting.net; admin Telegramdan `/update` (GIT_TERMINAL_PROMPT=0, fetch + reset --hard + execv); reset dan keyin eski jarayonni o'ldirish shart.
3. Har dorama uchun lokal vertikal HD poster (`posters/`), haqiqiy aktyor/yil/qismlar soni, ongoing holati to'g'ri bo'lishi shart; foydalanuvchi noto'g'ri ma'lumot va posterga qattiq g'azablanadi.
4. 100+ foydalanuvchigacha hamma narsa bepul (promo rejim); tugmalarda faqat custom animatsion emoji, klaviaturalar faqat keyboards.py da; token/.env/session hech qachon commit qilinmaydi.
5. Qidiruv o'zbekcha stemming + stopword filtri bilan qayta yozilgan; ochiq qolgan: promo_free_kb/ICON_GIFT ko'chirishi, taklif/statistika natijasi, Najot Shifoxonasi kiritilishi aniq tasdiqlanmagan.
