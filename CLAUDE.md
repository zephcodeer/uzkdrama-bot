# UzKDrama Bot — loyiha xaritasi (Claude uchun)

Telegram bot `@uzkdrama_app`: o'zbekcha dublyaj koreys doramalari katalogi. Stack: Python 3.13, aiogram 3, aiosqlite, Telethon.
Repo: `zephcodeer/uzkdrama-bot` (private), hosting: Bot-Hosting.net, `/update` admin buyrug'i git `reset --hard` qiladi.

## Birinchi navbatda
- Kod haqida savol bo'lsa, avval `graphify-out/GRAPH_REPORT.md` va `graphify query "<savol>"` ishlat (`E:/OpenCode/bin/graphify.exe`).
- Loyiha tarixi (oldingi AI — Antigravity/Gemini bilan 2026-10-25..12-02 ishlar): `docs/history/antigravity_digest_0..4.md`.
  Qaror sabablari, xatolar jadvali va foydalanuvchi qoidalari o'sha yerda.

## Arxitektura
- `bot.py` (handlerlar, bitta `router`), `database.py` (SQLite + `FastSearchEngine`), `keyboards.py`, `emojis.py` (`ce()` premium emoji), `notifications.py`, `config.py` (`.env`).
- `doramas.db` — katalog, **git'da**. `userdata.db` — foydalanuvchi/VIP/views, **git'da emas** (`git reset --hard` o'chirmasligi uchun).
- `scripts/autopilot_donor_listener.py` — 89 donor kanaldan avtomatik qism qo'shadi; `catalog_sync.py` — bazani GitHub'ga `git push` bilan chiqaradi; `bot_failover_watchdog.py` — hosting tushsa lokal zaxira.
- `dorama.id` va `dorama.code` — ikki xil raqam (adashish bo'lgan).

## Foydalanuvchi qoidalari (tarixdan)
- Faqat o'zbek dublyaj; subtitr rad (`is_subtitle_release`). Qimor/1xbet reklamasi taqiq.
- Tugmalarda faqat custom emoji (`icon_custom_emoji_id`), reply keyboard yo'q. Dinamik matnni `html.escape` qil; formatlangan HTML captionni hech qachon kesma.
- Avval botga joylash (DB + push + `/update`), kanal e'loni faqat so'ralganda.
- Promo/broadcast avval faqat foydalanuvchining o'ziga ko'rsatiladi. `cb_admin_broadcast_promo` ataylab o'chirilgan.
- Dorama/poster ma'lumotini taxmin qilma. Push'dan keyin `/update` kerakligini eslat.
- Sirlar (token, `.env`, `*.session`, karta) hech qachon commit/chatga chiqmasin.
- Murakkab Python'ni `scripts/*.py` ga yoz (PowerShell `python -c` qo'shtirnoqni buzadi). `bot.py` da `\r\n` va UTF-8 ga e'tibor.

## Ma'lum ochiq masalalar
Digest_4 oxiridagi "Yarim qolgan ishlar" ga qara: hosting eski kodda bo'lishi mumkin (`/update` yuborilmagan), `temp_cmd.session` chiqib ketgan.
