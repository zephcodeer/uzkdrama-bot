import logging
import config
logger = logging.getLogger(__name__)
import os
import difflib
import re
import asyncio
import time
from functools import lru_cache
from collections import defaultdict

import aiosqlite

from config import DB_PATH, USER_DB_PATH


_BACKGROUND_TASKS = set()


def _create_logged_task(coro):
    """Create a background task, retain a strong reference, and log any unhandled exception."""
    task = asyncio.create_task(coro)
    _BACKGROUND_TASKS.add(task)

    def _on_done(t):
        _BACKGROUND_TASKS.discard(t)
        try:
            exc = t.exception()
            if exc:
                logger.error(f"Background task failed: {exc}")
        except asyncio.CancelledError:
            pass
        except Exception as err:
            logger.error(f"Background task check failed: {err}")

    task.add_done_callback(_on_done)
    return task





def slugify(text: str) -> str:

    text = text.lower().strip()

    text = re.sub(r"[^\w\s-]", "", text)

    text = re.sub(r"[\s_-]+", "-", text)

    return text.strip("-")





async def apply_sqlite_pragmas(db: aiosqlite.Connection):
    """RAM va diskni maksimal darajada tejash uchun SQLite sozlamalari."""
    await db.execute("PRAGMA cache_size = -2000;")
    await db.execute("PRAGMA temp_store = MEMORY;")
    await db.execute("PRAGMA mmap_size = 0;")
    await db.execute("PRAGMA wal_autocheckpoint = 100;")
    await db.execute("PRAGMA busy_timeout = 30000;")


async def optimize_db():
    """RAM va diskni bo'shatish uchun SQLite bazalarini optimizatsiya qiladi."""
    for path in [DB_PATH, USER_DB_PATH]:
        try:
            async with aiosqlite.connect(path) as db:
                await db.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                await db.execute("PRAGMA optimize;")
        except Exception:
            pass


async def init_db():
    """Baza tuzilmasini yaratish va yangilash (WAL rejimida)."""
    # 1. Kontent bazasi (doramas.db - Kinolar va Qismlar katalogi)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON;")
        await db.execute("PRAGMA journal_mode = WAL;")
        await db.execute("PRAGMA synchronous = NORMAL;"); await apply_sqlite_pragmas(db)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS doramas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code INTEGER UNIQUE,
                title TEXT NOT NULL,
                slug TEXT UNIQUE NOT NULL,
                genre TEXT DEFAULT 'Dorama',
                year INTEGER DEFAULT 2026,
                description TEXT DEFAULT '',
                poster_url TEXT DEFAULT '',
                total_episodes INTEGER DEFAULT 0,
                views INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                category TEXT DEFAULT 'korea',
                status TEXT DEFAULT 'Ongoing',
                country TEXT DEFAULT 'Janubiy Koreya',
                actors TEXT DEFAULT ''
            );
        """)
        try:
            await db.execute("ALTER TABLE doramas ADD COLUMN code INTEGER;")
            await db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_doramas_code ON doramas(code);")
        except Exception:
            pass

        for col_sql in [
            "ALTER TABLE doramas ADD COLUMN category TEXT DEFAULT 'korea';",
            "ALTER TABLE doramas ADD COLUMN status TEXT DEFAULT 'Ongoing';",
            "ALTER TABLE doramas ADD COLUMN country TEXT DEFAULT 'Janubiy Koreya';",
            "ALTER TABLE doramas ADD COLUMN actors TEXT DEFAULT '';",
            "ALTER TABLE doramas ADD COLUMN aliases TEXT DEFAULT '';",
            "ALTER TABLE doramas ADD COLUMN series_group TEXT DEFAULT '';",
        ]:
            try:
                await db.execute(col_sql)
            except Exception:
                pass

        await db.execute("""
            CREATE TABLE IF NOT EXISTS episodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dorama_id INTEGER NOT NULL REFERENCES doramas(id) ON DELETE CASCADE,
                episode_number INTEGER NOT NULL,
                channel_message_id INTEGER NOT NULL,
                file_id TEXT DEFAULT '',
                file_size INTEGER DEFAULT 0,
                quality TEXT DEFAULT '1080p',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(dorama_id, episode_number)
            );
        """)
        await db.commit()

    # 2. Foydalanuvchilar va VIP bazasi (userdata.db - GIT PULL VA RESTARTLARDAN 100% HIMOYALANGAN)
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await udb.execute("PRAGMA foreign_keys = ON;")
        await udb.execute("PRAGMA journal_mode = WAL;")
        await udb.execute("PRAGMA synchronous = NORMAL;"); await apply_sqlite_pragmas(udb)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER UNIQUE NOT NULL,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                is_premium INTEGER DEFAULT 0,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                referrals_count INTEGER DEFAULT 0,
                invited_by INTEGER DEFAULT NULL,
                is_vip INTEGER DEFAULT 0,
                vip_until TIMESTAMP DEFAULT NULL,
                last_active_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        try:
            await udb.execute("ALTER TABLE users ADD COLUMN last_active_at TIMESTAMP;")
        except Exception:
            pass
        try:
            await udb.execute("UPDATE users SET last_active_at = COALESCE(joined_at, CURRENT_TIMESTAMP) WHERE last_active_at IS NULL;")
            await udb.execute("CREATE INDEX IF NOT EXISTS idx_users_last_active ON users(last_active_at);")
            await udb.execute("CREATE INDEX IF NOT EXISTS idx_users_joined_at ON users(joined_at);")
        except Exception:
            pass

        await udb.execute("""
            CREATE TABLE IF NOT EXISTS bookmarks (
                user_id INTEGER NOT NULL,
                dorama_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(user_id, dorama_id)
            );
        """)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS user_history (
                user_id INTEGER NOT NULL,
                dorama_id INTEGER NOT NULL,
                last_episode INTEGER NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(user_id, dorama_id)
            );
        """)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS dorama_subscribers (
                user_id INTEGER NOT NULL,
                dorama_id INTEGER NOT NULL,
                subscribed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(user_id, dorama_id)
            );
        """)
        await udb.execute("CREATE INDEX IF NOT EXISTS idx_dorama_subscribers_dorama_id ON dorama_subscribers(dorama_id);")
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS vip_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                plan TEXT NOT NULL,
                amount INTEGER NOT NULL,
                receipt_file_id TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS pending_receipts (
                user_id INTEGER PRIMARY KEY, plan TEXT NOT NULL
            );
        """)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS system_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS dorama_suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                suggestion TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                admin_response TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS dorama_feedbacks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dorama_id INTEGER NOT NULL,
                dorama_code INTEGER,
                dorama_title TEXT,
                user_id INTEGER NOT NULL,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                feedback_text TEXT NOT NULL,
                status TEXT DEFAULT 'unread',
                admin_response TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        await udb.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('promo_free_override', 'auto');")
        await udb.execute("INSERT OR IGNORE INTO system_settings (key, value) VALUES ('min_users_for_vip', '100');")
        for col_sql in [
            "ALTER TABLE users ADD COLUMN referrals_count INTEGER DEFAULT 0;",
            "ALTER TABLE users ADD COLUMN invited_by INTEGER DEFAULT NULL;",
            "ALTER TABLE users ADD COLUMN is_vip INTEGER DEFAULT 0;",
            "ALTER TABLE users ADD COLUMN vip_until TIMESTAMP DEFAULT NULL;",
        ]:
            try:
                await udb.execute(col_sql)
            except Exception:
                pass

        # Doimiy ko'rishlar (views) va debounce jadvallari (userdata.db - Git Reset'dan 100% himoyalangan)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS dorama_views (
                dorama_id INTEGER PRIMARY KEY,
                views INTEGER DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS dorama_view_debounce (
                user_id INTEGER NOT NULL,
                dorama_id INTEGER NOT NULL,
                last_viewed_at INTEGER NOT NULL,
                PRIMARY KEY(user_id, dorama_id)
            );
        """)
        await udb.execute("CREATE INDEX IF NOT EXISTS idx_view_debounce_user_dorama ON dorama_view_debounce(user_id, dorama_id);")
        await udb.commit()

    # 3. Avtomatik Zaxira ko'chirish: doramas.db dagi foydalanuvchilarni userdata.db ga xavfsiz ko'chirish
    try:
        async with aiosqlite.connect(DB_PATH) as db, aiosqlite.connect(USER_DB_PATH) as udb:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'") as cur:
                if await cur.fetchone():
                    async with db.execute("SELECT tg_id, username, first_name, is_premium, joined_at, referrals_count, invited_by, is_vip, vip_until FROM users") as ucur:
                        rows = await ucur.fetchall()
                        for r in rows:
                            await udb.execute("""
                                INSERT INTO users (tg_id, username, first_name, is_premium, joined_at, referrals_count, invited_by, is_vip, vip_until)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                                ON CONFLICT(tg_id) DO NOTHING
                            """, tuple(r))
                    await udb.commit()
    except Exception:
        pass

    # 4. Doimiy ko'rishlar (views) zaxirasi va sinxronizatsiyasi: doramas.db <-> userdata.db
    try:
        async with aiosqlite.connect(DB_PATH) as db, aiosqlite.connect(USER_DB_PATH) as udb:
            await apply_sqlite_pragmas(db)
            await apply_sqlite_pragmas(udb)
            # Initial seed: doramas.db dagi mavjud ko'rishlarni userdata.db ga ko'chirish
            async with db.execute("SELECT id, views FROM doramas WHERE views > 0") as cur:
                d_rows = await cur.fetchall()
            if d_rows:
                await udb.executemany("""
                    INSERT INTO dorama_views (dorama_id, views) VALUES (?, ?)
                    ON CONFLICT(dorama_id) DO UPDATE SET views = MAX(views, excluded.views)
                """, d_rows)
                await udb.commit()
    except Exception as e:
        logger.warning("Views migration to userdata.db warning: %s", e)

    # Restore/sync persistent views from userdata.db to doramas.db
    await sync_views_to_doramas_db()


async def check_and_reward_qualified_referral(referee_id: int, bot=None):
    """
    Do'sti dorama ko'rganida referalni aktiv/tasdiqlangan deb hisoblaydi
    va agar taklif qiluvchi 5, 8, 10 ta referralga yetsa, avtomatik VIP beradi!
    """
    try:
        async with aiosqlite.connect(USER_DB_PATH) as db:
            await apply_sqlite_pragmas(db)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS promo_qualified_referrals (
                    referee_id INTEGER PRIMARY KEY,
                    inviter_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.commit()

            await db.execute("BEGIN IMMEDIATE")
            async with db.execute("SELECT referee_id FROM promo_qualified_referrals WHERE referee_id = ?", (referee_id,)) as cur:
                already_qualified = await cur.fetchone()
            if already_qualified:
                await db.rollback()
                return

            async with db.execute("SELECT invited_by FROM users WHERE tg_id = ?", (referee_id,)) as cur:
                row = await cur.fetchone()
            if not row or not row[0]:
                await db.rollback()
                return

            inviter_id = row[0]
            async with db.execute(
                "INSERT INTO promo_qualified_referrals (referee_id, inviter_id) VALUES (?, ?) ON CONFLICT(referee_id) DO NOTHING",
                (referee_id, inviter_id),
            ) as cur:
                if cur.rowcount == 0:
                    await db.rollback()
                    return
            await db.commit()

            async with db.execute("SELECT COUNT(*) FROM promo_qualified_referrals WHERE inviter_id = ?", (inviter_id,)) as cur:
                count_row = await cur.fetchone()
                qualified_count = count_row[0] if count_row else 0

        # Reward tiers check
        reward_days = 0
        tier_label = ""
        if qualified_count == 5:
            reward_days = 30
            tier_label = "1 oylik"
        elif qualified_count == 8:
            reward_days = 60
            tier_label = "2 oylik"
        elif qualified_count == 10:
            reward_days = 90
            tier_label = "3 oylik"

        if reward_days > 0:
            await grant_vip(inviter_id, days=reward_days)
            slots_str = await get_system_setting("promo_remaining_slots", "50")
            rem_slots = max(0, int(slots_str) - 1)
            await set_system_setting("promo_remaining_slots", str(rem_slots))
            win_str = await get_system_setting("promo_winners_count", "0")
            await set_system_setting("promo_winners_count", str(int(win_str) + 1))

            if bot:
                try:
                    await bot.send_message(
                        chat_id=inviter_id,
                        text=(
                            f"🎉 <b>TABRIKLAYMIZ! SIZ VIP OBUNA YUTIB OLDINGIZ!</b>\n\n"
                            f"👑 Siz taklif qilgan <b>{qualified_count} ta doʻstingiz</b> botda dorama tomosha qildi va faol aʼzoga aylandi!\n\n"
                            f"🎁 Sizga <b>{tier_label} VIP obuna</b> muvaffaqiyatli sovgʻa qilindi!\n"
                            f"Endi barcha doramalarni reklamasiz, qulflarsiz va 1080p Full HD sifatda tomosha qilishingiz mumkin."
                        ),
                        parse_mode="HTML"
                    )
                except Exception:
                    pass
    except Exception as e:
        logger.warning("check_and_reward_qualified_referral xatosi: %s", e)


# --- Tizim Sozlamalari va Bepul Aksiya Rejimi (System Settings & Promo Mode) ---

async def get_system_setting(key: str, default: str = "") -> str:
    """Tizim sozlamasini o'qish (userdata.db)."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        async with udb.execute("SELECT value FROM system_settings WHERE key = ?", (key,)) as cur:
            row = await cur.fetchone()
            return row[0] if row else default


async def set_system_setting(key: str, value: str):
    """Tizim sozlamasini yozish (userdata.db)."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await apply_sqlite_pragmas(udb)
        await udb.execute("""
            INSERT INTO system_settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """, (key, str(value)))
        await udb.commit()


async def is_promo_free_mode() -> bool:
    """
    Vaqtinchalik barcha qismlar bepul bo'lgan aksiya rejimi.
    Foydalanuvchilar soni 100 taga yetguncha (yoki admin majburiy yoqsa) faol bo'ladi.
    """
    override = await get_system_setting("promo_free_override", "auto")
    if override in ("1", "on"):
        return True
    if override in ("0", "off"):
        return False

    min_users_str = await get_system_setting("min_users_for_vip", "100")
    min_users = int(min_users_str) if min_users_str.isdigit() else 100

    async with aiosqlite.connect(USER_DB_PATH) as udb:
        async with udb.execute("SELECT COUNT(*) FROM users") as cur:
            row = await cur.fetchone()
            user_count = row[0] if row else 0

    return user_count < min_users


async def get_promo_status() -> dict:
    """Admin panel va xabarlar uchun promo rejim holati haqida to'liq ma'lumot."""
    override = await get_system_setting("promo_free_override", "auto")
    min_users_str = await get_system_setting("min_users_for_vip", "100")
    min_users = int(min_users_str) if min_users_str.isdigit() else 100

    async with aiosqlite.connect(USER_DB_PATH) as udb:
        async with udb.execute("SELECT COUNT(*) FROM users") as cur:
            row = await cur.fetchone()
            user_count = row[0] if row else 0

    is_active = (override in ("1", "on")) or (override == "auto" and user_count < min_users)
    return {
        "is_active": is_active,
        "override": override,
        "user_count": user_count,
        "min_users": min_users
    }


async def add_or_get_dorama(title: str, genre: str = "Dorama", year: int = 2026, description: str = "", poster_url: str = "") -> int:

    slug = slugify(title)

    async with aiosqlite.connect(DB_PATH) as db:

        await apply_sqlite_pragmas(db)

        async with db.execute("SELECT id FROM doramas WHERE slug = ?", (slug,)) as cursor:

            row = await cursor.fetchone()

            if row:

                return row[0]



        async with db.execute(

            """INSERT INTO doramas (title, slug, genre, year, description, poster_url)

               VALUES (?, ?, ?, ?, ?, ?)""",

            (title, slug, genre, year, description, poster_url)

        ) as cursor:

            dorama_id = cursor.lastrowid

            # Avtomat kod berish (masalan: 101, 102...)

            code = 100 + dorama_id

            await db.execute("UPDATE doramas SET code = ? WHERE id = ?", (code, dorama_id))

            await db.commit()

            invalidate_search_cache()
            return dorama_id





async def check_channel_message_collision(channel_message_id: int, dorama_id: int):
    """Tekshiradi: agar channel_message_id boshqa dramaga allaqachon biriktirilgan bo'lsa, o'sha dorama va qism ma'lumotlarini qaytaradi."""
    if not channel_message_id or channel_message_id <= 0:
        return None
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT e.dorama_id, e.episode_number, d.code, d.title
               FROM episodes e
               JOIN doramas d ON e.dorama_id = d.id
               WHERE e.channel_message_id = ? AND e.dorama_id != ?
               LIMIT 1""",
            (channel_message_id, dorama_id)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def add_episode(dorama_id: int, episode_number: int, channel_message_id: int, file_id: str = "", file_size: int = 0, quality: str = "720p", allow_cross_collision: bool = False):
    if not allow_cross_collision and channel_message_id and channel_message_id > 0:
        collision = await check_channel_message_collision(channel_message_id, dorama_id)
        if collision:
            err_msg = (
                f"KROSS-TO'QNASHUV TAQIQLANDI: storage_message_id={channel_message_id} "
                f"allaqachon boshqa dorama [{collision['code']}] '{collision['title']}' "
                f"ning {collision['episode_number']}-qismiga biriktirilgan! "
                f"Dorama ID={dorama_id} ga noto'g'ri bog'lanish oldi olindi."
            )
            logger.error(err_msg)
            raise ValueError(err_msg)


    async with aiosqlite.connect(DB_PATH) as db:

        await apply_sqlite_pragmas(db)

        await db.execute(

            """INSERT INTO episodes (dorama_id, episode_number, channel_message_id, file_id, file_size, quality)

               VALUES (?, ?, ?, ?, ?, ?)

               ON CONFLICT(dorama_id, episode_number) DO UPDATE SET

               channel_message_id = excluded.channel_message_id,

               file_id = excluded.file_id,

               file_size = excluded.file_size,

               quality = excluded.quality""",

            (dorama_id, episode_number, channel_message_id, file_id, file_size, quality)

        )

        await db.execute(

            """UPDATE doramas SET
                total_episodes = MAX(COALESCE(total_episodes, 0), (SELECT COUNT(*) FROM episodes WHERE dorama_id = ?)),
                status = CASE
                    WHEN COALESCE(total_episodes, 0) > 0 AND (SELECT COUNT(*) FROM episodes WHERE dorama_id = ?) >= total_episodes
                    THEN 'Completed'
                    ELSE status
                END
               WHERE id = ?""",

            (dorama_id, dorama_id, dorama_id)

        )

        await db.commit()

        invalidate_search_cache()
        try:
            from notifications import notify_subscribers_async
            _create_logged_task(notify_subscribers_async(dorama_id, [episode_number], quality))
        except Exception as exc:
            logger.debug(f"Could not schedule subscriber notification: {exc}")





async def get_dorama_by_id(dorama_id: int):

    async with aiosqlite.connect(DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("SELECT * FROM doramas WHERE id = ?", (dorama_id,)) as cursor:

            row = await cursor.fetchone()

            return dict(row) if row else None





async def get_dorama_by_code(code: int):

    async with aiosqlite.connect(DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("SELECT * FROM doramas WHERE code = ?", (code,)) as cursor:

            row = await cursor.fetchone()

            return dict(row) if row else None





async def get_dorama_by_slug(slug: str):

    async with aiosqlite.connect(DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("SELECT * FROM doramas WHERE slug = ?", (slug,)) as cursor:

            row = await cursor.fetchone()

            return dict(row) if row else None





async def get_episodes(dorama_id: int):

    async with aiosqlite.connect(DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute(

            "SELECT * FROM episodes WHERE dorama_id = ? ORDER BY episode_number ASC",

            (dorama_id,)

        ) as cursor:

            rows = await cursor.fetchall()

            return [dict(r) for r in rows]





async def get_episode(dorama_id: int, ep_num: int):

    async with aiosqlite.connect(DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute(

            "SELECT * FROM episodes WHERE dorama_id = ? AND episode_number = ?",

            (dorama_id, ep_num)

        ) as cursor:

            row = await cursor.fetchone()

            return dict(row) if row else None





COMMON_STOPWORDS = {
    "mening", "sening", "uning", "bizning", "sizning", "ularning",
    "va", "bu", "o'sha", "shu", "u", "bilan", "uchun", "ham", "eng",
    "fasl", "qism", "serial", "film", "kino",
    "ta", "dona", "nafar",
    "the", "a", "an", "of", "and", "in", "to", "my", "your", "season", "part"
}

UZBEK_NUM_WORDS = {
    # Compounds (tens + units)
    "on bir": "11", "on ikki": "12", "on uch": "13", "on tort": "14", "on besh": "15",
    "on olti": "16", "on yetti": "17", "on sakkiz": "18", "on toqqiz": "19",
    "yigirma bir": "21", "yigirma ikki": "22", "yigirma uch": "23", "yigirma tort": "24",
    "yigirma besh": "25", "yigirma olti": "26", "yigirma yetti": "27", "yigirma sakkiz": "28", "yigirma toqqiz": "29",
    "ottiz bir": "31", "ottiz ikki": "32", "ottiz uch": "33",

    # Ordinals
    "birinchi": "1", "ikkinchi": "2", "uchinchi": "3", "tortinchi": "4", "beshinchi": "5",
    "oltinchi": "6", "yettinchi": "7", "sakkizinchi": "8", "toqqizinchi": "9", "oninchi": "10",
    "on birinchi": "11", "on ikkinchi": "12", "yigirmanchi": "20", "yigirma birinchi": "21",
    "sakkizlik": "8", "toqqizlik": "9",

    # Standalone tens
    "on": "10", "yigirma": "20", "ottiz": "30", "qirq": "40", "ellik": "50",
    "oltmish": "60", "yetmish": "70", "sakson": "80", "toqson": "90", "yuz": "100",

    # Standalone units
    "bir": "1", "ikki": "2", "uch": "3", "tort": "4", "besh": "5",
    "olti": "6", "yetti": "7", "sakkiz": "8", "toqqiz": "9", "nol": "0"
}

DIGITS_TO_UZBEK = {
    "0": "nol", "1": "bir", "2": "ikki", "3": "uch", "4": "tort", "5": "besh",
    "6": "olti", "7": "yetti", "8": "sakkiz", "9": "toqqiz", "10": "on",
    "11": "on bir", "12": "on ikki", "13": "on uch", "14": "on tort", "15": "on besh",
    "16": "on olti", "17": "on yetti", "18": "on sakkiz", "19": "on toqqiz",
    "20": "yigirma", "21": "yigirma bir", "22": "yigirma ikki", "23": "yigirma uch",
    "24": "yigirma tort", "25": "yigirma besh", "30": "ottiz", "40": "qirq",
    "50": "ellik", "100": "yuz"
}

UZBEK_SUFFIXES = [
    "ligimning", "ligimizga", "ligimizda", "ligimizdan", "ligimizni", "ligimiz",
    "ligingizga", "ligingizda", "ligingizdan", "ligingizni", "ligingiz",
    "liklarining", "liklariga", "liklarida", "liklaridan", "liklarini", "liklar",
    "ligimga", "ligimda", "ligimdan", "ligimni", "ligim",
    "ligingga", "ligingda", "ligingdan", "ligingni", "liging",
    "ligiga", "ligida", "ligidan", "ligini", "ligining", "ligisi", "ligi", "lig",
    "likka", "likda", "likdan", "likni", "likning", "lik",
    "larning", "lariga", "larida", "lardan", "larini", "larim", "laring", "larimiz", "laringiz",
    "imizga", "imizda", "imizdan", "imizni", "ingizga", "ingizda", "ingizdan", "ingizni",
    "dagi", "dagilar", "dek", "day",
    "ning", "dan", "lar", "cha",
    "imga", "imda", "imdan", "imni", "im", "igim",
    "ingga", "ingda", "ingdan", "ingni", "ing",
    "iga", "ida", "idan", "ini", "isi", "imiz", "ingiz", "si", "ma",
    "ga", "ka", "qa", "da", "ni", "i"
]

UZBEK_SUFFIXES_SORTED = tuple(sorted(UZBEK_SUFFIXES, key=len, reverse=True))
UZBEK_NUM_PATTERNS = tuple([
    (re.compile(r"\b" + re.escape(phrase) + r"\b"), digit)
    for phrase, digit in sorted(UZBEK_NUM_WORDS.items(), key=lambda x: len(x[0]), reverse=True)
])

@lru_cache(maxsize=8192)
def stem_uzbek_token(w: str) -> str:
    w = w.lower().strip()
    w = re.sub(r"[ʻʼ'\`’‘]", "", w)
    for sfx in UZBEK_SUFFIXES_SORTED:
        if w.endswith(sfx) and len(w) - len(sfx) >= 3:
            w = w[:-len(sfx)]
            break
    if len(w) >= 4 and w[-1] == w[-2]:
        w = w[:-1]
    return w

@lru_cache(maxsize=4096)
def normalize_search_text(text: str) -> str:
    """Apostroflar, maxsus belgilar va o'zbek son so'zlarini raqamlarga keltirish."""
    if not text:
        return ""
    t = re.sub(r"['`‘’ʻʼ]", "", text.lower())
    t = re.sub(r"[\-_/()[\].,:;!?+]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()

    # O'zbek son so'zlarini raqamlar bilan normallashtirish (on ikki -> 12, to'qqiz -> 9)
    for pat, digit in UZBEK_NUM_PATTERNS:
        t = pat.sub(digit, t)
    return re.sub(r"\s+", " ", t).strip()

def expand_digits_to_uzbek_words(text: str) -> str:
    """Raqamlarni o'zbekcha so'z ko'rinishiga kengaytirish (masalan: 12 -> on ikki)."""
    words = []
    for match in re.finditer(r"\b\d+\b", text or ""):
        num_str = match.group(0)
        if num_str in DIGITS_TO_UZBEK:
            words.append(DIGITS_TO_UZBEK[num_str])
    return " ".join(words)

def get_search_tokens(text: str) -> list[str]:
    norm = normalize_search_text(text)
    return [w for w in norm.split() if len(w) >= 2]

@lru_cache(maxsize=16384)
def match_token(qt: str, tt: str) -> float:
    if qt == tt:
        return 1.0

    # 1. x / h o'zaro almashinishi (rux <-> ruh, baxt <-> baht, muxabbat <-> muhabbat)
    qt_h = qt.replace('x', 'h')
    tt_h = tt.replace('x', 'h')
    if qt_h == tt_h:
        return 0.98

    qs = stem_uzbek_token(qt)
    ts = stem_uzbek_token(tt)
    if qs == ts:
        return 0.95
    if qs.replace('x', 'h') == ts.replace('x', 'h'):
        return 0.95

    # 2. Qisqartma yoki boshlanish mosligi (ru -> ruh, yov -> yovuz)
    lq, lt = len(qt), len(tt)
    if lq >= 2 and lt >= 2 and tt.startswith(qt):
        if lq / lt >= 0.5:
            return 0.85
    lqs, lts = len(qs), len(ts)
    if lqs >= 3 and lts >= 3 and ts.startswith(qs):
        return 0.90

    # 3. Fuzzy mosligi (difflib) - faqat 4 va undan ortiq harfli so'zlar uchun
    if lq >= 4 and lt >= 4:
        if qt_h[:4] == tt_h[:4]:
            r = difflib.SequenceMatcher(None, qt_h, tt_h).ratio()
            if r >= 0.65:
                return 0.85
        if abs(lq - lt) <= 2:
            r = difflib.SequenceMatcher(None, qt_h, tt_h).ratio()
            if r >= 0.75:
                return r * 0.90

    return 0.0

class FastSearchEngine:
    def __init__(self):
        self.items = []
        self.code_map = {}
        self.code_prefixes = defaultdict(set)
        self.query_cache = {}
        self.last_built = 0.0
        self._lock = asyncio.Lock()

    async def ensure_index(self):
        now = time.time()
        if self.items and (now - self.last_built < 300):
            return
        async with self._lock:
            if self.items and (time.time() - self.last_built < 300):
                return
            await self._build()

    async def _build(self):
        async with aiosqlite.connect(DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT id, code, title, slug, genre, year, poster_url, total_episodes, views, status, country, actors, aliases
                FROM doramas
            """) as cur:
                rows = [dict(r) for r in await cur.fetchall()]

        new_items = []
        new_code_map = {}
        new_code_prefixes = defaultdict(set)

        for idx, d in enumerate(rows):
            title = d.get("title") or ""
            aliases = d.get("aliases") or ""
            num_expanded = expand_digits_to_uzbek_words(f"{title} {aliases}")
            full_title_text = f"{title} {aliases} {num_expanded}".strip()
            t_clean = normalize_search_text(full_title_text)
            t_clean_h = t_clean.replace("x", "h")
            t_tokens = tuple(t_clean.split())
            genre_clean = normalize_search_text(d.get("genre") or "")
            code_str = str(d.get("code") or "")

            if code_str:
                new_code_map[code_str] = idx
                for l in range(1, len(code_str) + 1):
                    new_code_prefixes[code_str[:l]].add(idx)

            new_items.append({
                "idx": idx,
                "d": d,
                "code_str": code_str,
                "t_clean": t_clean,
                "t_clean_padded": f" {t_clean} ",
                "t_clean_h": t_clean_h,
                "t_clean_h_padded": f" {t_clean_h} ",
                "t_tokens": t_tokens,
                "genre_clean": genre_clean,
                "views": d.get("views", 0)
            })

        self.items = new_items
        self.code_map = new_code_map
        self.code_prefixes = new_code_prefixes
        self.query_cache.clear()
        self.last_built = time.time()

    def invalidate(self):
        self.last_built = 0.0
        self.query_cache.clear()

    async def search(self, query: str, limit: int = 10, offset: int = 0):
        q = (query or "").strip()
        if not q:
            return []
        if len(q) < 2 and not q.isdigit():
            return []

        await self.ensure_index()

        q_norm = normalize_search_text(q)
        cache_key = (q_norm, limit, offset)
        if cache_key in self.query_cache:
            return self.query_cache[cache_key]

        raw_tokens = tuple(q_norm.split())
        informative_tokens = tuple(w for w in raw_tokens if w not in COMMON_STOPWORDS)
        q_norm_h = q_norm.replace("x", "h")
        q_norm_padded = f" {q_norm} "
        q_norm_h_padded = f" {q_norm_h} "

        # 1-harfli tezkor qidiruv (Telegram Inline uchun maxsus)
        if len(q_norm) == 1 and not q_norm.isdigit():
            scored_doramas = []
            for item in self.items:
                if item["t_clean"].startswith(q_norm) or item["t_clean_h"].startswith(q_norm):
                    scored_doramas.append((item["views"], item["d"]))
            scored_doramas.sort(key=lambda x: x[0], reverse=True)
            res = [it[1] for it in scored_doramas][offset:offset + limit]
            self.query_cache[cache_key] = res
            return res

        target_items = self.items

        scored_doramas = []
        for item in target_items:
            code_str = item["code_str"]
            t_clean = item["t_clean"]
            t_clean_padded = item["t_clean_padded"]
            t_clean_h_padded = item["t_clean_h_padded"]
            score = 0.0

            # 1. To'liq kino kodi mosligi
            if q_norm == code_str:
                score = 100.0
            elif q_norm.isdigit() and code_str.startswith(q_norm):
                score = 85.0 + (len(q_norm) / len(code_str)) * 10.0
            # 2. To'liq nom mosligi
            elif q_norm == t_clean:
                score = 98.0
            # 3. Nom aynan so'rov bilan boshlansa (Prefix)
            elif t_clean.startswith(q_norm):
                score = 96.0
            # 4. Aniq ibora substring sifatida uchrasa (4+ harfli yoki butun so'z mosligi)
            elif len(q_norm) >= 4 and q_norm in t_clean:
                score = 90.0
            elif q_norm_padded in t_clean_padded:
                score = 92.0
            elif q_norm_h_padded in t_clean_h_padded:
                score = 91.0
            else:
                # 5. Tokenlar bo'yicha intellektual vaznli qidiruv
                if raw_tokens and item["t_tokens"]:
                    total_token_score = 0.0
                    matched_informative = 0
                    matched_count = 0
                    t_toks = item["t_tokens"]

                    for qt in raw_tokens:
                        is_stop = qt in COMMON_STOPWORDS
                        best_match = 0.0
                        for tt in t_toks:
                            m = match_token(qt, tt)
                            if m > best_match:
                                best_match = m
                        if best_match > 0:
                            matched_count += 1
                            weight = 0.3 if is_stop else 1.0
                            total_token_score += best_match * weight
                            if not is_stop and best_match >= 0.65:
                                matched_informative += 1

                    if len(informative_tokens) <= 2:
                        min_req_informative = len(informative_tokens)
                    else:
                        min_req_informative = max(2, int(len(informative_tokens) * 0.67 + 0.5))

                    if informative_tokens and matched_informative < min_req_informative:
                        score = 0.0
                    elif not informative_tokens and matched_count == 0:
                        score = 0.0
                    else:
                        max_possible_weight = sum(0.3 if w in COMMON_STOPWORDS else 1.0 for w in raw_tokens)
                        ratio = total_token_score / max_possible_weight if max_possible_weight > 0 else 0
                        if matched_count == len(raw_tokens):
                            score = 80.0 + (ratio * 12.0)
                        elif ratio >= 0.5:
                            score = 45.0 + (ratio * 25.0)

            # 6. Agar sarlavhadan topilmasa, janr bo'yicha ehtiyotkor fallback
            if score == 0.0 and item["genre_clean"] and q_norm in item["genre_clean"]:
                score = 35.0

            if score > 0:
                scored_doramas.append((score, item["views"], item["d"]))

        # Ball va ko'rishlar soni bo'yicha saralash
        scored_doramas.sort(key=lambda x: (x[0], x[1]), reverse=True)

        # Yuqori aniqlikdagi natija (score >= 80) mavjud bo'lsa, chala/zaif past balli natijalarni (noise) tozalash
        if scored_doramas and scored_doramas[0][0] >= 80.0:
            best_score = scored_doramas[0][0]
            scored_doramas = [item for item in scored_doramas if item[0] >= max(50.0, best_score * 0.75)]

        res = [item[2] for item in scored_doramas][offset:offset + limit]
        if len(self.query_cache) > 1000:
            self.query_cache.clear()
        self.query_cache[cache_key] = res
        return res

_SEARCH_ENGINE = FastSearchEngine()

def invalidate_search_cache():
    """Tizimda yangi dorama qo'shilganda yoki yangilanganda qidiruv keshini tozalash."""
    global _SEARCH_ENGINE
    if _SEARCH_ENGINE:
        _SEARCH_ENGINE.invalidate()

async def search_doramas(query: str, limit: int = 10, offset: int = 0):
    """
    Intellektual Semantik va Morfologik Yuqori Tezlikdagi In-Memory Qidiruv:
    1. O'zbek tili morfemik ildizini aniqlash (-lik, -ligim, -lar, -dagi).
    2. Stop-so'zlarni ('mening', 'sening', 'bir', 'va') ajratib, faqat ular bo'yicha ifloslanishni to'sish.
    3. Ko'p so'zli so'rovlarda barcha so'zlarga mos kelgan kino darhol #1 o'ringa chiqadi.
    4. Yil, kod, inglizcha va o'zbekcha nomlar bo'yicha mukammal reytinglash.
    5. In-Memory kesh va pre-normalized tokenlar orqali sub-millisekund (<1ms) tezlik.
    """
    return await _SEARCH_ENGINE.search(query, limit, offset)

async def get_latest_doramas(limit: int = 10, offset: int = 0):

    async with aiosqlite.connect(DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute(

            """SELECT * FROM doramas 

               WHERE total_episodes > 0

               ORDER BY id DESC LIMIT ? OFFSET ?""",

            (limit, offset)

        ) as cursor:

            rows = await cursor.fetchall()

            return [dict(r) for r in rows]







async def get_ongoing_doramas():

    """Hozirda davom etayotgan (Ongoing) barcha seriallar va ularning yuklangan qismlari soni."""

    async with aiosqlite.connect(DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""

            SELECT d.id, d.code, d.title, d.total_episodes, d.status, d.poster_url,

                   COUNT(e.id) as uploaded_episodes

            FROM doramas d

            LEFT JOIN episodes e ON d.id = e.dorama_id

            WHERE d.status = 'Ongoing' OR LOWER(d.status) LIKE '%ongo%'

            GROUP BY d.id

            ORDER BY d.code ASC

        """) as cursor:

            rows = await cursor.fetchall()

            return [dict(r) for r in rows]



async def get_top_doramas(limit: int = 10, offset: int = 0):

    async with aiosqlite.connect(DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute(

            """SELECT * FROM doramas 

               ORDER BY views DESC, id DESC LIMIT ? OFFSET ?""",

            (limit, offset)

        ) as cursor:

            rows = await cursor.fetchall()

            return [dict(r) for r in rows]





VIEW_DEBOUNCE_SECONDS = 3600  # 1 hour debounce window per user per dorama
_view_debounce_cache: dict[tuple[int, int], float] = {}

def reset_views_debounce():
    """Keshdagi debounce ma'lumotlarini tozalaydi (testlar uchun)."""
    global _view_debounce_cache
    _view_debounce_cache.clear()


async def sync_views_to_doramas_db():
    """
    Jonli ko'rishlar (views) sonini userdata.db dan doramas.db ga sinxronlashtiradi.
    Bot ishga tushganda, git pull/reset dan keyin va davriy ravishda chaqiriladi.
    Shu orqali Git reset jonli ko'rishlarni aslo yo'qqa chiqara olmaydi.
    """
    try:
        views_map = {}
        async with aiosqlite.connect(USER_DB_PATH) as udb:
            await apply_sqlite_pragmas(udb)
            async with udb.execute("SELECT dorama_id, views FROM dorama_views WHERE views > 0") as cur:
                rows = await cur.fetchall()
                views_map = {r[0]: r[1] for r in rows}

        if views_map:
            async with aiosqlite.connect(DB_PATH) as db:
                await apply_sqlite_pragmas(db)
                await db.executemany(
                    "UPDATE doramas SET views = MAX(COALESCE(views, 0), ?) WHERE id = ?",
                    [(v, d_id) for d_id, v in views_map.items()]
                )
                await db.commit()
            logger.info("Successfully synced %d dorama views from userdata.db to doramas.db", len(views_map))
    except Exception as e:
        logger.warning("Error syncing views to doramas.db: %s", e)


def sync_views_to_doramas_db_sync():
    """
    Sinxron versiya: execute_git_update() ichida 'git reset --hard' dan keyin darhol chaqiriladi.
    """
    import sqlite3
    try:
        views_map = {}
        udb = sqlite3.connect(USER_DB_PATH, timeout=30.0)
        try:
            cur = udb.execute("SELECT dorama_id, views FROM dorama_views WHERE views > 0")
            views_map = {r[0]: r[1] for r in cur.fetchall()}
        finally:
            udb.close()

        if views_map:
            db = sqlite3.connect(DB_PATH, timeout=30.0)
            try:
                db.executemany(
                    "UPDATE doramas SET views = MAX(COALESCE(views, 0), ?) WHERE id = ?",
                    [(v, d_id) for d_id, v in views_map.items()]
                )
                db.commit()
            finally:
                db.close()
            logger.info("[GIT-UPDATE] Restored %d dorama views into doramas.db from userdata.db", len(views_map))
    except Exception as e:
        logger.warning("[GIT-UPDATE] Failed to sync views to doramas.db synchronously: %s", e)


async def get_dorama_views(dorama_id: int) -> int:
    """Doramaga tegishli haqiqiy ko'rishlar sonini beradi (userdata.db yoki doramas.db)."""
    try:
        async with aiosqlite.connect(USER_DB_PATH) as udb:
            await apply_sqlite_pragmas(udb)
            async with udb.execute("SELECT views FROM dorama_views WHERE dorama_id = ?", (dorama_id,)) as cur:
                row = await cur.fetchone()
                if row and row[0] is not None:
                    return int(row[0])
    except Exception:
        pass

    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await apply_sqlite_pragmas(db)
            async with db.execute("SELECT views FROM doramas WHERE id = ?", (dorama_id,)) as cur:
                row = await cur.fetchone()
                if row and row[0] is not None:
                    return int(row[0])
    except Exception:
        pass
    return 0


async def increment_views(dorama_id: int, user_id: int | None = None) -> bool:
    """
    Dorama ko'rishlar sonini xavfsiz va aqlli oshirish:
    1. Debouncing: Agar user_id berilgan bo'lsa, xotira va userdata.db orqali tekshiriladi.
       Bitta foydalanuvchi 1 soat ichida bir doramani qayta-qayta bossa, ko'rishlar sun'iy oshirilmaydi.
    2. Zaxira va Bardoshlilik: Ko'rishlar GIT tegmaydigan 'userdata.db' ga yoziladi va 'doramas.db' bilan sinxronlashadi.
    3. SQLite Locks himoyasi: Pragmas va timeout qo'llaniladi, bot qotib qolmaydi.
    Qaytaradi: True (ko'rish hisoblandi), False (debounced / e'tiborsiz qoldirildi).
    """
    global _view_debounce_cache
    now = time.time()

    # 1. Tezkor in-memory debounce tekshiruvi (<0.01ms)
    if user_id:
        last_seen = _view_debounce_cache.get((user_id, dorama_id))
        if last_seen and (now - last_seen) < VIEW_DEBOUNCE_SECONDS:
            return False

        # Xotirani tozalab turish (20 000 tadan oshganda)
        if len(_view_debounce_cache) > 20000:
            cutoff = now - VIEW_DEBOUNCE_SECONDS
            _view_debounce_cache = {k: v for k, v in _view_debounce_cache.items() if v >= cutoff}

    try:
        # 2. Doimiy userdata.db orqali debounce va ko'rishni saqlash
        async with aiosqlite.connect(USER_DB_PATH) as udb:
            await apply_sqlite_pragmas(udb)
            if user_id:
                async with udb.execute(
                    "SELECT last_viewed_at FROM dorama_view_debounce WHERE user_id = ? AND dorama_id = ?",
                    (user_id, dorama_id)
                ) as cur:
                    row = await cur.fetchone()
                    if row and (now - row[0]) < VIEW_DEBOUNCE_SECONDS:
                        _view_debounce_cache[(user_id, dorama_id)] = row[0]
                        return False

                # Foydalanuvchi debounce vaqtini yangilash
                await udb.execute("""
                    INSERT INTO dorama_view_debounce (user_id, dorama_id, last_viewed_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id, dorama_id) DO UPDATE SET last_viewed_at = excluded.last_viewed_at
                """, (user_id, dorama_id, int(now)))

            # Asosiy doimiy 'dorama_views' jadvalini yangilash
            await udb.execute("""
                INSERT INTO dorama_views (dorama_id, views, updated_at)
                VALUES (?, 1, CURRENT_TIMESTAMP)
                ON CONFLICT(dorama_id) DO UPDATE SET views = views + 1, updated_at = CURRENT_TIMESTAMP
            """, (dorama_id,))
            await udb.commit()

        if user_id:
            _view_debounce_cache[(user_id, dorama_id)] = now

        # 3. 'doramas.db' ga sinxronlashtirish (katalog qidiruvi va top list uchun)
        try:
            async with aiosqlite.connect(DB_PATH) as db:
                await apply_sqlite_pragmas(db)
                await db.execute("UPDATE doramas SET views = views + 1 WHERE id = ?", (dorama_id,))
                await db.commit()
        except Exception as e:
            logger.warning("doramas.db view increment lock/error (will be synced later): %s", e)

        # 4. _SEARCH_ENGINE keshidagi ko'rish sonini ham yangilab qo'yish
        try:
            if _SEARCH_ENGINE and hasattr(_SEARCH_ENGINE, "items"):
                for it in _SEARCH_ENGINE.items:
                    if it.get("d", {}).get("id") == dorama_id:
                        it["views"] = it.get("views", 0) + 1
                        it["d"]["views"] = it["views"]
                        break
        except Exception:
            pass

        return True

    except Exception as e:
        logger.exception("increment_views failed: %s", e)
        return False


async def get_random_dorama(exclude_id: int | None = None) -> dict | None:
    """Tavsiya uchun tasodifiy ommabop dorama tanlaydi (zarur bo'lsa joriysini istisno qiladi)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        exclude_sql = f" AND id != {int(exclude_id)}" if exclude_id else ""

        async with db.execute(f"""
            SELECT * FROM doramas 
            WHERE (total_episodes > 0 OR total_episodes IS NULL) AND poster_url != '' AND poster_url IS NOT NULL
            {exclude_sql}
            ORDER BY RANDOM() LIMIT 1
        """) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)

        async with db.execute(f"""
            SELECT * FROM doramas 
            {f'WHERE id != {int(exclude_id)}' if exclude_id else ''}
            ORDER BY RANDOM() LIMIT 1
        """) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None





async def register_user(tg_id: int, username: str, first_name: str, is_premium: bool, referrer_id: int = None) -> tuple[bool, int | None]:

    """

    Foydalanuvchini ro'yxatga oladi. Agar yangi bo'lsa va referral link bilan kirsa,

    taklif qilgan do'stiga referrals_count oshiradi.

    Qaytaradi: (is_new, rewarded_referrer_id)

    """

    async with aiosqlite.connect(USER_DB_PATH) as db:

        await apply_sqlite_pragmas(db)

        db.row_factory = aiosqlite.Row

        await db.execute("BEGIN IMMEDIATE")

        async with db.execute("SELECT id, tg_id FROM users WHERE tg_id = ?", (tg_id,)) as cursor:

            existing = await cursor.fetchone()

        if existing:

            await db.execute(

                """UPDATE users SET username = ?, first_name = ?, is_premium = ?, last_active_at = CURRENT_TIMESTAMP

                   WHERE tg_id = ?""",

                (username or "", first_name or "", 1 if is_premium else 0, tg_id)

            )

            await db.commit()

            return False, None

        # Yangi foydalanuvchi

        rewarded_ref = None

        if referrer_id and referrer_id != tg_id:

            async with db.execute("SELECT id FROM users WHERE tg_id = ?", (referrer_id,)) as cursor:

                ref_user = await cursor.fetchone()

            if ref_user:

                rewarded_ref = referrer_id

        async with db.execute(

            """INSERT INTO users (tg_id, username, first_name, is_premium, invited_by, last_active_at)

               VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)

               ON CONFLICT(tg_id) DO NOTHING""",

            (tg_id, username or "", first_name or "", 1 if is_premium else 0, rewarded_ref)

        ) as insert_cur:

            inserted = insert_cur.rowcount > 0

        if inserted and rewarded_ref:

            await db.execute("UPDATE users SET referrals_count = referrals_count + 1 WHERE tg_id = ?", (rewarded_ref,))

        await db.commit()

        return inserted, (rewarded_ref if inserted else None)





async def touch_user_activity(tg_id: int, username: str = "", first_name: str = "", is_premium: bool = False):
    """Foydalanuvchi faolligini yangilash (DAU/WAU/MAU uchun)."""
    try:
        async with aiosqlite.connect(USER_DB_PATH) as db:
            await apply_sqlite_pragmas(db)
            await db.execute(
                """INSERT INTO users (tg_id, username, first_name, is_premium, joined_at, last_active_at)
                   VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                   ON CONFLICT(tg_id) DO UPDATE SET
                       username = CASE WHEN excluded.username != '' THEN excluded.username ELSE users.username END,
                       first_name = CASE WHEN excluded.first_name != '' THEN excluded.first_name ELSE users.first_name END,
                       is_premium = CASE WHEN excluded.is_premium = 1 THEN 1 ELSE users.is_premium END,
                       last_active_at = CURRENT_TIMESTAMP""",
                (tg_id, username or "", first_name or "", 1 if is_premium else 0)
            )
            await db.commit()
    except Exception as e:
        logger.debug(f"touch_user_activity xatosi: {e}")


async def get_user(tg_id: int):

    async with aiosqlite.connect(USER_DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)) as cursor:

            row = await cursor.fetchone()

            return dict(row) if row else None





async def is_user_unlocked(tg_id: int, episode_number: int, admin_id: int = 0, is_micro_drama: bool = False) -> tuple[bool, str, int, int]:

    """

    Oddiy doramalar: 1, 2, 3-qismlar barcha uchun ochiq.
    Mini dramalar (duanju / micro-drama): 1-20-qismlar barcha uchun ochiq.

    Keyingi qismlar:

    - Admin va VIP uchun doim ochiq (hech qachon qulflanmaydi)

    - Oddiy foydalanuvchilar uchun taklif talab qilinadi

    Qaytaradi: (unlocked, reason, current_refs, required_refs)

    """

    free_limit = 20 if is_micro_drama else 3

    if episode_number <= free_limit:

        return True, "free", 0, 0

    if tg_id in config.ADMIN_IDS:

        return True, "admin", 0, 0

    # Vaqtinchalik barcha qismlar 100% bepul aksiya rejimi (kamida 100+ odam bo'lguncha)
    if await is_promo_free_mode():
        return True, "promo_free", 0, 0



    user = await get_user(tg_id)

    if not user:

        return False, "locked", 0, max(1, episode_number - free_limit)



    # VIP tekshiruvi: Agar is_vip = 1 yoki True bo'lsa

    if user.get("is_vip") in (1, "1", True):

        vip_until = user.get("vip_until")

        if not vip_until:

            return True, "vip", user.get("referrals_count", 0), 0

        try:
            import datetime

            v_str = str(vip_until).strip()
            if v_str.endswith("Z"):
                v_str = v_str[:-1]
            exp = datetime.datetime.fromisoformat(v_str)
            if exp.tzinfo is not None:
                exp = exp.replace(tzinfo=None)
            now = datetime.datetime.now()
            if exp > now:
                return True, "vip", user.get("referrals_count", 0), 0
        except Exception as exc:
            logger.warning(f"Invalid vip_until in is_user_unlocked for {tg_id}: {vip_until} ({exc})")



    current_refs = user.get("referrals_count") or 0

    required_refs = episode_number - 3



    if current_refs >= required_refs:

        return True, "referral", current_refs, required_refs



    return False, "locked", current_refs, required_refs





async def is_vip(tg_id: int) -> bool:
    """Foydalanuvchi hozir VIP maqomiga ega ekanligini tekshiradi."""
    import datetime
    async with aiosqlite.connect(USER_DB_PATH) as db:
        await apply_sqlite_pragmas(db)
        async with db.execute("SELECT is_vip, vip_until FROM users WHERE tg_id = ?", (tg_id,)) as cur:
            row = await cur.fetchone()
            if not row:
                return False
            is_vip_val, vip_until = row[0], row[1]
            if not is_vip_val:
                return False
            if vip_until is None:
                return True
            try:
                now = datetime.datetime.now()
                v_str = str(vip_until).strip()
                if v_str.endswith("Z"):
                    v_str = v_str[:-1]
                expire = datetime.datetime.fromisoformat(v_str)
                if expire.tzinfo is not None:
                    expire = expire.replace(tzinfo=None)
                if now < expire:
                    return True
                await db.execute("UPDATE users SET is_vip = 0 WHERE tg_id = ?", (tg_id,))
                await db.commit()
                return False
            except Exception as exc:
                logger.warning(f"Invalid vip_until in is_vip for {tg_id}: {vip_until} ({exc})")
                return False


async def _grant_vip_in_transaction(db, tg_id: int, days: int):
    import datetime
    now = datetime.datetime.now()
    async with db.execute("SELECT is_vip, vip_until FROM users WHERE tg_id = ?", (tg_id,)) as cur:
        current = await cur.fetchone()
    if current and current[0] and current[1] is None:
        return  # Lifetime VIP must never be shortened.
    if days >= 3650:
        until = None
    else:
        base = now
        if current and current[0] and current[1]:
            try:
                base = max(now, datetime.datetime.fromisoformat(str(current[1])))
            except ValueError:
                logger.warning("Invalid VIP expiration for user %s", tg_id)
        until = (base + datetime.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    await db.execute("""INSERT INTO users (tg_id, is_vip, vip_until, referrals_count)
        VALUES (?, 1, ?, 0) ON CONFLICT(tg_id) DO UPDATE SET
        is_vip=1, vip_until=excluded.vip_until""", (tg_id, until))


async def grant_vip(tg_id: int, days: int = 30):
    async with aiosqlite.connect(USER_DB_PATH) as db:
        await apply_sqlite_pragmas(db)
        await db.execute("BEGIN IMMEDIATE")
        await _grant_vip_in_transaction(db, tg_id, days)
        await db.commit()


async def revoke_vip(tg_id: int):
    """Admin orqali VIP maqomini bekor qilish."""
    async with aiosqlite.connect(USER_DB_PATH) as db:
        await apply_sqlite_pragmas(db)
        await db.execute("UPDATE users SET is_vip = 0, vip_until = NULL WHERE tg_id = ?", (tg_id,))
        await db.commit()


async def get_admin_users_view(filter_type: str = "active", page: int = 0, per_page: int = 8):
    """Admin /view paneli uchun foydalanuvchilar ro'yxati va statistikasi."""
    offset = page * per_page
    async with aiosqlite.connect(USER_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        where_clause = ""
        if filter_type == "active":
            order_clause = "watch_count DESC, u.last_active_at DESC"
        elif filter_type == "recent":
            order_clause = "u.joined_at DESC"
        elif filter_type == "refs":
            order_clause = "u.referrals_count DESC, watch_count DESC"
        elif filter_type == "vip":
            where_clause = "WHERE u.is_vip = 1"
            order_clause = "u.vip_until DESC"
        else:
            order_clause = "watch_count DESC, u.last_active_at DESC"

        count_sql = f"SELECT COUNT(*) FROM users u {where_clause}"
        async with db.execute(count_sql) as ccur:
            total_users = (await ccur.fetchone())[0]

        sql = f"""
            SELECT u.tg_id, u.username, u.first_name, u.is_vip, u.vip_until, u.referrals_count, u.last_active_at, u.joined_at,
                   COUNT(h.dorama_id) as watch_count
            FROM users u
            LEFT JOIN user_history h ON u.tg_id = h.user_id
            {where_clause}
            GROUP BY u.tg_id
            ORDER BY {order_clause}
            LIMIT ? OFFSET ?
        """
        async with db.execute(sql, (per_page, offset)) as cur:
            rows = await cur.fetchall()
            users = [dict(r) for r in rows]

    return users, total_users


async def get_admin_user_profile(user_id: int):
    """Admin /view da bitta foydalanuvchi haqidagi barcha batafsil ma'lumotlar."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        udb.row_factory = aiosqlite.Row
        async with udb.execute("SELECT * FROM users WHERE tg_id = ?", (user_id,)) as cur:
            user_row = await cur.fetchone()
        if not user_row:
            return None
        user = dict(user_row)

        # Inviter info
        inviter = None
        if user.get("invited_by"):
            async with udb.execute("SELECT tg_id, first_name, username FROM users WHERE tg_id = ?", (user["invited_by"],)) as icur:
                irow = await icur.fetchone()
                if irow:
                    inviter = dict(irow)

        # Watch count
        async with udb.execute("SELECT COUNT(*) FROM user_history WHERE user_id = ?", (user_id,)) as wcur:
            user["watch_count"] = (await wcur.fetchone())[0]

        # Bookmarks count
        async with udb.execute("SELECT COUNT(*) FROM bookmarks WHERE user_id = ?", (user_id,)) as bcur:
            user["bookmarks_count"] = (await bcur.fetchone())[0]

        # History list (oxirgi 5 ta ko'rgan doramasi)
        async with udb.execute("SELECT dorama_id, last_episode, updated_at FROM user_history WHERE user_id = ? ORDER BY updated_at DESC LIMIT 5", (user_id,)) as hcur:
            history_rows = [dict(r) for r in await hcur.fetchall()]

    # Resolve dorama titles from doramas.db
    async with aiosqlite.connect(DB_PATH) as ddb:
        ddb.row_factory = aiosqlite.Row
        for h in history_rows:
            async with ddb.execute("SELECT title, code FROM doramas WHERE id = ?", (h["dorama_id"],)) as dcur:
                drow = await dcur.fetchone()
                h["dorama_title"] = drow["title"] if drow else f"Dorama #{h['dorama_id']}"
                h["dorama_code"] = drow["code"] if drow else h["dorama_id"]

    user["history"] = history_rows
    user["inviter"] = inviter
    return user


async def search_admin_users(query: str, limit: int = 8):
    """Admin qidiruv uchun foydalanuvchilarni topish."""
    q = query.strip().lstrip("@")
    async with aiosqlite.connect(USER_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if q.isdigit():
            sql = """
                SELECT u.tg_id, u.username, u.first_name, u.is_vip, u.vip_until, u.referrals_count,
                       COUNT(h.dorama_id) as watch_count
                FROM users u
                LEFT JOIN user_history h ON u.tg_id = h.user_id
                WHERE u.tg_id = ?
                GROUP BY u.tg_id
                LIMIT ?
            """
            params = (int(q), limit)
        else:
            sql = """
                SELECT u.tg_id, u.username, u.first_name, u.is_vip, u.vip_until, u.referrals_count,
                       COUNT(h.dorama_id) as watch_count
                FROM users u
                LEFT JOIN user_history h ON u.tg_id = h.user_id
                WHERE lower(u.username) LIKE ? OR lower(u.first_name) LIKE ?
                GROUP BY u.tg_id
                ORDER BY watch_count DESC
                LIMIT ?
            """
            params = (f"%{q.lower()}%", f"%{q.lower()}%", limit)
        async with db.execute(sql, params) as cur:
            return [dict(r) for r in await cur.fetchall()]


async def resolve_vip_order(order_id: int, approve: bool, plans: dict):
    """Resolve a pending order exactly once and grant VIP in the same transaction."""
    async with aiosqlite.connect(USER_DB_PATH) as db:
        await apply_sqlite_pragmas(db)
        await db.execute("BEGIN IMMEDIATE")
        async with db.execute("SELECT user_id, plan, status FROM vip_orders WHERE id = ?", (order_id,)) as cur:
            row = await cur.fetchone()
        if not row or row[2] != "pending" or row[1] not in plans:
            await db.rollback()
            return None
        user_id, plan, _ = row
        days = plans[plan]["days"]
        if approve:
            await _grant_vip_in_transaction(db, user_id, days)
        await db.execute("UPDATE vip_orders SET status = ? WHERE id = ? AND status = 'pending'",
                         ("approved" if approve else "rejected", order_id))
        await db.commit()
        return user_id, days


async def set_pending_receipt(user_id: int, plan: str | None):
    async with aiosqlite.connect(USER_DB_PATH) as db:
        if plan is None:
            await db.execute("DELETE FROM pending_receipts WHERE user_id = ?", (user_id,))
        else:
            await db.execute("INSERT INTO pending_receipts(user_id, plan) VALUES (?, ?) ON CONFLICT(user_id) DO UPDATE SET plan=excluded.plan", (user_id, plan))
        await db.commit()


async def get_pending_receipt(user_id: int):
    async with aiosqlite.connect(USER_DB_PATH) as db:
        async with db.execute("SELECT plan FROM pending_receipts WHERE user_id = ?", (user_id,)) as cur:
            row = await cur.fetchone()
            return row[0] if row else None


async def grant_vip_to_all_existing_users(days: int = 90) -> int:
    """Mavjud barcha foydalanuvchilarga N kunlik (standart 90 kun = 3 oy) VIP beradi va aksiya rejimini to'xtatadi."""
    import datetime
    vip_until = (datetime.datetime.now() + datetime.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(USER_DB_PATH) as db:
        await db.execute(
            """UPDATE users SET is_vip = 1, vip_until = ?
               WHERE is_vip = 0 OR (vip_until IS NOT NULL AND vip_until < ?)""",
            (vip_until, vip_until)
        )
        await db.commit()
        async with db.execute("SELECT COUNT(*) FROM users WHERE is_vip = 1") as cur:
            row = await cur.fetchone()
            count = row[0] if row else 0
    # Aksiya rejimini to'liq to'xtatish
    await set_system_setting("promo_free_override", "0")
    return count


async def create_vip_order(user_id: int, plan: str, amount: int, receipt_file_id: str = "") -> int:

    async with aiosqlite.connect(USER_DB_PATH) as db:

        await apply_sqlite_pragmas(db)

        async with db.execute(

            """INSERT INTO vip_orders (user_id, plan, amount, receipt_file_id, status)

               VALUES (?, ?, ?, ?, 'pending')""",

            (user_id, plan, amount, receipt_file_id)

        ) as cursor:

            order_id = cursor.lastrowid

            await db.commit()

            return order_id





async def get_pending_vip_orders(limit: int = 30):
    async with aiosqlite.connect(USER_DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM vip_orders WHERE status = 'pending' ORDER BY id LIMIT ?", (limit,)) as cur:
            return [dict(row) for row in await cur.fetchall()]


async def get_vip_order(order_id: int):

    async with aiosqlite.connect(USER_DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("SELECT * FROM vip_orders WHERE id = ?", (order_id,)) as cursor:

            row = await cursor.fetchone()

            return dict(row) if row else None





async def update_order_status(order_id: int, status: str):

    async with aiosqlite.connect(USER_DB_PATH) as db:

        await apply_sqlite_pragmas(db)

        await db.execute("UPDATE vip_orders SET status = ? WHERE id = ?", (status, order_id))

        await db.commit()





# --- Xatcho'plar (Bookmarks) ---

async def toggle_bookmark(user_id: int, dorama_id: int) -> bool:

    async with aiosqlite.connect(USER_DB_PATH) as db:

        await apply_sqlite_pragmas(db)

        async with db.execute(

            "SELECT 1 FROM bookmarks WHERE user_id = ? AND dorama_id = ?",

            (user_id, dorama_id)

        ) as cursor:

            exists = await cursor.fetchone()



        if exists:

            await db.execute(

                "DELETE FROM bookmarks WHERE user_id = ? AND dorama_id = ?",

                (user_id, dorama_id)

            )

            await db.commit()

            return False  # O'chirildi

        else:

            await db.execute(

                "INSERT INTO bookmarks (user_id, dorama_id) VALUES (?, ?)",

                (user_id, dorama_id)

            )

            await db.commit()

            return True  # Qo'shildi





async def is_bookmarked(user_id: int, dorama_id: int) -> bool:

    async with aiosqlite.connect(USER_DB_PATH) as db:

        async with db.execute(

            "SELECT 1 FROM bookmarks WHERE user_id = ? AND dorama_id = ?",

            (user_id, dorama_id)

        ) as cursor:

            return bool(await cursor.fetchone())





async def get_user_bookmarks(user_id: int):
    """Foydalanuvchining barcha xatcho'plari (saqlangan doramalari)."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        udb.row_factory = aiosqlite.Row
        async with udb.execute(
            "SELECT dorama_id FROM bookmarks WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        ) as cursor:
            d_ids = [r["dorama_id"] for r in await cursor.fetchall()]

    if not d_ids:
        return []

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        placeholders = ",".join("?" for _ in d_ids)
        async with db.execute(f"SELECT * FROM doramas WHERE id IN ({placeholders})", d_ids) as cursor:
            doramas_dict = {r["id"]: dict(r) for r in await cursor.fetchall()}
            return [doramas_dict[did] for did in d_ids if did in doramas_dict]


async def save_last_watched(user_id: int, dorama_id: int, episode_num: int):

    async with aiosqlite.connect(USER_DB_PATH) as db:

        await apply_sqlite_pragmas(db)

        await db.execute(

            """INSERT INTO user_history (user_id, dorama_id, last_episode, updated_at)

               VALUES (?, ?, ?, CURRENT_TIMESTAMP)

               ON CONFLICT(user_id, dorama_id) DO UPDATE SET

               last_episode = excluded.last_episode,

               updated_at = CURRENT_TIMESTAMP""",

            (user_id, dorama_id, episode_num)

        )

        await db.commit()





async def get_last_watched(user_id: int, dorama_id: int) -> int | None:

    async with aiosqlite.connect(USER_DB_PATH) as db:

        async with db.execute(

            "SELECT last_episode FROM user_history WHERE user_id = ? AND dorama_id = ?",

            (user_id, dorama_id)

        ) as cursor:

            row = await cursor.fetchone()

            return row[0] if row else None





# --- Yangi qismlar uchun obunachilar (Notifications) ---

async def toggle_subscription(user_id: int, dorama_id: int) -> bool:

    async with aiosqlite.connect(USER_DB_PATH) as db:

        await apply_sqlite_pragmas(db)

        async with db.execute(

            "SELECT 1 FROM dorama_subscribers WHERE user_id = ? AND dorama_id = ?",

            (user_id, dorama_id)

        ) as cursor:

            exists = await cursor.fetchone()



        if exists:

            await db.execute(

                "DELETE FROM dorama_subscribers WHERE user_id = ? AND dorama_id = ?",

                (user_id, dorama_id)

            )

            await db.commit()

            return False  # O'chirildi

        else:

            await db.execute(

                "INSERT INTO dorama_subscribers (user_id, dorama_id) VALUES (?, ?)",

                (user_id, dorama_id)

            )

            await db.commit()

            return True  # Obuna bo'ldi





async def is_subscribed(user_id: int, dorama_id: int) -> bool:

    async with aiosqlite.connect(USER_DB_PATH) as db:

        async with db.execute(

            "SELECT 1 FROM dorama_subscribers WHERE user_id = ? AND dorama_id = ?",

            (user_id, dorama_id)

        ) as cursor:

            return bool(await cursor.fetchone())





async def get_dorama_subscribers(dorama_id: int) -> list[int]:

    async with aiosqlite.connect(USER_DB_PATH) as db:

        async with db.execute(

            "SELECT user_id FROM dorama_subscribers WHERE dorama_id = ?",

            (dorama_id,)

        ) as cursor:

            rows = await cursor.fetchall()

            return [r[0] for r in rows]


toggle_dorama_subscription = toggle_subscription
is_dorama_subscribed = is_subscribed





async def get_all_user_ids() -> list[int]:

    async with aiosqlite.connect(USER_DB_PATH) as db:

        async with db.execute("SELECT tg_id FROM users") as cursor:

            rows = await cursor.fetchall()

            return [r[0] for r in rows]





async def get_stats():
    """Bot umumiy statistikasi."""
    uv_views = 0
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await apply_sqlite_pragmas(udb)
        async with udb.execute("SELECT COUNT(*) FROM users") as c1:
            total_users = (await c1.fetchone())[0]
        async with udb.execute("SELECT COUNT(*) FROM users WHERE is_vip = 1") as c2:
            premium_users = (await c2.fetchone())[0]
        async with udb.execute("SELECT COUNT(*) FROM users WHERE DATE(joined_at) = DATE('now')") as c6:
            today_users = (await c6.fetchone())[0]
        try:
            async with udb.execute("SELECT SUM(views) FROM dorama_views") as uv_cur:
                uv_views = (await uv_cur.fetchone())[0] or 0
        except Exception:
            uv_views = 0

    async with aiosqlite.connect(DB_PATH) as db:
        await apply_sqlite_pragmas(db)
        async with db.execute("SELECT COUNT(*) FROM doramas") as c3:
            total_doramas = (await c3.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM episodes") as c4:
            total_episodes = (await c4.fetchone())[0]
        async with db.execute("SELECT SUM(views) FROM doramas") as c5:
            db_views = (await c5.fetchone())[0] or 0
        total_views = max(uv_views, db_views)

    return {
        "total_users": total_users,
        "today_users": today_users,
        "premium_users": premium_users,
        "total_doramas": total_doramas,
        "total_episodes": total_episodes,
        "total_views": total_views,
    }


async def get_admin_detailed_stats() -> dict:
    """Admin uchun to'liq boshqaruv, faollik (DAU/WAU/MAU) va resurslar statistikasi."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        # 1. Jami a'zolar
        async with udb.execute("SELECT COUNT(*) FROM users") as cur:
            total_users = (await cur.fetchone())[0]

        # 2. Faollik (24 soat, 7 kun, 30 kun)
        async with udb.execute("SELECT COUNT(*) FROM users WHERE last_active_at >= datetime('now', '-24 hours')") as cur:
            active_24h = (await cur.fetchone())[0]

        async with udb.execute("SELECT COUNT(*) FROM users WHERE last_active_at >= datetime('now', '-7 days')") as cur:
            active_7d = (await cur.fetchone())[0]

        async with udb.execute("SELECT COUNT(*) FROM users WHERE last_active_at >= datetime('now', '-30 days')") as cur:
            active_30d = (await cur.fetchone())[0]

        # 3. Yangi a'zolar o'sishi
        async with udb.execute("SELECT COUNT(*) FROM users WHERE DATE(joined_at) = DATE('now')") as cur:
            joined_today = (await cur.fetchone())[0]

        async with udb.execute("SELECT COUNT(*) FROM users WHERE joined_at >= datetime('now', '-7 days')") as cur:
            joined_7d = (await cur.fetchone())[0]

        async with udb.execute("SELECT COUNT(*) FROM users WHERE joined_at >= datetime('now', '-30 days')") as cur:
            joined_30d = (await cur.fetchone())[0]

        # 4. Premium & VIP
        async with udb.execute("SELECT COUNT(*) FROM users WHERE is_premium = 1") as cur:
            premium_users = (await cur.fetchone())[0]

        async with udb.execute("SELECT COUNT(*) FROM users WHERE is_vip = 1") as cur:
            vip_users = (await cur.fetchone())[0]

        # 5. Referallar
        async with udb.execute("SELECT COUNT(*) FROM users WHERE invited_by IS NOT NULL") as cur:
            referred_users = (await cur.fetchone())[0]

        top_referrers = []
        async with udb.execute("""
            SELECT tg_id, username, first_name, referrals_count 
            FROM users 
            WHERE referrals_count > 0 
            ORDER BY referrals_count DESC LIMIT 3
        """) as cur:
            top_referrers = await cur.fetchall()

        # 6. Takliflar
        async with udb.execute("SELECT COUNT(*) FROM dorama_suggestions") as cur:
            total_suggestions = (await cur.fetchone())[0]

        async with udb.execute("SELECT COUNT(*) FROM dorama_suggestions WHERE status = 'pending'") as cur:
            pending_suggestions = (await cur.fetchone())[0]

        async with udb.execute("SELECT COUNT(*) FROM dorama_suggestions WHERE status IN ('accepted', 'approved')") as cur:
            approved_suggestions = (await cur.fetchone())[0]

        # 7. Xatcho'plar va Obunachilar
        async with udb.execute("SELECT COUNT(*) FROM bookmarks") as cur:
            total_bookmarks = (await cur.fetchone())[0]

        async with udb.execute("SELECT COUNT(*) FROM dorama_subscribers") as cur:
            total_subscribers = (await cur.fetchone())[0]

        uv_views = 0
        try:
            async with udb.execute("SELECT SUM(views) FROM dorama_views") as cur:
                uv_views = (await cur.fetchone())[0] or 0
        except Exception:
            uv_views = 0

    # 8. Kontent bazasi (doramas.db)
    async with aiosqlite.connect(DB_PATH) as db:
        await apply_sqlite_pragmas(db)
        async with db.execute("SELECT COUNT(*) FROM doramas") as cur:
            total_doramas = (await cur.fetchone())[0]

        async with db.execute("SELECT COUNT(*) FROM episodes") as cur:
            total_episodes = (await cur.fetchone())[0]

        async with db.execute("SELECT SUM(views) FROM doramas") as cur:
            db_views = (await cur.fetchone())[0] or 0
        total_views = max(uv_views, db_views)

        # TOP 5 eng ko'p ko'rilgan dorama
        top_doramas = []
        async with db.execute("""
            SELECT code, title, views 
            FROM doramas 
            ORDER BY views DESC LIMIT 5
        """) as cur:
            top_doramas = await cur.fetchall()

    # 9. Baza fayllari hajmi (MB)
    doramas_db_size = 0
    userdata_db_size = 0
    try:
        if os.path.exists(DB_PATH):
            doramas_db_size = round(os.path.getsize(DB_PATH) / (1024 * 1024), 2)
        if os.path.exists(USER_DB_PATH):
            userdata_db_size = round(os.path.getsize(USER_DB_PATH) / (1024 * 1024), 2)
    except Exception:
        pass

    # 10. RAM va Tizim resurslari
    ram_total_mb = 0
    ram_used_mb = 0
    ram_percent = 0
    bot_ram_mb = 0
    try:
        import psutil
        vmem = psutil.virtual_memory()
        ram_total_mb = round(vmem.total / (1024 * 1024), 1)
        ram_used_mb = round(vmem.used / (1024 * 1024), 1)
        ram_percent = vmem.percent
        bot_proc = psutil.Process(os.getpid())
        bot_ram_mb = round(bot_proc.memory_info().rss / (1024 * 1024), 1)
    except Exception:
        pass

    return {
        "total_users": total_users,
        "active_24h": active_24h,
        "active_7d": active_7d,
        "active_30d": active_30d,
        "joined_today": joined_today,
        "joined_7d": joined_7d,
        "joined_30d": joined_30d,
        "premium_users": premium_users,
        "vip_users": vip_users,
        "referred_users": referred_users,
        "top_referrers": top_referrers,
        "total_doramas": total_doramas,
        "total_episodes": total_episodes,
        "total_views": total_views,
        "top_doramas": top_doramas,
        "total_bookmarks": total_bookmarks,
        "total_subscribers": total_subscribers,
        "total_suggestions": total_suggestions,
        "pending_suggestions": pending_suggestions,
        "approved_suggestions": approved_suggestions,
        "doramas_db_size": doramas_db_size,
        "userdata_db_size": userdata_db_size,
        "ram_total_mb": ram_total_mb,
        "ram_used_mb": ram_used_mb,
        "ram_percent": ram_percent,
        "bot_ram_mb": bot_ram_mb,
    }


CATEGORY_QUERIES = {

    "mini": (
        "Mini Dramalar",
        "WHERE category IN ('mini_drama', 'duanju') "
        "OR category = 'mini_drama' "
        "OR genre LIKE '%Mini%' "
        "OR genre LIKE '%Micro%' "
        "OR genre LIKE '%Duanju%' "
        "OR genre LIKE '%Vertikal%' "
        "OR (total_episodes BETWEEN 2 AND 12)"
    ),
    "mini_drama": (
        "Mini Dramalar",
        "WHERE category IN ('mini_drama', 'duanju') "
        "OR category = 'mini_drama' "
        "OR genre LIKE '%Mini%' "
        "OR genre LIKE '%Micro%' "
        "OR genre LIKE '%Duanju%' "
        "OR genre LIKE '%Vertikal%' "
        "OR (total_episodes BETWEEN 2 AND 12)"
    ),
    "movies": ("To'liq Metrajli Filmlar", "WHERE total_episodes = 1"),
    "duanju": (
        "Vertikal Micro-Dramalar (Duanju / DramaBox)",
        "WHERE category = 'duanju' "
        "OR category = 'mini_drama' "
        "OR category IN ('duanju', 'mini_drama') "
        "OR genre LIKE '%Duanju%' "
        "OR genre LIKE '%Micro%' "
        "OR genre LIKE '%Vertikal%' "
        "OR title LIKE '%DramaBox%' "
        "OR title LIKE '%ReelShort%' "
        "OR title LIKE '%ShortMax%' "
        "OR title LIKE '%Duanju%' "
        "OR title LIKE '%Vertikal%' "
        "OR description LIKE '%DramaBox%' "
        "OR description LIKE '%ReelShort%' "
        "OR description LIKE '%ShortMax%' "
        "OR description LIKE '%Duanju%' "
        "OR description LIKE '%Vertikal%'"
    ),

    "korea": ("Janubiy Koreya Doramalari", "WHERE category = 'korea' OR country = 'Janubiy Koreya'"),
    "china": ("Xitoy Serial va Doramalari", "WHERE category = 'china' OR country = 'Xitoy'"),

    "turk": ("Turk Serial va Kinolari", "WHERE category = 'turk' OR country = 'Turkiya'"),

    "marvel": ("Marvel & DC Kinolari", "WHERE category = 'marvel' OR genre LIKE '%Marvel%' OR title LIKE '%Marvel%'"),

    "foreign": ("Xorij va Gollivud Kinolari", "WHERE category = 'foreign' OR country LIKE '%AQSH%' OR country LIKE '%Gollivud%' OR country LIKE '%Yaponiya%' OR country LIKE '%Filippin%'"),

    "genre_action": ("Jangari & Ekshn", "WHERE genre LIKE '%Jangari%' OR genre LIKE '%Ekshn%'"),

    "genre_romance": ("Romantika & Melodrama", "WHERE genre LIKE '%Romantika%' OR genre LIKE '%Melodrama%'"),

    "genre_thriller": ("Triller & Kriminal", "WHERE genre LIKE '%Triller%' OR genre LIKE '%Detektiv%' OR genre LIKE '%Kriminal%'"),

    "genre_fantasy": ("Fentezi & Fantastika", "WHERE genre LIKE '%Fentezi%' OR genre LIKE '%Fantastika%'"),

    "genre_comedy": ("Komediya", "WHERE genre LIKE '%Komediya%'"),

    "genre_horror": ("Zombi & Dahshat", "WHERE genre LIKE '%Dahshat%' OR genre LIKE '%Zombi%'"),

    "genre_historical": ("Tarixiy Filmlar", "WHERE genre LIKE '%Tarixiy%'")

}



async def get_category_counts() -> dict:

    """Barcha kategoriya va janrlardagi kinolar sonini qaytaradi."""

    counts = {}

    async with aiosqlite.connect(DB_PATH) as db:

        for cat_key, (name, where_clause) in CATEGORY_QUERIES.items():

            async with db.execute(f"SELECT COUNT(*) FROM doramas {where_clause}") as cursor:

                row = await cursor.fetchone()

                counts[cat_key] = row[0] if row else 0

    return counts



async def get_doramas_by_category(cat_key: str, limit: int = 8, offset: int = 0) -> tuple[str, list]:

    """Kategoriya yoki janr bo'yicha saralab olish."""

    meta = CATEGORY_QUERIES.get(cat_key, ("Kategoriya", ""))

    title, where_clause = meta

    async with aiosqlite.connect(DB_PATH) as db:

        db.row_factory = aiosqlite.Row

        sql = f"""SELECT * FROM doramas 

                  {where_clause}

                  ORDER BY views DESC, id DESC

                  LIMIT ? OFFSET ?"""

        async with db.execute(sql, (limit, offset)) as cursor:

            rows = await cursor.fetchall()

            return title, [dict(r) for r in rows]



async def get_category_count(cat_key: str) -> int:
    """Bitta kategoriya yoki janrdagi kinolar sonini qaytaradi."""
    meta = CATEGORY_QUERIES.get(cat_key)
    if not meta:
        return 0
    _, where_clause = meta
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(f"SELECT COUNT(*) FROM doramas {where_clause}") as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0



async def add_dorama_suggestion(user_id: int, username: str, first_name: str, suggestion: str) -> int:
    """Foydalanuvchi taklifini bazaga saqlaydi va uning ID sini qaytaradi."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await apply_sqlite_pragmas(udb)
        cursor = await udb.execute(
            """
            INSERT INTO dorama_suggestions (user_id, username, first_name, suggestion)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, username or '', first_name or '', suggestion)
        )
        await udb.commit()
        return cursor.lastrowid

async def get_dorama_suggestions(status: str = None, limit: int = 20) -> list[dict]:
    """Admin uchun takliflar ro'yxatini qaytaradi."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await apply_sqlite_pragmas(udb)
        udb.row_factory = aiosqlite.Row
        if status:
            cursor = await udb.execute(
                "SELECT * FROM dorama_suggestions WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit)
            )
        else:
            cursor = await udb.execute(
                "SELECT * FROM dorama_suggestions ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]

async def update_suggestion_status(suggestion_id: int, status: str, admin_response: str = "") -> bool:
    """Taklif holatini yangilaydi (accepted / rejected / completed)."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await apply_sqlite_pragmas(udb)
        await udb.execute(
            "UPDATE dorama_suggestions SET status = ?, admin_response = ? WHERE id = ?",
            (status, admin_response, suggestion_id)
        )
        await udb.commit()
        return True

async def get_dorama_suggestion(suggestion_id: int) -> dict | None:
    """Bitta taklif ma'lumotlarini qaytaradi."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await apply_sqlite_pragmas(udb)
        udb.row_factory = aiosqlite.Row
        cursor = await udb.execute("SELECT * FROM dorama_suggestions WHERE id = ?", (suggestion_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None

async def add_dorama_feedback(dorama_id: int, dorama_code: int, dorama_title: str, user_id: int, username: str, first_name: str, feedback_text: str) -> int:
    """Foydalanuvchining dorama haqidagi fikrini alohida jadvalga saqlaydi."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await apply_sqlite_pragmas(udb)
        await udb.execute("""
            CREATE TABLE IF NOT EXISTS dorama_feedbacks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dorama_id INTEGER NOT NULL,
                dorama_code INTEGER,
                dorama_title TEXT,
                user_id INTEGER NOT NULL,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                feedback_text TEXT NOT NULL,
                status TEXT DEFAULT 'unread',
                admin_response TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cursor = await udb.execute(
            """
            INSERT INTO dorama_feedbacks (dorama_id, dorama_code, dorama_title, user_id, username, first_name, feedback_text)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (dorama_id, dorama_code, dorama_title, user_id, username or '', first_name or '', feedback_text)
        )
        await udb.commit()
        return cursor.lastrowid

async def get_dorama_feedback(feedback_id: int) -> dict | None:
    """Bitta fikr ma'lumotlarini qaytaradi."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await apply_sqlite_pragmas(udb)
        udb.row_factory = aiosqlite.Row
        cursor = await udb.execute("SELECT * FROM dorama_feedbacks WHERE id = ?", (feedback_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None

async def update_feedback_status(feedback_id: int, status: str, admin_response: str = "") -> bool:
    """Fikr holatini yangilaydi (read / replied)."""
    async with aiosqlite.connect(USER_DB_PATH) as udb:
        await apply_sqlite_pragmas(udb)
        await udb.execute(
            "UPDATE dorama_feedbacks SET status = ?, admin_response = ? WHERE id = ?",
            (status, admin_response, feedback_id)
        )
        await udb.commit()
        return True


async def get_related_seasons(dorama_id: int) -> list:
    """
    Doramaga tegishli boshqa fasllarni intellektual aniqlash:
    1. series_group bo'yicha aniq bog'lanish (masalan 'what-if', 'squid-game', 'wednesday').
    2. Fallback: sarlavha ildizi bo'yicha fasllar oilasini avtomatik guruhlash.
    """
    import re
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM doramas WHERE id = ?", (dorama_id,)) as cur:
            current = await cur.fetchone()
            if not current:
                return []
            current_dict = dict(current)

        group = (current_dict.get("series_group") or "").strip()
        if group:
            async with db.execute(
                "SELECT id, code, title, total_episodes, series_group FROM doramas WHERE series_group = ? ORDER BY code ASC",
                (group,)
            ) as cur:
                rows = [dict(r) for r in await cur.fetchall()]
        else:
            title = current_dict.get("title") or ""
            base = re.sub(r'\|\s*\d+[- ]*fasl|\d+[- ]*fasl|season\s*\d+', '', title, flags=re.IGNORECASE).strip()
            if len(base) >= 5:
                async with db.execute(
                    "SELECT id, code, title, total_episodes, series_group FROM doramas WHERE title LIKE ? ORDER BY code ASC",
                    (f"%{base}%",)
                ) as cur:
                    rows = [dict(r) for r in await cur.fetchall()]
            else:
                rows = [current_dict]

    if len(rows) <= 1:
        return []

    result = []
    for idx, r in enumerate(rows):
        m = re.search(r'(\d+)[- ]*fasl', r.get("title") or "", re.IGNORECASE)
        s_num = int(m.group(1)) if m else (idx + 1)
        result.append({
            "id": r["id"],
            "code": r.get("code"),
            "title": r.get("title"),
            "total_episodes": r.get("total_episodes", 0),
            "label": f"{s_num}-fasl",
            "season_num": s_num
        })
    return result


MIN_TITLE_LEN = 2
MAX_TITLE_LEN = 120


async def rename_dorama(dorama_id: int, new_title: str) -> dict:
    """Admin: change a dorama's title. The old title is kept as an alias so search still finds it.

    Returns {"ok": True, "old": str, "new": str} or {"ok": False, "reason": str, ...}.
    """
    title = re.sub(r"\s+", " ", (new_title or "")).strip()
    if len(title) < MIN_TITLE_LEN or len(title) > MAX_TITLE_LEN:
        return {"ok": False, "reason": "length"}
    async with aiosqlite.connect(DB_PATH) as conn:
        async with conn.execute("SELECT title, aliases FROM doramas WHERE id = ?", (dorama_id,)) as cur:
            row = await cur.fetchone()
        if not row:
            return {"ok": False, "reason": "not_found"}
        old_title, aliases = row[0] or "", row[1] or ""
        if title == old_title:
            return {"ok": False, "reason": "same"}
        key = normalize_search_text(title)
        async with conn.execute("SELECT id, code, title FROM doramas WHERE id != ?", (dorama_id,)) as cur:
            for other in await cur.fetchall():
                if normalize_search_text(other[2] or "") == key:
                    return {"ok": False, "reason": "conflict", "other_code": other[1], "other_title": other[2]}
        parts = [a.strip() for a in aliases.split(",") if a.strip()]
        if old_title and old_title not in parts and normalize_search_text(old_title) != key:
            parts.append(old_title)
        await conn.execute(
            "UPDATE doramas SET title = ?, aliases = ? WHERE id = ?",
            (title, ", ".join(parts), dorama_id),
        )
        await conn.commit()
    invalidate_search_cache()
    return {"ok": True, "old": old_title, "new": title}
