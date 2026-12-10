from datetime import datetime
import html
import re

import gc

async def memory_cleanup_loop():
    """Har 15 daqiqada RAM va SQLite xotirasini tozalaydi (OOM kill oldini olish uchun)."""
    while True:
        await asyncio.sleep(900)
        try:
            gc.collect()
            await db.optimize_db()
            logger.info("RAM va SQLite keshi muvaffaqiyatli tozalandi.")
        except Exception:
            pass

import asyncio

import logging

import os

import sys



if sys.platform == "win32":

    try:

        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    except Exception:

        pass



import socket

from aiohttp import TCPConnector

from aiogram import BaseMiddleware, Bot, Dispatcher, F, Router

from aiogram.client.default import DefaultBotProperties

from aiogram.client.session.aiohttp import AiohttpSession

from aiogram.enums import ParseMode

from aiogram.filters import Command, CommandObject, CommandStart, StateFilter

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter


_BACKGROUND_TASKS = set()
_PENDING_DROPS_LOCK = asyncio.Lock()


def _create_logged_task(coro):
    """Create a background task, retain a strong reference, and log any exception."""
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
            logger.error(f"Background task inspection failed: {err}")

    task.add_done_callback(_on_done)
    return task


def _parse_cb_ints(data: str, count: int, start: int = 1) -> list[int] | None:
    """Safely parse `count` integer segments from colon-delimited callback_data."""
    parts = (data or "").split(":")
    if len(parts) < start + count:
        return None
    try:
        return [int(parts[i]) for i in range(start, start + count)]
    except (ValueError, TypeError):
        return None

from aiogram.fsm.context import FSMContext

from aiogram.fsm.state import State, StatesGroup

import sqlite3

import subprocess

from aiogram.types import (
    TelegramObject, CallbackQuery, Message, FSInputFile, ErrorEvent, BotCommand,
    BotCommandScopeChat, MenuButtonCommands, ReplyKeyboardRemove,
    InlineQuery, InlineQueryResultArticle, InputTextMessageContent,
    InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto
)



import config

import database as db

from emojis import ce

import keyboards as kb



logging.basicConfig(

    level=logging.INFO,

    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"

)

logger = logging.getLogger("DoramaBot")



router = Router()

BOT_START_TIME = datetime.now()


def get_bot_uptime() -> str:
    """Bot ishga tushgandan beri o'tgan vaqtni hisoblash."""
    now = datetime.now()
    delta = now - BOT_START_TIME
    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    parts = []
    if days > 0:
        parts.append(f"{days} kun")
    if hours > 0:
        parts.append(f"{hours} soat")
    parts.append(f"{minutes} daqiqa")
    return " ".join(parts) if parts else "yangi ishga tushdi"


class UserActivityMiddleware(BaseMiddleware):
    """Har qanday xabar yoki tugma bosilganda foydalanuvchi faolligini avtomatik yangilash."""
    async def __call__(self, handler, event: TelegramObject, data: dict):
        user = data.get("event_from_user")
        if user and not user.is_bot:
            # Referal orqali kirgan yangi a'zolarni cmd_start to'g'ri hisobga olishi uchun touch ni chetlab o'tish
            msg_text = getattr(event, "text", "") or ""
            is_ref = msg_text.startswith("/start ref_") or msg_text.startswith("/start r_")
            if not is_ref:
                _create_logged_task(db.touch_user_activity(
                    tg_id=user.id,
                    username=user.username or "",
                    first_name=user.first_name or "",
                    is_premium=bool(getattr(user, "is_premium", False))
                ))
        return await handler(event, data)





class BotStates(StatesGroup):

    waiting_for_query = State()

    waiting_for_broadcast = State()

    waiting_for_dorama_suggestion = State()

    waiting_for_suggestion_reply = State()

    waiting_for_suggestion_exist_code = State()

    waiting_for_dorama_feedback = State()
    waiting_for_feedback_reply = State()
    waiting_for_user_search = State()
    waiting_for_direct_user_msg = State()





class VipStates(StatesGroup):

    waiting_for_receipt = State()


class AdminRenameState(StatesGroup):

    waiting_title = State()


class AdminDirectDropState(StatesGroup):

    waiting_code = State()





VIP_PLANS = {

    "1m": {"title": "1 oylik VIP", "price": 9000, "days": 30, "price_str": "9 000 so'm"},

    "6m": {"title": "6 oylik VIP", "price": 34000, "days": 180, "price_str": "34 000 so'm"},

    "1y": {"title": "1 yillik VIP", "price": 49000, "days": 365, "price_str": "49 000 so'm"},

    "life": {"title": "Cheksiz VIP", "price": 79000, "days": 3650, "price_str": "79 000 so'm"},

}






# ---------------------------------------------------------------------------
# Majburiy Obuna (Force Subscription) Tizimi
# ---------------------------------------------------------------------------


def is_admin_user(user_id: int) -> bool:
    """Adminlik huquqini yagona nuqtadan tekshiradi."""
    return user_id in config.ADMIN_IDS

async def is_user_channel_member(bot: Bot, user_id: int) -> bool:
    """Foydalanuvchi majburiy kanalda a'zo ekanligini tekshiradi."""
    # 1. Admin har doim to'liq ruxsatga ega
    if is_admin_user(user_id):
        return True

    # 2. VIP foydalanuvchilar majburiy obunasiz tomosha qilish huquqiga ega
    try:
        if await db.is_vip(user_id):
            return True
    except Exception:
        pass

    # 3. Kanal a'zoligini tekshirish
    try:
        member = await bot.get_chat_member(chat_id=config.REQUIRED_CHANNEL_ID, user_id=user_id)
        if member.status in ["creator", "administrator", "member"]:
            return True
        if member.status == "restricted":
            return bool(getattr(member, "is_member", False))
        return False
    except TelegramBadRequest as e:
        err = str(e).lower()
        if "participant_id_invalid" in err or "user not found" in err:
            return False
        logger.warning("Kanal a'zoligini tekshirib bo'lmadi: %s", e)
        return False
    except Exception:
        logger.exception("Kanal a'zoligini tekshirib bo'lmadi")
        return False


def sub_required_kb(target_payload: str = "") -> InlineKeyboardMarkup:
    btn_check_data = f"sub_check:{target_payload}" if target_payload else "sub_check:home"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Kanalga a'zo bo'lish ↗️", url=config.REQUIRED_CHANNEL_URL)],
        [InlineKeyboardButton(text="🔄 A'zolikni tekshirish", callback_data=btn_check_data)]
    ])


async def send_sub_required_notice(target: Message | CallbackQuery | int, bot: Bot, payload: str = ""):
    text = (
        "<blockquote>🔒 <b>Seriallarni tomosha qilish uchun rasmiy kanalimizga a'zo bo'ling!</b></blockquote>\n\n"
        f"🎬 <b>@{config.REQUIRED_CHANNEL_USERNAME}</b> kanalimizda barcha yangi premyeralar, "
        "chiqqan qismlar va eng sara doramalar birinchi bo'lib e'lon qilib boriladi.\n\n"
        "<i>Kanalga obuna bo'ling va quyidagi <b>«🔄 A'zolikni tekshirish»</b> tugmasini bosing:</i>"
    )
    kb_markup = sub_required_kb(payload)
    if isinstance(target, int):
        try:
            await bot.send_message(chat_id=target, text=text, reply_markup=kb_markup, parse_mode=ParseMode.HTML)
        except Exception:
            pass
    elif isinstance(target, CallbackQuery):
        try:
            await target.message.answer(text, reply_markup=kb_markup, parse_mode=ParseMode.HTML)
        except Exception:
            pass
    elif isinstance(target, Message):
        try:
            await target.answer(text, reply_markup=kb_markup, parse_mode=ParseMode.HTML)
        except Exception:
            pass


@router.callback_query(F.data.startswith("sub_check:"))
async def cb_sub_check(call: CallbackQuery, bot: Bot, state: FSMContext):
    user_id = call.from_user.id
    payload = call.data.split("sub_check:")[1].strip()

    is_sub = await is_user_channel_member(bot, user_id)
    if not is_sub:
        await safe_answer(call, f"❌ Siz hali @{config.REQUIRED_CHANNEL_USERNAME} kanaliga a'zo bo'lmadingiz. Iltimos, avval kanalga obuna bo'ling!", show_alert=True)
        return

    await safe_answer(call, "✅ Obunangiz tasdiqlandi! Maroqli hordiq tilaymiz.", show_alert=False)

    try:
        await call.message.delete()
    except Exception:
        pass

    if payload.startswith("code_"):
        code_str = payload.replace("code_", "")
        if code_str.isdigit():
            d = await db.get_dorama_by_code(int(code_str))
            if d:
                await show_dorama_detail(call.message, d["id"], bot, user_id=user_id)
                return
    elif payload.startswith("d_"):
        try:
            d_id = int(payload.split("_")[1])
            await show_dorama_detail(call.message, d_id, bot, user_id=user_id)
            return
        except Exception:
            pass
    elif payload.startswith("ep_"):
        try:
            parts = payload.split("_")
            d_id, ep_num = int(parts[1]), int(parts[2])
            await send_episode(user_id, d_id, ep_num, bot)
            return
        except Exception:
            pass

    # Default / home
    is_admin = is_admin_user(user_id)
    is_promo = await db.is_promo_free_mode()
    welcome_text = (
        f"{ce('sparkles')} <b>Xush kelibsiz!</b>\n\n"
        f"Kino kodini yozing yoki quyidagi menyudan foydalaning:"
    )
    await call.message.answer(welcome_text, reply_markup=kb.main_menu_kb(is_admin=is_admin, is_promo=is_promo), parse_mode=ParseMode.HTML)


# ---------------------------------------------------------------------------

# Handlers: Start va Deep-linking

# ---------------------------------------------------------------------------

@router.message(CommandStart())

async def cmd_start(message: Message, command: CommandObject, bot: Bot, state: FSMContext):

    await state.clear()

    user = message.from_user



    args = command.args

    referrer_id = None

    if args and args.startswith("ref_"):

        try:

            referrer_id = int(args.split("_")[1])

        except Exception:

            pass



    is_new, inviter_rewarded = await db.register_user(

        tg_id=user.id,

        username=user.username,

        first_name=user.first_name,

        is_premium=bool(user.is_premium),

        referrer_id=referrer_id

    )



    if inviter_rewarded:

        try:

            inv_user = await db.get_user(inviter_rewarded)
            ref_total = inv_user.get("referrals_count") if inv_user else 1

            # VIP Aksiya avtomatik tekshiruvi va mukofotlash (5 ta = 1 oy, 8 ta = 2 oy, 10 ta = 3 oy)
            vip_awarded_days = 0
            is_already_vip = bool(inv_user and inv_user.get("is_vip"))
            if not is_already_vip:
                if ref_total >= 10:
                    vip_awarded_days = 90
                elif ref_total >= 8:
                    vip_awarded_days = 60
                elif ref_total >= 5:
                    vip_awarded_days = 30
            else:
                if ref_total == 8:
                    vip_awarded_days = 30
                elif ref_total == 10:
                    vip_awarded_days = 30

            if vip_awarded_days > 0:
                await db.grant_vip(inviter_rewarded, days=vip_awarded_days)
                try:
                    await bot.send_message(
                        chat_id=inviter_rewarded,
                        text=(
                            f"🎉 <b>TABRIKLAYMIZ! SIZNING VIP OBUNANGIZ FAOLLASHTIRILDI!</b> 👑\n\n"
                            f"Siz <b>{ref_total} ta do'st</b> taklif qilib, aksiya marrasiga yetdingiz!\n"
                            f"🎁 Sizga <b>{vip_awarded_days} kunlik VIP obuna</b> avtomatik sovg'a qilindi!\n\n"
                            f"⚡️ Endi barcha serial va kinolarni hech qanday cheklovlarsiz tomosha qilishingiz mumkin!"
                        ),
                        parse_mode=ParseMode.HTML
                    )
                except Exception as ve:
                    logger.warning(f"VIP tabrik xabarini yuborishda xatolik: {ve}")

            await bot.send_message(
                chat_id=inviter_rewarded,
                text=(
                    f"{ce('party')} <b>Yangi do'stingiz botga qo'shildi!</b>\n\n"
                    f"{ce('user')} <b>{html.escape(user.first_name or 'Foydalanuvchi')}</b> sizning havolangiz orqali kirdi.\n"
                    f"{ce('sparkles')} Jami takliflaringiz: <b>{ref_total} ta</b>.\n\n"
                    f"{ce('unlock')} <b>Sizga yangi {3 + ref_total}-qism bepul ochildi!</b> Har bir do'stingiz navbatdagi qismni ochib beradi! {ce('popcorn')}"
                ),
                parse_mode=ParseMode.HTML
            )

        except Exception as e:

            logger.warning(f"Taklif qiluvchiga xabar yuborishda xatolik: {e}")



    # Deep-link tekshiruvi: /start d_15 yoki /start ep_15_3 yoki /start 105 (kino kodi)

    if args:

        if args.isdigit():

            # Kino kodi bilan kirish (TikTok/Reels dan)

            d = await db.get_dorama_by_code(int(args))

            if d:

                await show_dorama_detail(message, d["id"], bot, user_id=user.id)

                return



        if args.startswith("d_"):

            try:

                d_id = int(args.split("_")[1])

                await show_dorama_detail(message, d_id, bot, user_id=user.id)

                return

            except Exception:

                pass

        elif args.startswith("ep_"):

            try:

                parts = args.split("_")

                d_id, ep_num = int(parts[1]), int(parts[2])

                await send_episode(message.from_user.id, d_id, ep_num, bot)

                return

            except Exception:

                pass



    prem_badge = f" {ce('crown')} [PREMIUM]" if user.is_premium else ""

    is_admin = is_admin_user(user.id)



    text = (

        f"{ce('film')} <b>DORAMA HUB — Rasmiy Kinoteatr</b>\n\n"

        f"{ce('sparkles')} Assalomu alaykum, <b>{html.escape(user.first_name or 'Foydalanuvchi')}</b>{prem_badge}!\n\n"

        f"{ce('popcorn')} Bu yerda eng sara Koreys, Xitoy va Osiyo doramalarini bepul, "

        f"yuqori sifatda (Full HD) tomosha qilishingiz mumkin.\n\n"

        f"{ce('bulb')} <i>Instagram yoki TikTok'dagi kino kodini (masalan: <b>101</b>) to'g'ridan-to'g'ri yozsangiz, "

        f"dorama bir zumda ochiladi!</i>\n\n"

        f"Quyidagi bo'limlardan birini tanlang:"

    )

    try:

        clean_msg = await message.answer("ㅤ", reply_markup=ReplyKeyboardRemove())

        await clean_msg.delete()

    except Exception:

        pass

    is_promo = await db.is_promo_free_mode()
    if is_promo:
        text = text.replace("Quyidagi bo'limlardan birini tanlang:", f"{ce('sparkles')} <b>Aksiya: Hozirda barcha qismlar vaqtinchalik 100% BEPUL!</b>\n\nQuyidagi bo'limlardan birini tanlang:")
    await message.answer(text, reply_markup=kb.main_menu_kb(is_admin=is_admin, is_promo=is_promo), parse_mode=ParseMode.HTML)





async def safe_answer(call: CallbackQuery, text: str = None, show_alert: bool = False):
    """Eskirgan yoki bekor qilingan callback querylarda crash bermaslik uchun xavfsiz answer."""
    try:
        if text is not None:
            clean_text = re.sub(r'<[^>]+>', '', text) if '<' in text else text
            await call.answer(text=clean_text, show_alert=show_alert)
        else:
            await call.answer()
    except Exception:
        pass





async def render_text_screen(event: CallbackQuery | Message, text: str, reply_markup=None):

    """Xabar rasm bo'lsa o'chirib matn yuboradi, matn bo'lsa edit qiladi. Barcha xatoliklarga chidamli."""

    if isinstance(event, Message):

        await event.answer(text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)

        return



    msg = event.message

    try:

        if msg.photo or msg.video or msg.document:

            try:

                await msg.delete()

            except Exception:

                pass

            await msg.answer(text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)

        else:

            await msg.edit_text(text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)

    except TelegramBadRequest as e:
        if "message is not modified" in str(e).lower():
            pass
        elif "can't parse entities" in str(e).lower():
            clean_text = re.sub(r'<[^>]+>', '', text)
            try:
                await msg.answer(clean_text, reply_markup=reply_markup, parse_mode=None)
            except Exception:
                pass
        else:
            try:
                await msg.answer(text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)
            except Exception:
                clean_text = re.sub(r'<[^>]+>', '', text)
                await msg.answer(clean_text, reply_markup=reply_markup, parse_mode=None)
    except Exception:
        clean_text = re.sub(r'<[^>]+>', '', text)
        try:
            await msg.answer(text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)
        except Exception:
            try:
                await msg.answer(clean_text, reply_markup=reply_markup, parse_mode=None)
            except Exception:
                pass





def extract_dorama_nav_context(message) -> tuple[str, bool]:
    """Detail ekranidagi mavjud markupdan back_cb va is_random holatini ajratib oladi."""
    back_cb = "menu_home"
    is_random = False
    if message and getattr(message, "reply_markup", None):
        for row in message.reply_markup.inline_keyboard:
            for btn in row:
                if btn.text and "Boshqa tavsiya" in btn.text:
                    is_random = True
                if btn.text and "Orqaga" in btn.text and btn.callback_data:
                    back_cb = btn.callback_data
    return back_cb, is_random


def extract_dorama_current_page(message) -> int:
    """Detail ekrandagi joriy sahifani (0..N) ajratib oladi."""
    if message and getattr(message, "reply_markup", None):
        for row in message.reply_markup.inline_keyboard:
            for btn in row:
                if btn.callback_data and btn.callback_data.startswith("ep_page:"):
                    parts = btn.callback_data.split(":")
                    if len(parts) >= 3 and "Oldingi" in (btn.text or ""):
                        try:
                            return int(parts[2]) + 1
                        except Exception:
                            pass
                if btn.text and btn.text.startswith("📄 ") and "/" in btn.text:
                    try:
                        cur_str = btn.text.split()[1].split("/")[0]
                        return max(0, int(cur_str) - 1)
                    except Exception:
                        pass
    return 0


# ---------------------------------------------------------------------------
# Helper: Dorama kartasi va qismlari (Poster bilan)
# ---------------------------------------------------------------------------
async def show_dorama_detail(
    target: Message | CallbackQuery,
    dorama_id: int,
    bot: Bot,
    user_id: int,
    page: int = 0,
    back_cb: str = "menu_home",
    is_random: bool = False
):
    if not await is_user_channel_member(bot, user_id):
        await send_sub_required_notice(target, bot, payload=f"d_{dorama_id}")
        return

    # Intellektual debounced dorama ko'rishini hisoblash (faqat 1-sahifa ochilganda, fonga uzatiladi - UI qotmaydi)
    if page == 0 and user_id:
        asyncio.create_task(db.increment_views(dorama_id, user_id=user_id))


    d = await db.get_dorama_by_id(dorama_id)

    if not d:

        text = f"{ce('bell')} Kechirasiz, bu dorama topilmadi yoki o'chirilgan."

        if isinstance(target, CallbackQuery):

            await target.answer(text, show_alert=True)

        else:

            await target.answer(text)

        return



    episodes = await db.get_episodes(dorama_id)

    related_seasons = await db.get_related_seasons(dorama_id)

    bot_info = await bot.get_me()



    last_watched = await db.get_last_watched(user_id, dorama_id)

    bookmarked = await db.is_bookmarked(user_id, dorama_id)

    subscribed = await db.is_subscribed(user_id, dorama_id)

    safe_title = html.escape(str(d.get("title", "")).strip()[:45])
    code = d.get("code", d["id"])
    total_ep = d.get("total_episodes") or len(episodes)
    uploaded_ep = len(episodes)
    raw_status = (d.get("status") or "Ongoing").strip()
    is_ongoing = "ongo" in raw_status.lower() or "davom" in raw_status.lower()
    status_str = f"{ce('ongoing')} Davom etmoqda" if is_ongoing else f"{ce('completed')} Tugallangan"

    code_badge = f"{ce('code')} <b>Kino kodi:</b> <code>{code}</code>\n"

    aliases_str = ""
    raw_aliases = d.get("aliases")
    if raw_aliases:
        clean_alias = str(raw_aliases).split(",")[0].strip()
        if clean_alias and clean_alias.lower() != safe_title.lower():
            aliases_str = f"📜 <b>Boshqa nomi:</b> {html.escape(clean_alias[:35])}\n"

    actors_str = ""
    raw_actors = d.get("actors")
    if raw_actors:
        actors_list = [a.strip() for a in str(raw_actors).split(",") if a.strip()]
        if actors_list:
            actors_str = f"🎭 <b>Bosh rollarda:</b> {html.escape(', '.join(actors_list[:2]))}\n"

    safe_genre = html.escape(str(d.get("genre", "Romantika"))[:30])
    watched_str = f"🔴 <b>Oxirgi ko'rgan qism:</b> {last_watched}-qism\n" if last_watched else ""

    fixed_header = (
        f"{ce('film')} <b>{safe_title}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{code_badge}"
        f"{aliases_str}"
        f"🗓 <b>Yili:</b> {d.get('year', 2026)}\n"
        f"{ce('popcorn')} <b>Janr:</b> {safe_genre}\n"
        f"⚡ <b>Holati:</b> {status_str}\n"
        f"{ce('tv')} <b>Jami qismlar:</b> {total_ep} ta\n"
        f"📥 <b>Yuklangan qismlar:</b> {uploaded_ep} ta\n"
        f"{actors_str}"
        f"{ce('eyes')} <b>Ko'rishlar:</b> {d.get('views', 0):,} marta\n"
        f"{watched_str}"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📝 <i>"
    )
    fixed_footer = (
        f"</i>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"⚖️ <i>Seriallar reklamalari tarjimonlarga tegishli.</i>\n"
        f"{ce('point_right')} <b>Kerakli qism tugmasini bosing:</b>"
    )

    raw_desc = (d.get("description") or "Qiziqarli dorama voqealari...").strip()
    safe_desc = html.escape(raw_desc)

    while len(fixed_header) + len(safe_desc) + len(fixed_footer) > 1010 and len(raw_desc) > 15:
        raw_desc = raw_desc[:-8]
        safe_desc = html.escape(raw_desc.strip()) + "..."

    caption = f"{fixed_header}{safe_desc}{fixed_footer}"



    status_raw = (d.get("status") or "").strip().lower()
    is_ongoing = ("ongoing" in status_raw) or ("davom" in status_raw) or ("kutilmoqda" in status_raw)

    markup = kb.dorama_detail_kb(
        dorama_id=dorama_id,
        episodes=episodes,
        bot_username=bot_info.username or "",
        page=page,
        last_watched=last_watched,
        bookmarked=bookmarked,
        subscribed=subscribed,
        related_seasons=related_seasons,
        back_cb=back_cb,
        is_random=is_random,
        is_ongoing=is_ongoing
    )
    if user_id in config.ADMIN_IDS:
        markup.inline_keyboard.append([
            InlineKeyboardButton(text="✏️ Nomini o'zgartirish (admin)", callback_data=f"adm_rename:{dorama_id}")
        ])



    poster = d.get("poster_url")

    photo_input = None

    if poster:

        if os.path.exists(poster):

            photo_input = FSInputFile(poster)

        else:

            basename = os.path.basename(poster)

            local_fallback = os.path.join(config.BASE_DIR, "posters", basename)

            if os.path.exists(local_fallback):

                photo_input = FSInputFile(local_fallback)

            elif poster.startswith("http"):

                photo_input = poster



    photo_sent = False

    if photo_input:

        try:

            if isinstance(target, CallbackQuery):
                msg = target.message
                if msg.photo:
                    is_same_dorama = bool(msg.caption and f"<code>{code}</code>" in msg.caption)
                    if is_same_dorama:
                        try:
                            await msg.edit_caption(caption=caption, reply_markup=markup, parse_mode=ParseMode.HTML)
                            photo_sent = True
                        except TelegramBadRequest as e:
                            if "message is not modified" in str(e).lower():
                                photo_sent = True
                            else:
                                raise
                    else:
                        # Boshqa dorama (🎲 Boshqa tavsiya yoki yangi dorama): posterni edit_media orqali yangilaymiz!
                        try:
                            await msg.edit_media(
                                media=InputMediaPhoto(media=photo_input, caption=caption, parse_mode=ParseMode.HTML),
                                reply_markup=markup
                            )
                            photo_sent = True
                        except TelegramBadRequest as e:
                            err_str = str(e).lower()
                            if "message is not modified" in err_str:
                                photo_sent = True
                            else:
                                try:
                                    await msg.delete()
                                except Exception:
                                    pass
                                await bot.send_photo(chat_id=user_id, photo=photo_input, caption=caption, reply_markup=markup, parse_mode=ParseMode.HTML)
                                photo_sent = True
                else:
                    try:
                        await msg.delete()
                    except Exception:
                        pass
                    await bot.send_photo(chat_id=user_id, photo=photo_input, caption=caption, reply_markup=markup, parse_mode=ParseMode.HTML)
                    photo_sent = True

            else:

                await target.answer_photo(photo=photo_input, caption=caption, reply_markup=markup, parse_mode=ParseMode.HTML)

                photo_sent = True

        except TelegramBadRequest as e:
            err_str = str(e).lower()
            if "message is not modified" in err_str:
                photo_sent = True
            elif "can't parse entities" in err_str:
                logger.warning(f"HTML entity xatoligi ({e}), toza matn rejimiga o'tilmoqda...")
                clean_text = re.sub(r'<[^>]+>', '', caption)
                try:
                    await bot.send_message(chat_id=user_id, text=clean_text, reply_markup=markup, parse_mode=None)
                    photo_sent = True
                except Exception:
                    photo_sent = False
            else:
                logger.warning(f"Rasm yuborishda xatolik ({e}), matn rejimiga o'tilmoqda...")
                photo_sent = False
        except Exception as e:
            logger.warning(f"Rasm yuborishda kutilmagan xatolik ({e}), matn rejimiga o'tilmoqda...")
            photo_sent = False

    if not photo_sent:
        clean_text = re.sub(r'<[^>]+>', '', caption)
        try:
            if isinstance(target, CallbackQuery):
                msg = target.message
                if msg.photo or msg.video or msg.document:
                    try:
                        await msg.delete()
                    except Exception:
                        pass
                    await bot.send_message(chat_id=user_id, text=caption, reply_markup=markup, parse_mode=ParseMode.HTML)
                else:
                    await msg.edit_text(caption, reply_markup=markup, parse_mode=ParseMode.HTML)
            else:
                await target.answer(caption, reply_markup=markup, parse_mode=ParseMode.HTML)
        except TelegramBadRequest as e:
            err_str = str(e).lower()
            if "message is not modified" in err_str:
                pass
            elif "can't parse entities" in err_str:
                await bot.send_message(chat_id=user_id, text=clean_text, reply_markup=markup, parse_mode=None)
            else:
                await bot.send_message(chat_id=user_id, text=clean_text, reply_markup=markup, parse_mode=None)
        except Exception:
            await bot.send_message(chat_id=user_id, text=clean_text, reply_markup=markup, parse_mode=None)





# ---------------------------------------------------------------------------

# Helper: Qismni yuborish (CopyMessage + protect_content=True)

# ---------------------------------------------------------------------------

async def send_episode(user_id: int, dorama_id: int, ep_num: int, bot: Bot):
    if not await is_user_channel_member(bot, user_id):
        await send_sub_required_notice(user_id, bot, payload=f"ep_{dorama_id}_{ep_num}")
        return


    ep = await db.get_episode(dorama_id, ep_num)

    if not ep or not ep.get("channel_message_id") or ep["channel_message_id"] <= 0:
        back_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📁 Doramaga qaytish", callback_data=f"view_dorama:{dorama_id}")],
            [InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="menu_home")]
        ])
        await bot.send_message(
            user_id,
            f"{ce('bell')} Ushbu qism hozircha bazaga yuklanmagan yoki tez orada joylanadi.\nIltimos, keyinroq qayta tekshiring!",
            reply_markup=back_kb,
            parse_mode=ParseMode.HTML
        )
        return



    # Qulf tekshiruvi (Episodes 4+ or 21+ for micro-dramas require referral or VIP)
    d = await db.get_dorama_by_id(dorama_id)
    is_micro = bool(d and ((d.get("category") == "duanju") or ("micro" in (d.get("genre") or "").lower())))
    unlocked, reason, current_refs, req_refs = await db.is_user_unlocked(user_id, ep_num, config.ADMIN_ID, is_micro_drama=is_micro)

    if not unlocked:

        bot_info = await bot.get_me()

        needed = max(1, req_refs - current_refs)

        lock_text = (

            f"{ce('lock')} <b>{ep_num}-QISM QULFLANGAN!</b>\n"

            f"━━━━━━━━━━━━━━━━━━\n"

            f"Ushbu doramaning 1, 2 va 3-qismlari mutlaqo bepul.\n\n"

            f"{ce('stats')} Sizning takliflaringiz: <b>{current_refs} ta</b>\n"

            f"{ce('target')} <b>{ep_num}-qismni ochish uchun talab:</b> <b>{req_refs} ta</b> do'st "

            f"<i>(Yana <b>{needed} ta</b> do'st kerak)</i>.\n\n"

            f"<b>2 ta yo'ldan birini tanlang:</b>\n"

            f"{ce('num_1')} <b>Do'stingizni taklif qiling:</b> Havolangiz orqali har bir kirgan do'stingiz navbatdagi qismni ochadi!\n"

            f"{ce('num_2')} <b>VIP A'zolik oling:</b> Atigi 9 000 so'm — barcha qismlarni bir zumda, do'st taklif qilmasdan 1080p sifatda ko'ring.\n"

            f"━━━━━━━━━━━━━━━━━━"

        )

        await bot.send_message(

            chat_id=user_id,

            text=lock_text,

            reply_markup=kb.episode_lock_kb(dorama_id, user_id, bot_info.username, current_refs, needed),

            parse_mode=ParseMode.HTML

        )

        return





    d = await db.get_dorama_by_id(dorama_id)

    title = html.escape(d["title"]) if d else "Dorama"



    episodes = await db.get_episodes(dorama_id)
    display_items = kb.build_display_episodes(episodes)
    current_item = next((it for it in display_items if it['start_ep'] <= ep_num <= it['end_ep']), None)

    is_movie = (d.get('total_episodes', 0) <= 1) or (d.get('category') in ['movie', 'film', 'marvel']) or (len(episodes) <= 1)

    if is_movie:
        ep_label = "To'liq film"
        watched_episode = 1
        has_next = False
        next_ep_target = None
        prev_ep_target = None
    elif current_item:
        ep_label = current_item['label']
        watched_episode = current_item['end_ep']
        next_item = next((it for it in display_items if it['start_ep'] > current_item['end_ep']), None)
        has_next = next_item is not None
        next_ep_target = next_item['start_ep'] if next_item else None

        prev_item = next((it for it in reversed(display_items) if it['end_ep'] < current_item['start_ep']), None)
        prev_ep_target = prev_item['start_ep'] if prev_item else None
    else:
        ep_label = f"{ep_num}-qism"
        watched_episode = ep_num
        has_next = any(e['episode_number'] == ep_num + 1 for e in episodes)
        next_ep_target = ep_num + 1 if has_next else None

        earlier_eps = [e['episode_number'] for e in episodes if e['episode_number'] < ep_num]
        prev_ep_target = max(earlier_eps) if earlier_eps else None

    bookmarked = await db.is_bookmarked(user_id, dorama_id)

    player_markup = kb.episode_player_kb(
        dorama_id=dorama_id,
        current_ep=ep_num,
        has_next=has_next,
        bookmarked=bookmarked,
        next_ep=next_ep_target,
        prev_ep=prev_ep_target,
        is_movie=is_movie
    )

    raw_q = str(ep.get("quality") or "720p")
    quality_badge = f"{ce('lightning')} 1080p Full HD" if "1080" in raw_q else (f"{ce('popcorn')} {raw_q}" if raw_q and raw_q != "720p" else "720p HD")
    disclaimer_media_type = "Film" if is_movie else "Serial"

    try:
        # protect_content=True: Galereyaga yuklash, boshqalarga forward qilish va skrinshot bloklanadi!
        await bot.copy_message(
            chat_id=user_id,
            from_chat_id=config.STORAGE_CHANNEL_ID,
            message_id=ep["channel_message_id"],
            caption=(
                f"{ce('film')} <b>«{title}»</b>\n"
                f"{ce('play')} <b>{ep_label}</b> • {quality_badge}\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"{ce('popcorn')} <i>Yoqimli tomosha!</i>\n\n"
                f"{ce('scale')} <b>Eslatma va ogohlantirish:</b>\n"
                f"<i>{disclaimer_media_type} ichida paydo bo'ladigan har qanday qimor yoki bukmekerlik reklamalari tarjimon studiyalar tomonidan joylangan bo'lib, bot ma'muriyatiga mutlaqo aloqador emas. Biz qimor va tavakkalchilik o'yinlariga aslo targ'ib qilmaymiz!</i>\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"{ce('sparkles')} @{(await bot.get_me()).username}"
            ),
            reply_markup=player_markup,

            parse_mode=ParseMode.HTML,

            protect_content=True

        )
    except Exception as e:

        logger.error(f"Videoni uzatishda xatolik: {e}")

        await bot.send_message(

            user_id,

            f"{ce('bell')} Videoni yuborishda texnik xatolik yuz berdi. "

            f"Botingiz maxfiy kanalga admin qilinganini tekshiring!"

        )
    else:
        # Ko'rishlar va tomosha tarixi bir-birini bloklamasligi uchun alohida try-except
        try:
            await db.increment_views(dorama_id, user_id=user_id)
        except Exception:
            logger.exception("Ko'rishlar sonini oshirishda xatolik")
        try:
            await db.save_last_watched(user_id, dorama_id, watched_episode)
        except Exception:
            logger.exception("Oxirgi ko'rilgan qismni saqlashda xatolik")
        try:
            _create_logged_task(db.check_and_reward_qualified_referral(user_id, bot))
        except Exception:
            logger.exception("Referralni tekshirish va taqdirlashda xatolik")






# ---------------------------------------------------------------------------
# Asosiy Menyu Callback Handlerlari (Bosh Sahifa, Yangi, Top, Sevimlilar)
# ---------------------------------------------------------------------------

@router.callback_query(F.data == "menu_home")
async def cb_menu_home(call: CallbackQuery, state: FSMContext):
    await state.clear()
    user = call.from_user
    prem_badge = f" {ce('crown')} [PREMIUM]" if user.is_premium else ""
    is_admin = is_admin_user(user.id)

    text = (
        f"{ce('film')} <b>DORAMA HUB — Bosh Sahifa</b>\n\n"
        f"{ce('sparkles')} <b>{html.escape(user.first_name or 'Foydalanuvchi')}</b>{prem_badge}, quyidagi bo'limlardan birini tanlang:"
    )
    is_promo = await db.is_promo_free_mode()
    await render_text_screen(call, text, reply_markup=kb.main_menu_kb(is_admin=is_admin, is_promo=is_promo))
    await safe_answer(call)


@router.callback_query(F.data.startswith("menu_latest"))
async def cb_menu_latest(call: CallbackQuery):
    page = 0
    if ":" in call.data:
        try:
            page = max(0, int(call.data.split(":")[1]))
        except Exception:
            page = 0
    limit = 8
    doramas = await db.get_latest_doramas(limit=limit + 1, offset=page * limit)
    has_next = len(doramas) > limit
    curr_list = doramas[:limit]

    if not curr_list:
        await safe_answer(call, "Hozircha bazada dorama yo'q.", show_alert=True)
        return

    text = f"{ce('popcorn')} <b>Yangi Yuklangan Doramalar (Sahifa {page + 1}):</b>"
    markup = kb.doramas_list_kb(curr_list, prefix="menu_latest", page=page, has_next=has_next)
    await render_text_screen(call, text, reply_markup=markup)
    await safe_answer(call)


@router.callback_query(F.data.startswith("menu_top"))
async def cb_menu_top(call: CallbackQuery):
    page = 0
    if ":" in call.data:
        try:
            page = max(0, int(call.data.split(":")[1]))
        except Exception:
            page = 0
    limit = 8
    doramas = await db.get_top_doramas(limit=limit + 1, offset=page * limit)
    has_next = len(doramas) > limit
    curr_list = doramas[:limit]

    if not curr_list:
        await safe_answer(call, "Hozircha ma'lumot yetarli emas.", show_alert=True)
        return

    text = f"{ce('fire')} <b>Eng Ko'p Ko'rilgan Top Doramalar (Sahifa {page + 1}):</b>"
    markup = kb.doramas_list_kb(curr_list, prefix="menu_top", page=page, has_next=has_next)
    await render_text_screen(call, text, reply_markup=markup)
    await safe_answer(call)


@router.callback_query(F.data.startswith("menu_bookmarks") | F.data.startswith("bookmarks:"))
async def cb_menu_bookmarks(call: CallbackQuery):
    user_id = call.from_user.id
    page = 0
    if ":" in call.data:
        try:
            page = max(0, int(call.data.split(":")[1]))
        except Exception:
            page = 0
    all_doramas = await db.get_user_bookmarks(user_id)
    if not all_doramas:
        await safe_answer(call, "Sizda hali saqlangan doramalar yo'q. Dorama kartasidan 'Saqlab qo'yish' tugmasini bosing!", show_alert=True)
        return

    limit = 8
    total = len(all_doramas)
    curr_list = all_doramas[page * limit : (page + 1) * limit]
    has_next = (page + 1) * limit < total

    text = f"{ce('bookmark')} <b>Sizning Sevimli Doramalaringiz (Sahifa {page + 1}):</b>"
    markup = kb.doramas_list_kb(curr_list, prefix="bookmarks", page=page, has_next=has_next)
    await render_text_screen(call, text, reply_markup=markup)
    await safe_answer(call)


@router.callback_query(F.data == "menu_random")
@router.message(Command("random"))
@router.message(F.text.in_(["🎲 Tavsiya", "🎲 Tasodifiy", "Tavsiya (Random)", "🎲 Tavsiya (Random)"]))
async def cb_menu_random(event: Message | CallbackQuery, bot: Bot):
    curr_id = None
    if isinstance(event, CallbackQuery) and event.message and event.message.reply_markup:
        for row in event.message.reply_markup.inline_keyboard:
            for btn in row:
                if btn.callback_data and btn.callback_data.startswith("ep_page:"):
                    try:
                        curr_id = int(btn.callback_data.split(":")[1])
                        break
                    except Exception:
                        pass
                elif btn.callback_data and btn.callback_data.startswith("toggle_bm:"):
                    try:
                        curr_id = int(btn.callback_data.split(":")[1])
                        break
                    except Exception:
                        pass
            if curr_id:
                break

    d = await db.get_random_dorama(exclude_id=curr_id)
    if not d:
        if isinstance(event, CallbackQuery):
            await safe_answer(event, "Hozircha dorama topilmadi.", show_alert=True)
        else:
            await event.answer("Hozircha dorama topilmadi.")
        return

    if isinstance(event, CallbackQuery):
        await safe_answer(event, f"🎲 Tavsiya: {d.get('title', '')}")
    await show_dorama_detail(event, d["id"], bot, user_id=event.from_user.id, back_cb="menu_home", is_random=True)


@router.callback_query(F.data.startswith("view_dorama:"))
async def cb_view_dorama(call: CallbackQuery, bot: Bot):
    parts = call.data.split(":", 2)
    try:
        d_id = int(parts[1])
    except (ValueError, IndexError):
        await safe_answer(call, "Noto'g'ri dorama ID!", show_alert=True)
        return
    source = parts[2] if len(parts) > 2 else ""

    page = 0
    is_random = (source == "random")
    if source.startswith("page_"):
        try:
            page = int(source.split("_")[1])
        except Exception:
            page = 0
        back_cb = "menu_home"
    elif is_random:
        back_cb = "menu_home"
    elif not source:
        back_cb = "menu_home"
    elif source in ("bookmarks", "menu_bookmarks", "bookmarks:0"):
        back_cb = "menu_bookmarks"
    elif source in ("top", "menu_top", "menu_top:0"):
        back_cb = "menu_top"
    elif source in ("latest", "menu_latest"):
        back_cb = "menu_latest:0"
    else:
        back_cb = source

    kwargs = {"user_id": call.from_user.id, "back_cb": back_cb, "is_random": is_random}
    if page > 0:
        kwargs["page"] = page
    await show_dorama_detail(call, d_id, bot, **kwargs)
    await safe_answer(call)


@router.callback_query(F.data.startswith("ep_page:"))
async def cb_ep_page(call: CallbackQuery, bot: Bot):
    parsed = _parse_cb_ints(call.data, 2)
    if not parsed:
        await safe_answer(call, "Noto'g'ri sahifa so'rovi!", show_alert=True)
        return
    d_id, page = parsed[0], max(0, parsed[1])
    back_cb, is_random = extract_dorama_nav_context(call.message)
    await show_dorama_detail(call, d_id, bot, user_id=call.from_user.id, page=page, back_cb=back_cb, is_random=is_random)
    await safe_answer(call)


@router.callback_query(F.data.startswith("get_ep:"))
async def cb_get_ep(call: CallbackQuery, bot: Bot):
    parsed = _parse_cb_ints(call.data, 2)
    if not parsed:
        await safe_answer(call, "Noto'g'ri qism so'rovi!", show_alert=True)
        return
    d_id, ep_num = parsed

    # Majburiy obunani birinchi navbatda tekshirish
    if not await is_user_channel_member(bot, call.from_user.id):
        await send_sub_required_notice(call, bot, payload=f"ep_{d_id}_{ep_num}")
        await safe_answer(call)
        return

    d = await db.get_dorama_by_id(d_id)
    is_micro = bool(d and ((d.get("category") == "duanju") or ("micro" in (d.get("genre") or "").lower())))
    unlocked, reason, current_refs, req_refs = await db.is_user_unlocked(call.from_user.id, ep_num, config.ADMIN_ID, is_micro_drama=is_micro)
    if not unlocked:
        bot_info = await bot.get_me()
        needed = max(1, req_refs - current_refs)
        await safe_answer(call, f"{ep_num}-qism qulflangan! Yana {needed} ta do'st kerak.", show_alert=True)
        free_msg = "1–20-qismlar" if is_micro else "1, 2 va 3-qismlar"
        lock_text = (
            f"{ce('lock')} <b>{ep_num}-QISM QULFLANGAN!</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"Hurmatli <b>{html.escape(call.from_user.first_name or 'Foydalanuvchi')}</b>, {free_msg} mutlaqo bepul.\n\n"
            f"{ce('stats')} Sizning takliflaringiz: <b>{current_refs} ta</b>\n"
            f"{ce('target')} <b>{ep_num}-qism uchun talab:</b> <b>{req_refs} ta</b> do'st "
            f"<i>(Yana <b>{needed} ta</b> do'stingiz botga kirishi kerak)</i>.\n\n"
            f"<b>Qulfni ochish yo'llari:</b>\n"
            f"{ce('num_1')} <b>Do'stlarni chaqirish:</b> Har bir do'stingiz yangi qismni bepul ochadi.\n"
            f"{ce('num_2')} <b>VIP A'zolik:</b> 9 000 so'm/oy bilan barcha cheklovlarni bir zumda olib tashlang.\n"
            f"━━━━━━━━━━━━━━━━━━"
        )
        await call.message.answer(
            lock_text,
            reply_markup=kb.episode_lock_kb(d_id, call.from_user.id, bot_info.username, current_refs, needed),
            parse_mode=ParseMode.HTML
        )
        return

    await safe_answer(call, f"{ep_num}-qism yuborilmoqda...", show_alert=False)
    await send_episode(call.from_user.id, d_id, ep_num, bot)


@router.callback_query(F.data.startswith("toggle_bm:"))
async def cb_toggle_bm(call: CallbackQuery, bot: Bot):
    d_id = int(call.data.split(":")[1])
    added = await db.toggle_bookmark(call.from_user.id, d_id)
    alert = "Sevimlilarga qo'shildi!" if added else "Sevimlilardan olib tashlandi."
    await safe_answer(call, alert, show_alert=True)
    if call.message and (call.message.video or call.message.document):
        if call.message.reply_markup:
            new_rows = []
            for row in call.message.reply_markup.inline_keyboard:
                new_row = []
                for btn in row:
                    if btn.callback_data == f"toggle_bm:{d_id}":
                        btn_copy = InlineKeyboardButton(
                            text="Saqlangan" if added else "Saqlab qo'yish",
                            callback_data=btn.callback_data,
                            icon_custom_emoji_id=getattr(btn, "icon_custom_emoji_id", None)
                        )
                        new_row.append(btn_copy)
                    else:
                        new_row.append(btn)
                new_rows.append(new_row)
            try:
                await call.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=new_rows))
                return
            except TelegramBadRequest as e:
                if "message is not modified" in str(e).lower():
                    return
            except Exception:
                pass
    back_cb, is_random = extract_dorama_nav_context(call.message)
    cur_page = extract_dorama_current_page(call.message)
    await show_dorama_detail(call, d_id, bot, user_id=call.from_user.id, page=cur_page, back_cb=back_cb, is_random=is_random)


@router.callback_query(F.data.startswith("toggle_sub:"))
async def cb_toggle_sub(call: CallbackQuery, bot: Bot):
    d_id = int(call.data.split(":")[1])
    subbed = await db.toggle_subscription(call.from_user.id, d_id)
    alert = "Bildirishnoma yoqildi! Yangi qism chiqishi bilan xabar beramiz." if subbed else "Bildirishnoma o'chirildi."
    await safe_answer(call, alert, show_alert=True)
    back_cb, is_random = extract_dorama_nav_context(call.message)
    cur_page = extract_dorama_current_page(call.message)
    await show_dorama_detail(call, d_id, bot, user_id=call.from_user.id, page=cur_page, back_cb=back_cb, is_random=is_random)


@router.callback_query(F.data == "menu_search")
async def cb_menu_search(call: CallbackQuery, state: FSMContext):
    await state.set_state(BotStates.waiting_for_query)
    text = (
        f"{ce('search')} <b>Qidiruv Rejimi:</b>\n\n"
        f"Dorama nomini yoki uning <b>Kino kodini</b> yozing:\n"
        f"<i>(Masalan: <code>Doktor X</code> yoki <code>101</code>)</i>"
    )
    await render_text_screen(call, text, reply_markup=kb.back_to_menu_kb())
    await safe_answer(call)

# ---------------------------------------------------------------------------

# Menyu Buyruqlari va Doimiy Pastki Klaviatura Handlerlari

# ---------------------------------------------------------------------------

@router.message(Command("menu"))

@router.message(F.text.in_(["🎬 Doramalar", "🎬 Menyu", "📱 Menyu", "Bosh menyu", "Bosh sahifa"]))

async def handle_menu_trigger(message: Message, state: FSMContext):

    await state.clear()

    is_admin = is_admin_user(message.from_user.id)

    user = message.from_user

    prem_badge = f" {ce('crown')} [PREMIUM]" if user.is_premium else ""

    text = (

        f"{ce('film')} <b>DORAMA HUB — Asosiy Menyu</b>\n\n"

        f"{ce('sparkles')} <b>{html.escape(user.first_name or 'Foydalanuvchi')}</b>{prem_badge}, quyidagi bo'limlardan birini tanlang:"

    )

    try:

        clean_msg = await message.answer("ㅤ", reply_markup=ReplyKeyboardRemove())

        await clean_msg.delete()

    except Exception:

        pass

    is_promo = await db.is_promo_free_mode()
    if is_promo:
        text += f"\n\n{ce('gift')} <i>Hozirda barcha kinolar va seriallar 100% BEPUL!</i>"
    await message.answer(text, reply_markup=kb.main_menu_kb(is_admin=is_admin, is_promo=is_promo), parse_mode=ParseMode.HTML)







@router.message(Command("categories"))

@router.callback_query(F.data == "menu_categories")

async def handle_categories_menu(event: Message | CallbackQuery):

    counts = await db.get_category_counts()

    text = (

        f"{ce('film')} <b>KINO VA SERIAL KATEGORIYALARI:</b>\n"

        f"━━━━━━━━━━━━━━━━━━\n"

        f"Qaysi yo'nalishdagi film va seriallarni tomosha qilmoqchisiz?\n\n"

        f"<i>Quyidagi bo'limlardan birini tanlang:</i>"

    )

    markup = kb.categories_hub_kb(counts)

    await render_text_screen(event, text, reply_markup=markup)

    if isinstance(event, CallbackQuery):

        await event.answer()





@router.callback_query(F.data.startswith("cat:"))

async def cb_category_view(call: CallbackQuery):

    parts = call.data.split(":")

    cat_key = parts[1]

    page = int(parts[2]) if len(parts) > 2 else 0



    limit = 8

    offset = page * limit

    cat_title, doramas = await db.get_doramas_by_category(cat_key, limit=limit + 1, offset=offset)



    if not doramas:

        text = (

            f"{ce('bell')} <b>{cat_title}</b> bo'limida hozircha kinolar mavjud emas.\n\n"

            f"<i>Ushbu bo'limga tez orada yangi premyeralar yuklanadi!</i>"

        )

        await render_text_screen(call, text, reply_markup=kb.categories_hub_kb(await db.get_category_counts()))

        await safe_answer(call)

        return



    has_next = len(doramas) > limit

    curr_doramas = doramas[:limit]



    text = f"{ce('film')} <b>{cat_title.upper()} ({page + 1}-sahifa):</b>"

    # Prefix includes category key for pagination

    markup = kb.doramas_list_kb(curr_doramas, prefix=f"cat:{cat_key}", page=page, has_next=has_next)

    await render_text_screen(call, text, reply_markup=markup)

    await safe_answer(call)


@router.message(Command("mini"))
async def cmd_category_mini(message: Message):
    cat_title, doramas = await db.get_doramas_by_category("mini", limit=9, offset=0)
    if not doramas:
        text = (
            f"{ce('bell')} <b>{cat_title}</b> bo'limida hozircha kinolar mavjud emas.\n\n"
            f"<i>Ushbu bo'limga tez orada yangi premyeralar yuklanadi!</i>"
        )
        await render_text_screen(message, text, reply_markup=kb.categories_hub_kb(await db.get_category_counts()))
        return
    has_next = len(doramas) > 8
    curr_doramas = doramas[:8]
    text = f"{ce('film')} <b>{cat_title.upper()} (1-sahifa):</b>"
    markup = kb.doramas_list_kb(curr_doramas, prefix="cat:mini", page=0, has_next=has_next)
    await render_text_screen(message, text, reply_markup=markup)


@router.message(Command("movies", "filmlar"))
async def cmd_category_movies(message: Message):
    cat_title, doramas = await db.get_doramas_by_category("movies", limit=9, offset=0)
    if not doramas:
        text = (
            f"{ce('bell')} <b>{cat_title}</b> bo'limida hozircha kinolar mavjud emas.\n\n"
            f"<i>Ushbu bo'limga tez orada yangi premyeralar yuklanadi!</i>"
        )
        await render_text_screen(message, text, reply_markup=kb.categories_hub_kb(await db.get_category_counts()))
        return
    has_next = len(doramas) > 8
    curr_doramas = doramas[:8]
    text = f"{ce('film')} <b>{cat_title.upper()} (1-sahifa):</b>"
    markup = kb.doramas_list_kb(curr_doramas, prefix="cat:movies", page=0, has_next=has_next)
    await render_text_screen(message, text, reply_markup=markup)





@router.message(Command("search"))

@router.message(F.text.in_(["🔍 Qidirish", "🔍 Qidiruv"]))

async def handle_search_trigger(message: Message, state: FSMContext):

    await state.set_state(BotStates.waiting_for_query)

    text = (

        f"{ce('search')} <b>Qidiruv Rejimi:</b>\n\n"

        f"Dorama nomini yoki uning <b>Kino kodini</b> yozing:\n"

        f"<i>(Masalan: <code>Doktor X</code> yoki <code>101</code>)</i>"

    )

    await message.answer(text, reply_markup=kb.back_to_menu_kb(), parse_mode=ParseMode.HTML)





@router.message(Command("top"))

@router.message(F.text.in_(["🔥 Top Ko'rilganlar", "🔥 Top"]))

async def handle_top_trigger(message: Message, state: FSMContext):

    await state.clear()

    limit = 8

    doramas = await db.get_top_doramas(limit=limit + 1, offset=0)

    has_next = len(doramas) > limit

    curr_list = doramas[:limit]

    text = f"{ce('fire')} <b>Eng Ko'p Ko'rilgan Top Doramalar:</b>"

    markup = kb.doramas_list_kb(curr_list, prefix="menu_top", page=0, has_next=has_next)

    await message.answer(text, reply_markup=markup, parse_mode=ParseMode.HTML)





@router.message(Command("bookmarks"))

@router.message(F.text.in_(["⭐️ Sevimlilarim", "⭐️ Sevimlilar"]))

async def handle_bookmarks_trigger(message: Message, state: FSMContext):

    await state.clear()

    doramas = await db.get_user_bookmarks(message.from_user.id)

    if not doramas:

        await message.answer(

            f"{ce('bookmark')} Sizda hali saqlangan doramalar yo'q.\nDorama kartasidan 'Saqlab qo'yish' tugmasini bosing!",

            reply_markup=kb.back_to_menu_kb(),

            parse_mode=ParseMode.HTML

        )

        return

    text = f"{ce('bookmark')} <b>Sizning Sevimli Doramalaringiz:</b>"

    markup = kb.doramas_list_kb(doramas, prefix="bookmarks", page=0, has_next=False)

    await message.answer(text, reply_markup=markup, parse_mode=ParseMode.HTML)





@router.message(Command("vip"))
@router.message(Command("vip_plans"))
@router.message(F.text.in_(["👑 VIP A'zolik", "VIP A'zolik", "VIP"]))
async def handle_vip_trigger(message: Message, state: FSMContext):
    await state.clear()
    is_promo = await db.is_promo_free_mode()
    if is_promo:
        text = (
            f"{ce('party')} <b>MAXSUS AKSIYA: BARCHA QISMLAR 100% BEPUL!</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{ce('gift')} Hozirda botimizda barcha serial va kinolarning <b>barcha qismlari mutlaqo bepul</b> ochilgan!\n\n"
            f"{ce('check_green')} Do'st taklif qilish shart emas\n"
            f"{ce('check_green')} Hech qanday VIP to'lovi talab qilinmaydi\n"
            f"{ce('check_green')} 1-qismdan oxirgi qismgacha barchasi cheklovsiz ochiq!\n\n"
            f"<i>Botimizdan maroqli foydalaning va sevimli kinolaringizdan zavqlaning! {ce('popcorn')}</i>"
        )
        await message.answer(text, reply_markup=kb.promo_free_kb(), parse_mode=ParseMode.HTML)
        return

    user = await db.get_user(message.from_user.id)
    is_vip = user.get("is_vip") if user else False
    vip_until = user.get("vip_until") if user else None

    vip_status_text = "Oddiy a'zo (Bepul)"
    if is_vip:
        if vip_until:
            vip_status_text = f"{ce('crown')} VIP Faol (Muddati: {vip_until} gacha)"
        else:
            vip_status_text = f"{ce('crown')} Cheksiz (Lifetime) VIP Faol"

    text = (
        f"{ce('diamond')} <b>VIP obuna muddatini tanlang:</b>\n\n"
        f"<blockquote>VIP obunachilar majburiy obunasiz, do'st chaqirmasdan va yopiq dramalarni 1080p Full HD sifatda cheklovsiz ko'radi.</blockquote>\n\n"
        f"{ce('user')} Sizning holatingiz: <b>{vip_status_text}</b>"
    )
    await message.answer(text, reply_markup=kb.vip_plans_kb(), parse_mode=ParseMode.HTML)


def format_flash_promo_content(user_id: int, first_name: str, current_refs: int, remaining_slots: int = 50, winners_count: int = 0) -> str:
    user_ref_link = f"https://t.me/uzkdrama_app?start=ref_{user_id}"

    e_fire = '<tg-emoji emoji-id="5380026930055653272">🔥</tg-emoji>'
    e_vip = '<tg-emoji emoji-id="5379793580187495461">👑</tg-emoji>'
    e_lightning = '<tg-emoji emoji-id="6105092060446986556">⚡️</tg-emoji>'
    e_pin = '<tg-emoji emoji-id="5397782960512444700">📌</tg-emoji>'
    e_chart = '<tg-emoji emoji-id="6032808241891644148">📊</tg-emoji>'
    e_link = '<tg-emoji emoji-id="6105016735310547954">🔗</tg-emoji>'

    if current_refs < 5:
        needed = 5 - current_refs
        status_line = f"Yana {needed} ta qoʻshing va 1 oylik VIP sizniki!"
    elif current_refs < 8:
        needed = 8 - current_refs
        status_line = f"Yana {needed} ta qoʻshing va 2 oylik VIP sizniki!"
    elif current_refs < 10:
        needed = 10 - current_refs
        status_line = f"Yana {needed} ta qoʻshing va 3 oylik VIP sizniki!"
    else:
        status_line = "Siz maksimal VIP darajasiga yetdingiz!"

    winners_text = f"\n🏆 <b>Aksiya orqali VIP olganlar:</b> {winners_count} ta inson!" if winners_count > 0 else ""

    text = (
        f'{e_fire} <b>Faqat 1 kunlik Super Aksiya: Bepul VIP oling!</b>\n\n'
        'Doʻstlaringizni taklif qiling va VIP ga ega boʻling:\n'
        f'<blockquote>{e_vip} <b>5 ta doʻst</b> ➔ 1 oylik VIP\n'
        f'{e_vip} <b>8 ta doʻst</b> ➔ 2 oylik VIP\n'
        f'{e_vip} <b>10 ta doʻst</b> ➔ 3 oylik VIP</blockquote>\n\n'
        f'{e_lightning} <b>Faqat 50 kishiga!</b> (Hozircha 50 tadan {remaining_slots} ta qoldi){winners_text}\n\n'
        f'{e_pin} <b>Shart:</b> Doʻstingiz botga kiradi, kanalga aʼzo boʻladi va xohlagan 1 ta qismni koʻradi.\n\n'
        f'{e_chart} <b>Sizda:</b> {current_refs} ta doʻst | <i>{status_line}</i>\n\n'
        f'{e_link} <b>Sizning shaxsiy havolangiz:</b>\n'
        f'<code>{user_ref_link}</code>'
    )
    return text


@router.callback_query(F.data == "menu_flash_promo")
async def cb_menu_flash_promo(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.answer("Aksiya yakunlandi!", show_alert=True)
    is_admin = is_admin_user(call.from_user.id)
    is_promo = await db.is_promo_free_mode()
    welcome_text = (
        f"{ce('sparkles')} <b>Asosiy menyu</b>\n\n"
        f"Aksiya o'z nihoyasiga yetdi. Dorama va filmlarni qidiruv yoki katalog orqali tomosha qilishingiz mumkin!"
    )
    await render_text_screen(call, welcome_text, reply_markup=kb.main_menu_kb(is_admin=is_admin, is_promo=is_promo))


@router.callback_query(F.data == "promo_check_my_refs")
async def cb_promo_check_my_refs(call: CallbackQuery):
    user_id = call.from_user.id
    user = await db.get_user(user_id)
    current_refs = user.get("referrals_count", 0) if user else 0

    slots_str = await db.get_system_setting("promo_remaining_slots")
    remaining_slots = int(slots_str) if slots_str and slots_str.isdigit() else 50
    winners_str = await db.get_system_setting("promo_winners_count")
    winners_count = int(winners_str) if winners_str and winners_str.isdigit() else 0

    text = format_flash_promo_content(user_id, call.from_user.first_name or "Foydalanuvchi", current_refs, remaining_slots, winners_count)
    try:
        await call.message.edit_text(text, reply_markup=kb.flash_promo_kb(user_id), parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        await safe_answer(call, f"✅ Hisobingiz yangilandi: {current_refs} ta do'st!", show_alert=False)
    except Exception:
        await safe_answer(call, f"Hisobingiz: {current_refs} ta do'st!", show_alert=True)


@router.callback_query(F.data == "menu_vip")
async def cb_menu_vip(call: CallbackQuery, state: FSMContext):
    await state.clear()
    is_promo = await db.is_promo_free_mode()
    if is_promo:
        text = (
            f"{ce('party')} <b>MAXSUS AKSIYA: BARCHA QISMLAR 100% BEPUL!</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{ce('gift')} Hozirda botimizda barcha serial va kinolarning <b>barcha qismlari mutlaqo bepul</b> ochilgan!\n\n"
            f"{ce('check_green')} Do'st taklif qilish shart emas\n"
            f"{ce('check_green')} Hech qanday VIP to'lovi talab qilinmaydi\n"
            f"{ce('check_green')} 1-qismdan oxirgi qismgacha barchasi cheklovsiz ochiq!\n\n"
            f"<i>Botimizdan maroqli foydalaning va sevimli kinolaringizdan zavqlaning! {ce('popcorn')}</i>"
        )
        await render_text_screen(call, text, reply_markup=kb.promo_free_kb())
        await safe_answer(call)
        return

    user = await db.get_user(call.from_user.id)
    is_vip = user.get("is_vip") if user else False
    vip_until = user.get("vip_until") if user else None

    vip_status_text = "Oddiy a'zo (Bepul)"
    if is_vip:
        if vip_until:
            vip_status_text = f"{ce('crown')} VIP Faol (Muddati: {vip_until} gacha)"
        else:
            vip_status_text = f"{ce('crown')} Cheksiz (Lifetime) VIP Faol"

    text = (
        f"{ce('diamond')} <b>VIP obuna muddatini tanlang:</b>\n\n"
        f"<blockquote>VIP obunachilar majburiy obunasiz, do'st chaqirmasdan va yopiq dramalarni 1080p Full HD sifatda cheklovsiz ko'radi.</blockquote>\n\n"
        f"{ce('user')} Sizning holatingiz: <b>{vip_status_text}</b>"
    )
    await render_text_screen(call, text, reply_markup=kb.vip_plans_kb())
    await safe_answer(call)


@router.callback_query(F.data.startswith("buy_vip:"))

async def cb_buy_vip(call: CallbackQuery, state: FSMContext):

    plan_code = call.data.split(":")[1]

    plan = VIP_PLANS.get(plan_code)

    if not plan:

        await safe_answer(call, "Noma'lum tarif!", show_alert=True)

        return



    await state.set_state(VipStates.waiting_for_receipt)

    await state.update_data(plan=plan_code)
    await db.set_pending_receipt(call.from_user.id, plan_code)



    text = (

        f"{ce('card')} <b>TO'LOV MA'LUMOTLARI: {plan['title'].upper()}</b>\n"

        f"━━━━━━━━━━━━━━━━━━\n"

        f"{ce('cash')} To'lov summasi: <b>{plan['price_str']}</b>\n"

        f"{ce('calendar')} Muddat: <b>{plan['days']} kun</b>\n\n"

        f"<b>To'lov usuli:</b>\n"
        f"{ce('card')} <b>Visa / Humo / Uzcard / Click / Payme:</b>\n"
        f"💳 Karta raqami: <code>{html.escape(config.VIP_CARD_NUMBER)}</code>\n"
        f"{ce('user')} Qabul qiluvchi: <b>{html.escape(config.VIP_CARD_HOLDER)}</b>\n\n"

        f"{ce('camera')} <b>QADAMLAR:</b>\n"

        f"1. Yuqoridagi kartaga <b>{plan['price_str']}</b> o'tkazing.\n"

        f"2. To'lov amalga oshirilgan <b>chek skrinshotini</b> yoki PDF hujjatini to'g'ridan-to'g'ri shu yerga yuboring.\n"

        f"3. Chek tekshirilgach, botingizga darhol VIP maqomi faollashadi!\n\n"

        f"<i>Bekor qilish uchun /cancel yozing.</i>"

    )

    await render_text_screen(call, text, reply_markup=kb.back_to_menu_kb())

    await safe_answer(call)





@router.message(VipStates.waiting_for_receipt, F.photo | F.document)
@router.message(StateFilter(None), F.photo | F.document)

async def process_receipt(message: Message, state: FSMContext, bot: Bot):

    data = await state.get_data()

    plan_code = data.get("plan") or await db.get_pending_receipt(message.from_user.id)
    if plan_code not in VIP_PLANS:
        return
    plan = VIP_PLANS[plan_code]

    await state.clear()



    file_id = message.photo[-1].file_id if message.photo else message.document.file_id

    user = message.from_user



    order_id = await db.create_vip_order(

        user_id=user.id,

        plan=plan_code,

        amount=plan["price"],

        receipt_file_id=file_id

    )
    await db.set_pending_receipt(user.id, None)



    user_msg = (

        f"{ce('check_green')} <b>To'lov chekingiz qabul qilindi! (Buyurtma #{order_id})</b>\n\n"

        f"Tanlangan tarif: <b>{plan['title']}</b> ({plan['price_str']})\n"

        f"Administrator chekni tekshirib, tez orada VIP a'zoligingizni yoqadi "

        f"(odatda 5-15 daqiqa ichida).\n\n"

        f"Sabringiz uchun tashakkur! {ce('popcorn')}"

    )




    admin_caption = (

        f"{ce('bell')} <b>YANGI VIP BUYURTMA #{order_id}</b>\n"

        f"━━━━━━━━━━━━━━━━━━\n"

        f"{ce('user')} Foydalanuvchi: <a href='tg://user?id={user.id}'>{html.escape(user.full_name)}</a>\n"

        f"{ce('code')} Telegram ID: <code>{user.id}</code>\n"

        f"{ce('package')} Tarif: <b>{plan['title']}</b>\n"

        f"{ce('cash')} Summa: <b>{plan['price_str']}</b>\n"

        f"{ce('calendar')} Muddat: <b>{plan['days']} kun</b>\n"

        f"━━━━━━━━━━━━━━━━━━\n"

        f"To'lovni tasdiqlaysizmi?"

    )



    admin_markup = kb.admin_order_kb(order_id=order_id, user_id=user.id, days=plan['days'])

    try:

        for admin_id in config.ADMIN_IDS:
            try:
                if message.photo:
                    await bot.send_photo(
                        chat_id=admin_id,
                        photo=file_id,
                        caption=admin_caption,
                        reply_markup=admin_markup,
                        parse_mode=ParseMode.HTML
                    )
                else:
                    await bot.send_document(
                        chat_id=admin_id,
                        document=file_id,
                        caption=admin_caption,
                        reply_markup=admin_markup,
                        parse_mode=ParseMode.HTML
                    )
            except Exception as admin_err:
                logger.warning(f"Admin {admin_id} ga chek yuborishda xatolik: {admin_err}")

    except Exception as e:
        logger.error("Adminga chek yuborishda xatolik: %s", e)
        await message.answer(
            f"Chekingiz #{order_id} raqam bilan saqlandi, lekin adminga xabar yetmadi. Iltimos, buyurtma raqami bilan adminga murojaat qiling.",
            reply_markup=kb.back_to_menu_kb())
    else:
        await message.answer(user_msg, reply_markup=kb.back_to_menu_kb(), parse_mode=ParseMode.HTML)





@router.callback_query(F.data.startswith("submit_receipt:"))

async def cb_submit_receipt(call: CallbackQuery, state: FSMContext):

    plan_code = call.data.split(":")[1]
    if plan_code not in VIP_PLANS:
        await safe_answer(call, "Noma'lum tarif!", show_alert=True)
        return
    await state.set_state(VipStates.waiting_for_receipt)
    await state.update_data(plan=plan_code)
    await db.set_pending_receipt(call.from_user.id, plan_code)

    text = (

        f"{ce('camera')} Iltimos, to'lov amalga oshirilgan <b>chek skrinshotini (rasm)</b> yoki PDF hujjatini shu yerga yuboring:\n\n"

        f"<i>Bekor qilish uchun /cancel deb yozing.</i>"

    )

    await render_text_screen(call, text, reply_markup=kb.back_to_menu_kb())

    await safe_answer(call)





@router.message(VipStates.waiting_for_receipt, F.text)

async def process_receipt_text_guide(message: Message, state: FSMContext):
    if (message.text or "").strip().lower() == "/cancel":
        await db.set_pending_receipt(message.from_user.id, None)
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=kb.back_to_menu_kb())
        return

    if message.text.startswith("/"):

        return

    await message.answer(

        f"{ce('bell')} Iltimos, to'lov tasdiqlanishi uchun <b>chek skrinshotini (rasm)</b> yoki PDF faylini yuboring.\n"

        f"Bekor qilish uchun /cancel deb yozing.",

        reply_markup=kb.back_to_menu_kb(),

        parse_mode=ParseMode.HTML

    )





@router.message(Command("orders"))
async def pending_vip_orders(message: Message, bot: Bot):
    if not is_admin_user(message.from_user.id):
        return
    orders = await db.get_pending_vip_orders()
    if not orders:
        await message.answer("Kutilayotgan VIP buyurtmalar yo'q.")
        return
    await message.answer(f"Kutilayotgan buyurtmalar: {len(orders)} ta.")
    for order in orders:
        plan = VIP_PLANS.get(order["plan"])
        if not plan:
            continue
        caption = (f"<b>VIP buyurtma #{order['id']}</b>\n"
                   f"Foydalanuvchi: <code>{order['user_id']}</code>\n"
                   f"Tarif: {html.escape(plan['title'])} — {html.escape(plan['price_str'])}")
        markup = kb.admin_order_kb(order['id'], order['user_id'], plan['days'])
        try:
            await bot.send_photo(message.chat.id, order['receipt_file_id'], caption=caption, reply_markup=markup)
        except TelegramBadRequest:
            try:
                await bot.send_document(message.chat.id, order['receipt_file_id'], caption=caption, reply_markup=markup)
            except Exception:
                logger.exception("Buyurtma chekini qayta ko'rsatib bo'lmadi: %s", order['id'])
                await message.answer(caption + "\nChekni ochib bo'lmadi.", reply_markup=markup)


@router.callback_query(F.data.startswith("admin_approve:"))

async def cb_admin_approve(call: CallbackQuery, bot: Bot):

    if not is_admin_user(call.from_user.id):

        await safe_answer(call, "Siz admin emassiz!", show_alert=True)

        return



    parts = call.data.split(":")

    order_id = int(parts[1])

    target_user_id = int(parts[2])

    days = int(parts[3])



    result = await db.resolve_vip_order(order_id, True, VIP_PLANS)
    if result is None:
        await safe_answer(call, "Buyurtma topilmadi yoki avval ko'rib chiqilgan.", show_alert=True)
        return
    target_user_id, days = result



    try:

        await bot.send_message(

            chat_id=target_user_id,

            text=(

                f"{ce('party')} <b>TABRIKLAYMIZ! VIP A'ZOLIK FAOLLASHTIRILDI!</b>\n\n"

                f"{ce('crown')} Sizga <b>{days} kunlik</b> to'liq VIP ruxsati berildi.\n"

                f"Endi botdagi barcha yangi qismlarni hech qanday to'siqsiz, "

                f"1080p Full HD sifatda tomosha qilishingiz mumkin! {ce('popcorn')}"

            ),

            reply_markup=kb.back_to_menu_kb(),

            parse_mode=ParseMode.HTML

        )

    except Exception as e:

        logger.warning(f"Foydalanuvchiga VIP ochilganini yuborishda xatolik: {e}")



    status_suffix = f"{ce('check_green')} <b>BUYURTMA #{order_id} TASDIQLANDI! (+{days} kun VIP berildi)</b>"
    try:
        if call.message.photo or call.message.document:
            caption_base = call.message.caption or ""
            await call.message.edit_caption(
                caption=f"{caption_base}\n\n{status_suffix}",
                reply_markup=None,
                parse_mode=ParseMode.HTML,
            )
        else:
            text_base = call.message.text or ""
            await call.message.edit_text(
                text=f"{text_base}\n\n{status_suffix}",
                reply_markup=None,
                parse_mode=ParseMode.HTML,
            )
    except TelegramBadRequest as e:
        logger.debug(f"cb_admin_approve message edit skipped: {e}")

    await safe_answer(call, "VIP muvaffaqiyatli berildi!", show_alert=True)





@router.callback_query(F.data.startswith("admin_reject:"))

async def cb_admin_reject(call: CallbackQuery, bot: Bot):

    if not is_admin_user(call.from_user.id):

        await safe_answer(call, "Siz admin emassiz!", show_alert=True)

        return



    parts = call.data.split(":")

    order_id = int(parts[1])

    target_user_id = int(parts[2])



    result = await db.resolve_vip_order(order_id, False, VIP_PLANS)
    if result is None:
        await safe_answer(call, "Buyurtma topilmadi yoki avval ko'rib chiqilgan.", show_alert=True)
        return
    target_user_id, _ = result



    try:

        await bot.send_message(

            chat_id=target_user_id,

            text=(

                f"{ce('cross_red')} <b>To'lov chekingiz tasdiqlanmadi (Buyurtma #{order_id}).</b>\n\n"

                f"Chek noto'g'ri yuborilgan yoki to'lov hisobga kelib tushmagan bo'lishi mumkin.\n"

                f"Savollaringiz bo'lsa adminga murojaat qiling."

            ),

            reply_markup=kb.back_to_menu_kb(),

            parse_mode=ParseMode.HTML

        )

    except Exception as e:

        logger.warning(f"Foydalanuvchiga rad etilganini yuborishda xatolik: {e}")



    reject_suffix = f"{ce('cross_red')} <b>BUYURTMA #{order_id} RAD ETILDI.</b>"
    try:
        if call.message.photo or call.message.document:
            caption_base = call.message.caption or ""
            await call.message.edit_caption(
                caption=f"{caption_base}\n\n{reject_suffix}",
                reply_markup=None,
                parse_mode=ParseMode.HTML,
            )
        else:
            text_base = call.message.text or ""
            await call.message.edit_text(
                text=f"{text_base}\n\n{reject_suffix}",
                reply_markup=None,
                parse_mode=ParseMode.HTML,
            )
    except TelegramBadRequest as e:
        logger.debug(f"cb_admin_reject message edit skipped: {e}")

    await safe_answer(call, "Buyurtma rad etildi.", show_alert=True)





# ---------------------------------------------------------------------------

# Admin Panel & Ommaviy Xabar (Broadcast)

# ---------------------------------------------------------------------------



@router.message(Command("ongoing"))

@router.callback_query(F.data == "admin_ongoing_list")

async def handle_admin_ongoing_list(event: Message | CallbackQuery):

    user_id = event.from_user.id

    if not is_admin_user(user_id):

        if isinstance(event, CallbackQuery):

            await event.answer("Siz admin emassiz!", show_alert=True)

        else:

            await event.answer(f"{ce('warning')} Siz admin emassiz!")

        return



    doramas = await db.get_ongoing_doramas()

    if not doramas:

        text = (

            f"{ce('bell')} <b>Hozirda davom etayotgan (Ongoing) seriallar yo'q.</b>\n\n"

            f"Barcha seriallar to'liq tugallangan."

        )

        await render_text_screen(event, text, reply_markup=kb.admin_panel_kb())

        if isinstance(event, CallbackQuery):

            await event.answer()

        return



    text = (

        f"{ce('green_circle')} <b>DAVOM ETAYOTGAN (ONGOING) SERIALlar:</b>\n"

        f"━━━━━━━━━━━━━━━━━━\n"

        f"Hozirda <b>{len(doramas)} ta</b> serial faol davom etmoqda:\n\n"

    )

    for i, d in enumerate(doramas, 1):

        text += (

            f"<b>{i}. [{d['code']}] {html.escape(str(d.get('title', '')))}</b>\n"

            f"   └ {ce('tray')} Yuklangan: <b>{d['uploaded_episodes']} ta</b> qism\n"

        )



    text += (

        f"\n━━━━━━━━━━━━━━━━━━\n"

        f"💡 <i>Yangi qism chiqqanda, menga serial kodi va Telegram linklarini bersangiz, darhol yangi qismlarni qo'shib qo'yaman!</i>"

    )



    markup = kb.ongoing_doramas_kb(doramas)

    await render_text_screen(event, text, reply_markup=markup)

    if isinstance(event, CallbackQuery):

        await event.answer()


@router.message(Command("autopilot"))
@router.callback_query(F.data == "admin_autopilot_status")
async def handle_admin_autopilot(event: Message | CallbackQuery):
    user_id = event.from_user.id
    if not is_admin_user(user_id):
        if isinstance(event, CallbackQuery):
            await event.answer("Siz admin emassiz!", show_alert=True)
        else:
            await event.answer(f"{ce('warning')} Siz admin emassiz!")
        return

    log_path = os.path.join(config.BASE_DIR, "scripts", "autopilot.log")
    recent_lines = []
    if os.path.exists(log_path):
        try:
            with open(log_path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
                for l in reversed(lines):
                    clean_l = l.strip()
                    if any(k in clean_l for k in ["DETECTED:", "Created NEW", "Ingested", "Delivered admin notification"]):
                        parts = clean_l.split(" [INFO] ")
                        time_part = parts[0][11:19] if len(parts) > 1 else ""
                        msg_part = parts[1] if len(parts) > 1 else clean_l
                        recent_lines.append(f"⏱ <code>{time_part}</code> {html.escape(msg_part[:85])}")
                    if len(recent_lines) >= 5:
                        break
        except Exception:
            pass

    log_summary = "\n".join(recent_lines) if recent_lines else "<i>Hozircha yangi qismlar qayd etilmadi.</i>"

    text = (
        f"{ce('sparkles')} <b>AVTOPILOT XIZMATI VA JURNALI</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"⚡ <b>Holati:</b> 🟢 <b>FAOL (LIVE MONITORING)</b>\n"
        f"📡 <b>Kuzatilayotgan donorlar:</b> 88 ta Kdrama kanali\n"
        f"💾 <b>Xotira sarfi:</b> 0 KB (Bulut forward)\n"
        f"🌐 <b>Internet sarfi:</b> 0 MB\n"
        f"🔔 <b>Xabarnoma:</b> Telegramingizga to'g'ridan-to'g'ri ulandi\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📋 <b>So'nggi harakatlar:</b>\n"
        f"{log_summary}\n\n"
        f"💡 <i>Yangi qism chiqqanda, avtopilot omborga joylab sizga darhol hisobot yuboradi.</i>"
    )

    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Yangilash", callback_data="admin_autopilot_status")],
        [InlineKeyboardButton(text="🔙 Admin Panel", callback_data="menu_admin")]
    ])
    await render_text_screen(event, text, reply_markup=markup)
    if isinstance(event, CallbackQuery):
        await event.answer()


@router.message(F.chat.type == "private", F.video | (F.document & F.document.mime_type.startswith("video/")))
async def handle_admin_direct_video_drop(message: Message, bot: Bot):
    if not is_admin_user(message.from_user.id):
        return
    try:
        fwd = await message.copy_to(chat_id=config.STORAGE_CHANNEL_ID)
        await message.reply(
            f"⚡ <b>Video 'Dramalar' omboriga joylandi! (ID: {fwd.message_id})</b>\n\n"
            f"Avtopilot uni bir necha soniyada aniqlab, dorama va qismini botga ulaydi...",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        await message.reply(f"❌ Xatolik yuz berdi: {e}")


@router.message(Command("admin"))

@router.callback_query(F.data == "menu_admin")

async def admin_panel_handler(event: Message | CallbackQuery, state: FSMContext):

    await state.clear()

    user_id = event.from_user.id

    if not is_admin_user(user_id):

        if isinstance(event, CallbackQuery):

            await event.answer("Siz admin emassiz!", show_alert=True)

        else:

            await event.answer(f"{ce('warning')} Siz admin emassiz!")

        return



    stats = await db.get_stats()

    text = (

        f"{ce('crown')} <b>ADMIN BOSHQARUV PANELI:</b>\n"

        f"━━━━━━━━━━━━━━━━━━\n"

        f"{ce('sparkles')} <b>Foydalanuvchilar:</b> {stats['total_users']:,} ta (Bugun: +{stats['today_users']})\n"

        f"{ce('film')} <b>Doramalar:</b> {stats['total_doramas']} ta\n"

        f"{ce('tv')} <b>Yuklangan qismlar:</b> {stats['total_episodes']} ta\n"

        f"━━━━━━━━━━━━━━━━━━"

    )



    promo_status = await db.get_promo_status()
    st_text = f"{ce('green_circle')} FAOL (Barcha qismlar bepul)" if promo_status["is_active"] else f"{ce('red_circle')} O'CHIRILGAN (VIP talab qilinadi)"
    text += f"\n🎁 <b>Aksiya Rejimi:</b> {st_text} ({promo_status['user_count']}/{promo_status['min_users']} ta)\n\nQuyidagi amallardan birini tanlang:"
    await render_text_screen(event, text, reply_markup=kb.admin_panel_kb(promo_info=promo_status))

    if isinstance(event, CallbackQuery):

        await event.answer()





@router.message(Command("setvip"))

async def handle_set_vip_command(message: Message):

    user_id = message.from_user.id

    if not is_admin_user(user_id):

        return



    parts = (message.text or "").split()

    if len(parts) == 1:

        await db.grant_vip(user_id, days=3650)

        await message.answer(

            f"{ce('crown')} <b>Sizga (Admin) cheksiz VIP maqomi faollashtirildi!</b>\n"

            f"Barcha serial va kino qismlari siz uchun 100% cheklovlarsiz ochildi."

        )

        return



    target_id_str = parts[1]

    days = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 30



    if not target_id_str.isdigit():

        await message.answer(f"{ce('warning')} Format noto'g'ri! Masalan: <code>/setvip 123456789 30</code>")

        return



    target_id = int(target_id_str)

    await db.grant_vip(target_id, days=days)

    await message.answer(

        f"{ce('check_green')} <b>Foydalanuvchi <code>{target_id}</code> uchun {days} kunlik VIP berildi!</b>"

    )


# ==============================================================================
# Admin /view Foydalanuvchilar Monitoringi & Boshqaruvi
# ==============================================================================

async def render_admin_users_view(event: TelegramObject, filter_type: str = "active", page: int = 0):
    """Admin /view ro'yxat ekranini chizish."""
    per_page = 8
    users, total_users = await db.get_admin_users_view(filter_type=filter_type, page=page, per_page=per_page)

    cat_titles = {
        "active": "🔥 Eng ko'p dorama ko'rganlar (Faollar)",
        "recent": "👥 Eng so'nggi qo'shilgan a'zolar",
        "refs": "🚀 Eng ko'p do'st taklif qilganlar (Top Ref)",
        "vip": "👑 Barcha VIP a'zolar"
    }
    cat_name = cat_titles.get(filter_type, "Foydalanuvchilar")
    total_pages = max(1, (total_users + per_page - 1) // per_page)

    text = (
        f"👥 <b>FOYDALANUVCHILAR MONITORINGI (/view)</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"📊 Jami a'zolar: <b>{total_users} ta</b>\n"
        f"📌 Toifa: <b>{cat_name}</b>\n"
        f"📄 Sahifa: <b>{page + 1} / {total_pages}</b>\n\n"
        f"👇 <i>Foydalanuvchi tugmasini bosing — u haqidagi to'liq profil, botni qancha ishlatgani va ko'rgan seriallari chiqadi:</i>"
    )

    keyboard = kb.build_admin_users_view_kb(users, filter_type, page, total_users, per_page=per_page)
    await render_text_screen(event, text, reply_markup=keyboard)


async def render_admin_user_card(event: TelegramObject, target_id: int, filter_type: str = "active", page: int = 0):
    """Bitta foydalanuvchining to'liq profil kartochkasini chizish."""
    profile = await db.get_admin_user_profile(target_id)
    if not profile:
        if isinstance(event, CallbackQuery):
            await event.answer("Foydalanuvchi bazadan topilmadi!", show_alert=True)
        elif isinstance(event, Message):
            await event.answer("Foydalanuvchi topilmadi.")
        return

    fname = html.escape(profile.get("first_name") or "Nomaʼlum")
    uname = f"@{profile['username']}" if profile.get("username") else "<i>Mavjud emas</i>"
    premium = "Ha ⭐" if profile.get("is_premium") else "Yo'q"
    joined = profile.get("joined_at") or "Nomaʼlum"
    last_act = profile.get("last_active_at") or "Nomaʼlum"

    # VIP Status
    is_vip = bool(profile.get("is_vip"))
    if is_vip:
        until_val = profile.get("vip_until")
        if until_val:
            days_left = 0
            try:
                exp_dt = datetime.fromisoformat(str(until_val))
                days_left = max(0, (exp_dt - datetime.now()).days)
            except Exception:
                pass
            vip_text = f"🟢 <b>Faol</b> (Muddati: <code>{until_val}</code> — <b>{days_left} kun qoldi</b>)"
        else:
            vip_text = "🟢 <b>Cheksiz VIP (Lifetime)</b>"
    else:
        vip_text = "🔴 <b>Faol emas</b> (Oddiy a'zo)"

    # Inviter
    inviter = profile.get("inviter")
    if inviter:
        inv_name = html.escape(inviter.get("first_name") or "Foydalanuvchi")
        inv_un = f"@{inviter['username']}" if inviter.get("username") else f"ID: {inviter['tg_id']}"
        inviter_text = f"<b>{inv_name}</b> (<code>{inv_un}</code>)"
    else:
        inviter_text = "— <i>O'zi kirgan (Organik)</i>"

    # History lines
    history_list = profile.get("history") or []
    if history_list:
        h_lines = []
        for h in history_list:
            d_title = html.escape(str(h.get("dorama_title") or "Dorama"))
            ep = h.get("last_episode") or 1
            h_lines.append(f"• 🎬 <b>{d_title}</b> ➔ <b>{ep}-qism</b>")
        history_text = "\n".join(h_lines)
    else:
        history_text = "<i>Hali birorta dorama ko'rilmagan</i>"

    text = (
        f"👤 <b>FOYDALANUVCHI PROFILI & STATISTIKASI</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🆔 <b>Telegram ID:</b> <code>{profile['tg_id']}</code>\n"
        f"👤 <b>Ismi:</b> <b>{fname}</b>\n"
        f"🔗 <b>Username:</b> {uname}\n"
        f"⭐ <b>TG Premium:</b> {premium}\n"
        f"📅 <b>Ro'yxatdan o'tgan:</b> <code>{joined}</code>\n"
        f"⚡️ <b>Oxirgi faolligi:</b> <code>{last_act}</code>\n\n"
        f"👑 <b>VIP MAQOMI:</b>\n"
        f"{vip_text}\n\n"
        f"📊 <b>BOTDAN FOYDALANISH HAJMI:</b>\n"
        f"🎬 <b>Ko'rgan doramalari:</b> <b>{profile.get('watch_count', 0)} ta</b> dorama\n"
        f"📌 <b>Xatcho'p (Saqlaganlari):</b> <b>{profile.get('bookmarks_count', 0)} ta</b>\n"
        f"👥 <b>Taklif qilgan do'stlari:</b> <b>{profile.get('referrals_count', 0)} ta</b>\n"
        f"🤝 <b>Kim taklif qilgan:</b> {inviter_text}\n\n"
        f"📜 <b>Oxirgi ko'rgan doramalari:</b>\n"
        f"{history_text}\n"
        f"━━━━━━━━━━━━━━━━━━"
    )

    keyboard = kb.build_admin_user_card_kb(profile, filter_type=filter_type, page=page)
    await render_text_screen(event, text, reply_markup=keyboard)


@router.message(Command("view"))
async def handle_view_command(message: Message):
    """Admin /view buyrug'i - foydalanuvchilar ro'yxati yoki ID/username bo'yicha profil."""
    user_id = message.from_user.id
    if not is_admin_user(user_id):
        return

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) > 1:
        query = parts[1].strip()
        matched = await db.search_admin_users(query, limit=1)
        if matched:
            await render_admin_user_card(message, matched[0]["tg_id"], filter_type="active", page=0)
            return
        await message.answer(f"🔍 <code>{html.escape(query)}</code> bo'yicha foydalanuvchi topilmadi. Ro'yxat ochilmoqda...")

    await render_admin_users_view(message, filter_type="active", page=0)


@router.callback_query(F.data.startswith("aview_f:"))
async def cb_aview_filter(call: CallbackQuery):
    """Toifani almashtirish (active, recent, refs, vip)."""
    user_id = call.from_user.id
    if not is_admin_user(user_id):
        await call.answer("Ruxsat berilmagan!", show_alert=True)
        return

    try:
        _, ftype, page_str = call.data.split(":")
        page = max(0, int(page_str))
    except (ValueError, IndexError):
        await safe_answer(call, "Noto'g'ri filtr so'rovi!", show_alert=True)
        return
    await render_admin_users_view(call, filter_type=ftype, page=page)
    await call.answer()


@router.callback_query(F.data.startswith("aview_p:"))
async def cb_aview_page(call: CallbackQuery):
    """Sahifalash (pagination)."""
    user_id = call.from_user.id
    if not is_admin_user(user_id):
        await call.answer("Ruxsat berilmagan!", show_alert=True)
        return

    try:
        _, ftype, page_str = call.data.split(":")
        page = max(0, int(page_str))
    except (ValueError, IndexError):
        await safe_answer(call, "Noto'g'ri sahifa so'rovi!", show_alert=True)
        return
    await render_admin_users_view(call, filter_type=ftype, page=page)
    await call.answer()


@router.callback_query(F.data == "aview_noop")
async def cb_aview_noop(call: CallbackQuery):
    """Bo'sh tugma bosilganda."""
    await call.answer()


@router.callback_query(F.data.startswith("aview_u:"))
async def cb_aview_user(call: CallbackQuery):
    """Bitta foydalanuvchi profiliga o'tish."""
    user_id = call.from_user.id
    if not is_admin_user(user_id):
        await call.answer("Ruxsat berilmagan!", show_alert=True)
        return

    try:
        _, target_id_str, ftype, page_str = call.data.split(":")
        target_id = int(target_id_str)
        page = max(0, int(page_str))
    except (ValueError, IndexError):
        await safe_answer(call, "Noto'g'ri foydalanuvchi so'rovi!", show_alert=True)
        return
    await render_admin_user_card(call, target_id, filter_type=ftype, page=page)
    await call.answer()


@router.callback_query(F.data.startswith("aview_vip:"))
async def cb_aview_grant_vip(call: CallbackQuery):
    """User profilidan to'g'ridan-to'g'ri VIP berish."""
    user_id = call.from_user.id
    if not is_admin_user(user_id):
        await call.answer("Ruxsat berilmagan!", show_alert=True)
        return

    try:
        _, target_id_str, days_str, ftype, page_str = call.data.split(":")
        target_id = int(target_id_str)
        days = int(days_str)
        page = max(0, int(page_str))
    except (ValueError, IndexError):
        await safe_answer(call, "Noto'g'ri VIP so'rovi!", show_alert=True)
        return

    await db.grant_vip(target_id, days=days)
    await call.answer(f"👑 Foydalanuvchiga {days} kunlik VIP berildi!", show_alert=True)
    await render_admin_user_card(call, target_id, filter_type=ftype, page=page)


@router.callback_query(F.data.startswith("aview_unvip:"))
async def cb_aview_revoke_vip(call: CallbackQuery):
    """User profilidan VIP maqomini bekor qilish."""
    user_id = call.from_user.id
    if not is_admin_user(user_id):
        await call.answer("Ruxsat berilmagan!", show_alert=True)
        return

    try:
        _, target_id_str, ftype, page_str = call.data.split(":")
        target_id = int(target_id_str)
        page = max(0, int(page_str))
    except (ValueError, IndexError):
        await safe_answer(call, "Noto'g'ri VIP bekor qilish so'rovi!", show_alert=True)
        return

    await db.revoke_vip(target_id)
    await call.answer("🚫 VIP maqomi bekor qilindi!", show_alert=True)
    await render_admin_user_card(call, target_id, filter_type=ftype, page=page)


@router.callback_query(F.data.startswith("aview_msg:"))
async def cb_aview_msg_prompt(call: CallbackQuery, state: FSMContext):
    """Userga shaxsiy xabar yuborishni boshlash."""
    user_id = call.from_user.id
    if not is_admin_user(user_id):
        await call.answer("Ruxsat berilmagan!", show_alert=True)
        return

    parsed = _parse_cb_ints(call.data, 1)
    if not parsed:
        await safe_answer(call, "Noto'g'ri foydalanuvchi ID!", show_alert=True)
        return
    target_id = parsed[0]
    await state.update_data(direct_msg_target_id=target_id)
    await state.set_state(BotStates.waiting_for_direct_user_msg)

    cancel_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"aview_u:{target_id}:active:0")]
    ])
    await call.message.answer(
        f"✉️ <b>Foydalanuvchi <code>{target_id}</code> ga xabar yuborish</b>\n\n"
        f"Xabar matnini yozib yuboring (bot orqali unga yetkaziladi):",
        parse_mode=ParseMode.HTML,
        reply_markup=cancel_kb
    )
    await call.answer()


@router.message(BotStates.waiting_for_direct_user_msg)
async def process_direct_user_msg(message: Message, state: FSMContext, bot: Bot):
    """Admin yozgan xabarni userga yetkazish."""
    if not is_admin_user(message.from_user.id):
        await state.clear()
        return
    data = await state.get_data()
    target_id = data.get("direct_msg_target_id")
    await state.clear()

    if not target_id:
        await message.answer("Xatolik: User ID topilmadi.")
        return

    msg_text = (
        f"🔔 <b>ADMINISTRATSIYADAN XABAR:</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{html.escape(message.text or '')}\n"
        f"━━━━━━━━━━━━━━━━━━"
    )
    try:
        await bot.send_message(chat_id=target_id, text=msg_text, parse_mode=ParseMode.HTML)
        await message.answer(f"✅ Xabar <code>{target_id}</code> ga muvaffaqiyatli yetkazildi!")
    except Exception as e:
        await message.answer(f"❌ Xabarni yuborib bo'lmadi: {html.escape(str(e))}")

    await render_admin_user_card(message, target_id, filter_type="active", page=0)


@router.callback_query(F.data == "aview_search")
async def cb_aview_search_prompt(call: CallbackQuery, state: FSMContext):
    """User qidirish rejimini faollashtirish."""
    user_id = call.from_user.id
    if not is_admin_user(user_id):
        await call.answer("Ruxsat berilmagan!", show_alert=True)
        return

    await state.set_state(BotStates.waiting_for_user_search)
    cancel_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="aview_f:active:0")]
    ])
    await call.message.answer(
        "🔍 <b>Foydalanuvchi qidirish</b>\n\n"
        "Foydalanuvchining <b>Telegram ID</b> raqamini yoki <b>username</b>'ini yuboring:",
        parse_mode=ParseMode.HTML,
        reply_markup=cancel_kb
    )
    await call.answer()


@router.message(BotStates.waiting_for_user_search)
async def process_user_search(message: Message, state: FSMContext):
    """Qidiruv natijalarini ko'rsatish."""
    if not is_admin_user(message.from_user.id):
        await state.clear()
        return
    await state.clear()
    query = (message.text or "").strip()
    matched = await db.search_admin_users(query, limit=8)

    if not matched:
        cancel_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Ro'yxatga qaytish", callback_data="aview_f:active:0")]
        ])
        await message.answer(f"🔍 <code>{html.escape(query)}</code> bo'yicha hech kim topilmadi.", parse_mode=ParseMode.HTML, reply_markup=cancel_kb)
        return

    if len(matched) == 1:
        await render_admin_user_card(message, matched[0]["tg_id"], filter_type="active", page=0)
        return

    # Ko'p natija chiqsa tanlash uchun ro'yxat
    builder = InlineKeyboardBuilder()
    for u in matched:
        fname = (u.get("first_name") or "User")[:14]
        uname = f"@{u['username']}" if u.get("username") else f"ID:{u['tg_id']}"
        builder.row(InlineKeyboardButton(text=f"👤 {fname} ({uname})", callback_data=f"aview_u:{u['tg_id']}:active:0"))
    builder.row(InlineKeyboardButton(text="🔙 Ro'yxatga qaytish", callback_data="aview_f:active:0"))

    await message.answer(
        f"🔍 <b>Qidiruv natijalari ({len(matched)} ta topildi):</b>\n\nQuyidagilardan birini tanlang:",
        parse_mode=ParseMode.HTML,
        reply_markup=builder.as_markup()
    )





@router.message(Command("myvip"))

async def handle_my_vip_command(message: Message):

    user = await db.get_user(message.from_user.id)

    if user and user.get("is_vip") in (1, "1", True):

        until = user.get("vip_until") or "Cheksiz (Lifetime)"

        await message.answer(

            f"{ce('crown')} <b>Sizning VIP maqomingiz: FAOLLASHTIRILGAN!</b>\n\n"

            f"{ce('calendar')} Amal qilish muddati: <b>{until}</b>\n"

            f"{ce('sparkles')} Barcha qismlar qulflarsiz, do'st taklif qilmasdan ochiq."

        )

    else:

        await message.answer(

            f"{ce('lock')} <b>Sizda hozircha VIP a'zolik yo'q.</b>\n\n"

            f"VIP a'zolik olish uchun menyudagi <b>VIP A'zolik</b> tugmasidan foydalanishingiz mumkin."

        )





@router.callback_query(F.data == "admin_broadcast")

async def cb_admin_broadcast(call: CallbackQuery, state: FSMContext):

    if not is_admin_user(call.from_user.id):

        return

    await state.set_state(BotStates.waiting_for_broadcast)

    text = (

        f"{ce('broadcast')} <b>OMMAVIY XABAR YUBORISH:</b>\n\n"

        f"Barcha foydalanuvchilarga yubormoqchi bo'lgan xabaringizni (matn, rasm yoki video) bu yerga yuboring.\n"

        f"Bekor qilish uchun /cancel deb yozing."

    )

    await render_text_screen(call, text, reply_markup=kb.back_to_menu_kb())

    await safe_answer(call)





@router.message(Command("cancel"))

async def cmd_cancel(message: Message, state: FSMContext):
    await db.set_pending_receipt(message.from_user.id, None)

    await state.clear()

    await message.answer("Amal bekor qilindi.", reply_markup=kb.main_menu_kb(is_admin=is_admin_user(message.from_user.id)))





@router.message(BotStates.waiting_for_broadcast)

async def process_broadcast(message: Message, state: FSMContext, bot: Bot):

    if not is_admin_user(message.from_user.id):

        return



    await state.clear()

    user_ids = await db.get_all_user_ids()

    status_msg = await message.answer(f"{ce('loading')} Ommaviy xabar yuborilmoqda ({len(user_ids)} kishiga)...")



    sent = 0

    failed = 0



    for uid in user_ids:
        for _attempt in range(2):
            try:
                await message.copy_to(chat_id=uid)
                sent += 1
                await asyncio.sleep(0.04)  # Telegram limitiga tushmaslik uchun
                break
            except TelegramRetryAfter as e:
                await asyncio.sleep(e.retry_after + 0.5)
            except Exception:
                failed += 1
                break
        else:
            failed += 1

    report = (
        f"{ce('check_green')} <b>Ommaviy xabar yakunlandi!</b>\n\n"
        f"{ce('mailbox')} Yuborildi: <b>{sent}</b> ta\n"
        f"{ce('cross_red')} Yetib bormadi (sabablar turlicha bo'lishi mumkin): <b>{failed}</b> ta"
    )
    try:
        await status_msg.edit_text(report, parse_mode=ParseMode.HTML)
    except Exception:
        await message.answer(report, parse_mode=ParseMode.HTML)







@router.message(Command("promo"))
async def handle_promo_command(message: Message):
    if not is_admin_user(message.from_user.id):
        return
    parts = (message.text or "").split()
    if len(parts) > 1:
        arg = parts[1].lower()
        if arg in ("on", "yoq", "1"):
            await db.set_system_setting("promo_free_override", "1")
            await message.answer(f"{ce('check_green')} <b>Aksiya rejimi majburiy YOQILDI (Barcha qismlar 100% bepul)!</b>")
        elif arg in ("off", "ochir", "0"):
            await db.set_system_setting("promo_free_override", "0")
            await message.answer(f"{ce('cross_red')} <b>Aksiya rejimi O'CHIRILDI (VIP va do'st chaqirish paywall yoqildi)!</b>")
        elif arg in ("auto", "avto"):
            await db.set_system_setting("promo_free_override", "auto")
            await message.answer(f"{ce('sparkles')} <b>Aksiya rejimi AVTO rejimga o'tkazildi (100+ odamgacha bepul)!</b>")
        elif arg.isdigit():
            await db.set_system_setting("min_users_for_vip", arg)
            await message.answer(f"{ce('target')} <b>VIP yoqilish chegarasi {arg} ta foydalanuvchiga o'zgartirildi!</b>")
    else:
        st = await db.get_promo_status()
        st_text = f"{ce('green_circle')} FAOL (Barcha qismlar bepul)" if st["is_active"] else f"{ce('red_circle')} O'CHIRILGAN (VIP talab qilinadi)"
        await message.answer(
            f"{ce('diamond')} <b>AKSIYA REJIMI STATISTIKASI:</b>\n\n"
            f"Holati: <b>{st_text}</b>\n"
            f"Rejim: <code>{st['override']}</code> (auto / on / off)\n"
            f"Foydalanuvchilar: <b>{st['user_count']} / {st['min_users']} ta</b>\n\n"
            f"<i>Boshqarish buyruqlari:</i>\n"
            f"• <code>/promo auto</code> — 100+ odamgacha avtomat bepul\n"
            f"• <code>/promo on</code> — majburiy doimiy bepul\n"
            f"• <code>/promo off</code> — VIP paywallni darhol yoqish\n"
            f"• <code>/promo 150</code> — chegarani 150 ta odamga oshirish"
        )


@router.callback_query(F.data == "admin_toggle_promo")
async def cb_admin_toggle_promo(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    st = await db.get_promo_status()
    new_override = "0" if st["is_active"] else "1"
    await db.set_system_setting("promo_free_override", new_override)
    updated = await db.get_promo_status()
    alert = "Bepul aksiya yoqildi! (Barcha qismlar bepul)" if updated["is_active"] else "VIP paywall yoqildi!"
    await safe_answer(call, alert, show_alert=True)
    
    stats = await db.get_stats()
    st_text = f"{ce('green_circle')} FAOL (Barcha qismlar bepul)" if updated["is_active"] else f"{ce('red_circle')} O'CHIRILGAN (VIP talab qilinadi)"
    text = (
        f"{ce('crown')} <b>ADMIN BOSHQARUV PANELI:</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{ce('sparkles')} <b>Foydalanuvchilar:</b> {stats['total_users']:,} ta (Bugun: +{stats['today_users']})\n"
        f"{ce('film')} <b>Doramalar:</b> {stats['total_doramas']} ta\n"
        f"{ce('tv')} <b>Yuklangan qismlar:</b> {stats['total_episodes']} ta\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{ce('gift')} <b>Aksiya Rejimi:</b> {st_text} ({updated['user_count']}/{updated['min_users']} ta)\n\n"
        f"Quyidagi amallardan birini tanlang:"
    )
    await render_text_screen(call, text, reply_markup=kb.admin_panel_kb(promo_info=updated))


@router.callback_query(F.data == "admin_broadcast_promo")
async def cb_admin_broadcast_promo(call: CallbackQuery, bot: Bot):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    await safe_answer(call, "Aksiya tarqatish xavfsizlik maqsadida to'xtatildi!", show_alert=True)
    await call.message.answer(f"{ce('warning')} <b>Aksiya tarqatish bekor qilindi.</b>")
    return


@router.message(Command("reward_promo", "promo_reward", "finish_promo"))
async def cmd_admin_reward_promo(message: Message, bot: Bot):
    """Admin buyrug'i: Ilk 100 ta foydalanuvchiga 3 oylik VIP beradi, aksiyani to'xtatadi va xabar yuboradi."""
    await execute_promo_reward(message, bot)


@router.callback_query(F.data == "admin_reward_promo_3m")
async def cb_admin_reward_promo_3m(call: CallbackQuery, bot: Bot):
    await execute_promo_reward(call, bot)


async def execute_promo_reward(event: Message | CallbackQuery, bot: Bot):
    user_id = event.from_user.id
    if not is_admin_user(user_id):
        if isinstance(event, CallbackQuery):
            await safe_answer(event, "Siz admin emassiz!", show_alert=True)
        else:
            await event.answer(f"{ce('warning')} Siz admin emassiz!")
        return

    if isinstance(event, CallbackQuery):
        await safe_answer(event, "Aksiya yakunlanmoqda va 3 oylik VIP berilmoqda...", show_alert=True)
        status_msg = await event.message.answer(
            f"{ce('sparkles')} <b>Mavjud foydalanuvchilarga 3 oylik VIP berilmoqda va aksiya yopilmoqda...</b>\n<i>Iltimos, kuting...</i>",
            parse_mode=ParseMode.HTML
        )
    else:
        status_msg = await event.answer(
            f"{ce('sparkles')} <b>Mavjud foydalanuvchilarga 3 oylik VIP berilmoqda va aksiya yopilmoqda...</b>\n<i>Iltimos, kuting...</i>",
            parse_mode=ParseMode.HTML
        )

    rewarded_count = await db.grant_vip_to_all_existing_users(days=90)
    user_ids = await db.get_all_user_ids()

    reward_text = (
        f"{ce('party')} <b>TABRIKLAYMIZ! SIZ 3 OYLIK BEPUL VIP GA EGA BOʻLDINGIZ!</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Hurmatli foydalanuvchi! {ce('sparkles')}\n\n"
        f"Siz botimizning <b>ilk 100 nafar faol foydalanuvchisi</b> aksiyasida ishtirok etib, maxsus mukofot — "
        f"<b>3 OYLIK MUTLAQO BEPUL VIP OBUNA</b> yutib oldingiz! {ce('gift')}\n\n"
        f"{ce('crown')} <b>Sizning VIP imtiyozlaringiz:</b>\n"
        f"✅ Barcha dorama va eng soʻnggi premyerani 1080p Full HD sifatda koʻrish\n"
        f"✅ 1-qismdan oxirgi qismgacha barchasi cheklovsiz ochiq\n"
        f"✅ Doʻst taklif qilish yoki toʻlov qilish mutlaqo talab qilinmaydi\n"
        f"⏳ <b>Amal qilish muddati:</b> 3 oy (90 kun) davomida toʻliq faol!\n\n"
        f"<i>Biz bilan birga boʻlganingiz uchun minnatdormiz! Maroqli hordiq tilaymiz! {ce('popcorn')}</i>"
    )
    kb_reward = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="🎬 Doramalarni tomosha qilish",
            url="https://t.me/uzkdrama_app"
        )]
    ])

    sent_cnt = 0
    for uid in user_ids:
        if uid == user_id:
            continue
        for _attempt in range(2):
            try:
                await bot.send_message(uid, reward_text, reply_markup=kb_reward, parse_mode=ParseMode.HTML)
                sent_cnt += 1
                await asyncio.sleep(0.04)
                break
            except TelegramRetryAfter as e:
                await asyncio.sleep(e.retry_after + 0.5)
            except Exception:
                break

    res_text = (
        f"{ce('check_green')} <b>AKSIYA MUVAFFAQIYATLI YAKUNLANDI!</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🎁 <b>3 oylik VIP berildi:</b> <code>{rewarded_count}</code> ta foydalanuvchiga\n"
        f"📨 <b>Tabrik xabari yetkazildi:</b> <code>{sent_cnt}</code> ta foydalanuvchiga\n"
        f"🔒 <b>Aksiya rejimi:</b> OʻCHIRILDI (VIP Paywall faollashtirildi)\n\n"
        f"<i>Bundan keyin botga qoʻshiladigan barcha yangi aʼzolar uchun VIP faqat pullik yoki doʻst taklif qilish orqali boʻladi!</i>"
    )
    try:
        await status_msg.edit_text(res_text, parse_mode=ParseMode.HTML)
    except Exception:
        await bot.send_message(user_id, res_text, parse_mode=ParseMode.HTML)





def execute_git_update() -> tuple[bool, str]:
    """Pull the latest code and doramas catalog from GitHub while preserving userdata.db."""
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    def run(*args):
        return subprocess.run(["git", *args], cwd=config.BASE_DIR, env=env,
                              capture_output=True, text=True, timeout=45)
    try:
        # 1. Fetch latest changes from origin
        fetch = run("fetch", "origin", "main")
        if fetch.returncode:
            return False, f"Git fetch bajarilmadi: {fetch.stderr.strip() or 'Ulanish xatosi'}"

        # 2. Check if already up to date with origin/main
        diff = run("diff", "--name-only", "HEAD", "origin/main")
        if diff.returncode:
            return False, "Git o'zgarishlarini tekshirib bo'lmadi."

        # If origin/main has no incoming commits, do not execute hard reset
        if not diff.stdout.strip():
            return True, "ALREADY_UP_TO_DATE"

        # 3. Cleanly reset tracked catalog/files to incoming origin/main
        reset = run("reset", "--hard", "origin/main")
        if reset.returncode:
            return False, f"Git reset bajarilmadi: {reset.stderr.strip()}"

        # 4. CRITICAL FIX: Restore live view counts from indestructible userdata.db back into doramas.db
        try:
            from database import sync_views_to_doramas_db_sync
            sync_views_to_doramas_db_sync()
        except Exception as sync_err:
            logger.warning(f"Git yangilanishidan so'ng views tiklashda ogohlantirish: {sync_err}")

        diff_summary = diff.stdout.strip()
        lines = [l.strip() for l in diff_summary.splitlines() if l.strip()]
        return True, f"Kod va doramalar bazasi muvaffaqiyatli yangilandi ({len(lines)} ta fayl):\n" + "\n".join(lines[:5])
    except (OSError, subprocess.TimeoutExpired) as e:
        logger.exception("Git yangilash xatosi")
        return False, f"Git yangilash ishlamadi: {e}"


async def cmd_admin_send_dorama(message: Message, command: CommandObject, bot: Bot):
    """
    Faqat admin uchun:
    /send <user_id> <code_yoki_nom>
    Masalan: /send 8890746889 301
    Foydalanuvchiga to'g'ridan-to'g'ri 'Allaqachon mavjud' shabloni va tomosha qilish tugmasini yuboradi.
    """
    if not is_admin_user(message.from_user.id):
        return
    args = (command.args or "").strip().split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            f"{ce('warning')} <b>Foydalanish:</b> <code>/send &lt;user_id&gt; &lt;kino_kodi&gt;</code>\n"
            f"Masalan: <code>/send 8890746889 301</code>",
            parse_mode=ParseMode.HTML
        )
        return
    try:
        target_uid = int(args[0])
    except ValueError:
        await message.answer(f"{ce('cross_red')} Noto'g'ri user_id!")
        return

    code_or_query = args[1].strip()
    if code_or_query.isdigit():
        d = await db.get_dorama_by_code(int(code_or_query))
    else:
        results = await db.search_doramas(code_or_query, limit=1)
        d = results[0] if results else None

    if not d:
        await message.answer(f"{ce('cross_red')} Dorama topilmadi: {html.escape(code_or_query)}")
        return

    try:
        await send_dorama_exists_notification(bot, target_uid, sug_id=0, d=d)
        await message.answer(
            f"{ce('check_green')} <b>Foydalanuvchi ({target_uid}) ga [{d['code']}] «{html.escape(str(d['title']))}» haqida xabar muvaffaqiyatli yetkazildi!</b>",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        await message.answer(f"{ce('cross_red')} Xatolik: {e}")


@router.message(Command("msg"))
async def cmd_admin_direct_msg(message: Message, command: CommandObject, bot: Bot):
    """
    Faqat admin uchun:
    /msg <user_id> <xabar matni>
    Foydalanuvchiga to'g'ridan-to'g'ri ixtiyoriy xabar yuboradi.
    """
    if not is_admin_user(message.from_user.id):
        return
    args = (command.args or "").strip().split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            f"{ce('warning')} <b>Foydalanish:</b> <code>/msg &lt;user_id&gt; &lt;matn&gt;</code>\n"
            f"Masalan: <code>/msg 8890746889 Salom, siz so'ragan dorama...</code>",
            parse_mode=ParseMode.HTML
        )
        return
    try:
        target_uid = int(args[0])
    except ValueError:
        await message.answer(f"{ce('cross_red')} Noto'g'ri user_id!")
        return

    text_to_send = args[1].strip()
    try:
        safe_msg_to_send = html.escape(text_to_send)
        await bot.send_message(
            target_uid,
            f"{ce('broadcast')} <b>Admin xabari:</b>\n━━━━━━━━━━━━━━━━━━\n"
            f"<blockquote>{safe_msg_to_send}</blockquote>\n\n"
            f"<i>Maroqli hordiq tilaymiz! {ce('popcorn')}</i>",
            parse_mode=ParseMode.HTML
        )
        await message.answer(f"{ce('check_green')} <b>Xabar foydalanuvchiga ({target_uid}) muvaffaqiyatli yetkazildi!</b>")
    except Exception as e:
        await message.answer(f"{ce('cross_red')} Xatolik: {e}")


@router.message(Command("send"))
async def cmd_admin_send(message: Message, bot: Bot):
    """
    Admin buyrug'i: Foydalanuvchiga to'g'ridan-to'g'ri kino kodi yoki xabar yuborish.
    Format: /send <user_id> <kino_kodi> yoki /send <user_id> <matn>
    Masalan: /send 8777393066 482
    """
    if not is_admin_user(message.from_user.id):
        return
    args = message.text.split(maxsplit=2)
    if len(args) < 3:
        await bot.send_message(
            chat_id=message.chat.id,
            text=f"{ce('info')} <b>/send buyrug'idan foydalanish:</b>\n\n"
                 f"1) <b>Kino kodi bilan xabar:</b> <code>/send &lt;user_id&gt; &lt;kino_kodi&gt;</code>\n"
                 f"<i>(Masalan: <code>/send 8777393066 482</code>)</i>\n\n"
                 f"2) <b>Ixtiyoriy matn yuborish:</b> <code>/send &lt;user_id&gt; &lt;xabar matni&gt;</code>\n"
                 f"<i>(Masalan: <code>/send 8777393066 Salom, taklifingiz qabul qilindi!</code>)</i>",
            parse_mode=ParseMode.HTML
        )
        return

    target_id_str, payload = args[1].strip(), args[2].strip()
    if not target_id_str.isdigit():
        await bot.send_message(chat_id=message.chat.id, text=f"{ce('cross_red')} Noto'g'ri foydalanuvchi ID raqami: <code>{html.escape(target_id_str)}</code>", parse_mode=ParseMode.HTML)
        return

    target_user_id = int(target_id_str)

    # 1. Agar dorama kodi yozilgan bo'lsa
    if payload.isdigit():
        code = int(payload)
        d = await db.get_dorama_by_code(code)
        if d:
            title = d.get('title', f'{code}-kodli dorama')
            msg_text = (
                f"{ce('party')} <b>Assalomu alaykum! Dorama taklifingiz yuklandi!</b>\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"Siz so'ragan/taklif qilgan <b>«{html.escape(title)}»</b> seriali botimizga to'liq joylandi! {ce('popcorn')}\n\n"
                f"{ce('diamond')} <b>Kino kodi:</b> <code>{code}</code>\n\n"
                f"<i>Botga <b>{code}</b> deb yozib yoki pastdagi tugma orqali bemalol tomosha qilishingiz mumkin. Maroqli hordiq tilaymiz!</i> {ce('sparkles')}"
            )
            markup = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="🎬 Serialni tomosha qilish",
                    url=f"https://t.me/uzkdrama_app?start={code}"
                )]
            ])
            try:
                await bot.send_message(target_user_id, msg_text, reply_markup=markup, parse_mode=ParseMode.HTML)
                await bot.send_message(chat_id=message.chat.id, text=f"{ce('check_green')} Foydalanuvchiga <b>[{code}] {html.escape(title)}</b> seriali haqida bildirishnoma yetkazildi!", parse_mode=ParseMode.HTML)
            except TelegramForbiddenError:
                await bot.send_message(
                    chat_id=message.chat.id,
                    text=f"{ce('warning')} <b>Xatolik:</b> Foydalanuvchi botni bloklagan (Forbidden: bot was blocked by the user).\n"
                         f"Foydalanuvchi botni qayta ochmaguncha xabar yetkazib bo'lmaydi.",
                    parse_mode=ParseMode.HTML
                )
            except Exception as e:
                await bot.send_message(chat_id=message.chat.id, text=f"{ce('cross_red')} Xabar yuborishda xatolik: {e}", parse_mode=ParseMode.HTML)
            return

    # 2. Oddiy matn yuborish
    try:
        custom_msg = (
            f"{ce('broadcast')} <b>Admin xabari:</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{html.escape(payload)}"
        )
        await bot.send_message(target_user_id, custom_msg, parse_mode=ParseMode.HTML)
        await bot.send_message(chat_id=message.chat.id, text=f"{ce('check_green')} Foydalanuvchiga xabar muvaffaqiyatli yetkazildi!", parse_mode=ParseMode.HTML)
    except TelegramForbiddenError:
        await bot.send_message(
            chat_id=message.chat.id,
            text=f"{ce('warning')} <b>Xatolik:</b> Foydalanuvchi botni bloklagan (Forbidden: bot was blocked by the user).",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        await bot.send_message(chat_id=message.chat.id, text=f"{ce('cross_red')} Xabar yuborishda xatolik: {e}", parse_mode=ParseMode.HTML)


@router.message(Command("clean_promo"))
async def cmd_admin_clean_promo(message: Message, bot: Bot):
    if not is_admin_user(message.from_user.id):
        await message.answer(f"{ce('warning')} Siz admin emassiz!")
        return
    status_msg = await message.answer("🧹 <b>Aksiya xabarlarini barcha foydalanuvchilar chatidan o'chirish boshlandi...</b>\n<i>Iltimos, kuting...</i>", parse_mode=ParseMode.HTML)
    user_ids = await db.get_all_user_ids()
    deleted_count = 0
    errors_count = 0
    total = len(user_ids)
    
    for idx, uid in enumerate(user_ids):
        if uid == message.from_user.id:
            continue
        try:
            # 1. Probe orqali eng so'nggi bot xabari ID sini topish
            probe = await bot.send_message(uid, ".", disable_notification=True)
            probe_id = probe.message_id
            await bot.delete_message(uid, probe_id)
            
            # 2. Xato yuborilgan aksiya xabarini o'chirish (probe_id - 1)
            await bot.delete_message(uid, probe_id - 1)
            deleted_count += 1
            await asyncio.sleep(0.04)
        except Exception:
            errors_count += 1
            await asyncio.sleep(0.02)
            
        if (idx + 1) % 50 == 0:
            try:
                await status_msg.edit_text(
                    f"🧹 <b>O'chirish jarayoni:</b> {idx + 1}/{total}\n"
                    f"🗑 O'chirildi: <b>{deleted_count} ta</b>\n"
                    f"⚠️ O'tib ketildi: <b>{errors_count} ta</b>",
                    parse_mode=ParseMode.HTML
                )
            except Exception:
                pass
                
    await status_msg.edit_text(
        f"✅ <b>Barcha xato aksiya xabarlari muvaffaqiyatli o'chirildi!</b>\n\n"
        f"🗑 O'chirilgan xabarlar soni: <b>{deleted_count} ta</b>\n"
        f"⚠️ Xatolik/bloklaganlar: <b>{errors_count} ta</b>",
        parse_mode=ParseMode.HTML
    )


@router.message(Command("broadcast_premiere", "premiere_499"))
async def cmd_admin_broadcast_premiere(message: Message, bot: Bot):
    if not is_admin_user(message.from_user.id):
        await message.answer(f"{ce('warning')} Siz admin emassiz!")
        return
    status_msg = await message.answer("🚀 <b>G'alati hisoblagich 2 premyera kartasi tarqatilmoqda...</b>", parse_mode=ParseMode.HTML)
    
    bot_info = await bot.get_me()
    bot_user = bot_info.username or "uzkdrama_app"
    
    poster_path = os.path.join(config.BASE_DIR, "posters", "code_499.jpg")
    photo = FSInputFile(poster_path) if os.path.exists(poster_path) else None
    
    caption = (
        f"⚡️ <b>YANGI PREMYERA: GʻALATI HISOBLAGICH 2 (17–28 QISMLAR)</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🎬 <b>Dorama:</b> Gʻalati hisoblagich 2-fasl (The Uncanny Counter 2)\n"
        f"🔑 <b>Kino kodi:</b> <code>499</code>\n"
        f"🎞 <b>Qismlar:</b> 2-mavsum barcha 12 ta qismi toʻliq yuklandi! (720p HD, Oʻzbek tilida)\n"
        f"🎭 <b>Janri:</b> Fantastika, Jangari, Triller\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🔥 Gʻayritabiiy qobiliyatga ega hisoblagichlar yangi yovuz ruhlarga qarshi navbatdagi shiddatli jangga kirishadi!\n\n"
        f"👇 <b>Sevimli serialingizni darhol tomosha qiling:</b>"
    )
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🎬 2-Faslni Tomosha Qilish (499)",
                icon_custom_emoji_id="5348125953090403204",
                url=f"https://t.me/{bot_user}?start=499"
            )
        ],
        [
            InlineKeyboardButton(
                text="👑 Imperatritsaning ikkinchi nikohi",
                url=f"https://t.me/{bot_user}?start=486"
            )
        ],
        [
            InlineKeyboardButton(
                text="🎭 Niqobdagi haqiqat (498)",
                url=f"https://t.me/{bot_user}?start=498"
            ),
            InlineKeyboardButton(
                text="🌸 Erta bahor (484)",
                url=f"https://t.me/{bot_user}?start=484"
            )
        ],
        [
            InlineKeyboardButton(
                text="🍿 Barcha Yangi Doramalar",
                url=f"https://t.me/{bot_user}?start=menu"
            )
        ]
    ])
    
    user_ids = await db.get_all_user_ids()
    sent_cnt = 0
    fail_cnt = 0
    
    for idx, uid in enumerate(user_ids):
        if uid == message.from_user.id:
            continue
        try:
            if photo:
                await bot.send_photo(uid, photo, caption=caption, reply_markup=markup, parse_mode=ParseMode.HTML)
            else:
                await bot.send_message(uid, caption, reply_markup=markup, parse_mode=ParseMode.HTML)
            sent_cnt += 1
            await asyncio.sleep(0.04)
        except Exception:
            fail_cnt += 1
            await asyncio.sleep(0.02)
            
        if (idx + 1) % 50 == 0:
            try:
                await status_msg.edit_text(
                    f"🚀 <b>Tarqatilmoqda:</b> {idx + 1}/{len(user_ids)}\n"
                    f"✅ Yuborildi: <b>{sent_cnt} ta</b>\n"
                    f"⚠️ O'tib ketildi: <b>{fail_cnt} ta</b>",
                    parse_mode=ParseMode.HTML
                )
            except Exception:
                pass
                
    await status_msg.edit_text(
        f"🎉 <b>PREMYERA POSTI MUVAFFAQIYATLI YUBORILDI!</b>\n\n"
        f"✅ Yetkazildi: <b>{sent_cnt} ta foydalanuvchiga</b>\n"
        f"⚠️ Yetkazilmadi (bloklaganlar): <b>{fail_cnt} ta</b>",
        parse_mode=ParseMode.HTML
    )


@router.message(Command("ping", "health"))
async def cmd_ping(message: Message):
    await message.answer("PONG_HEALTH_OK")


@router.message(Command("broadcast_vip_promo", "send_vip_promo"))
async def cmd_admin_broadcast_vip_promo(message: Message, bot: Bot):
    if not is_admin_user(message.from_user.id):
        await message.answer(f"{ce('warning')} Siz admin emassiz!")
        return
    status_msg = await message.answer("🚀 <b>VIP Aksiya barcha foydalanuvchilarga tarqatilmoqda...</b>", parse_mode=ParseMode.HTML)

    user_ids = await db.get_all_user_ids()
    sent_cnt = 0
    fail_cnt = 0

    slots_str = await db.get_system_setting("promo_remaining_slots")
    remaining_slots = int(slots_str) if slots_str and slots_str.isdigit() else 50
    winners_str = await db.get_system_setting("promo_winners_count")
    winners_count = int(winners_str) if winners_str and winners_str.isdigit() else 0

    for idx, uid in enumerate(user_ids):
        try:
            user = await db.get_user(uid)
            current_refs = user.get("referrals_count", 0) if user else 0
            text = format_flash_promo_content(
                user_id=uid,
                first_name=user.get("first_name", "Foydalanuvchi") if user else "Foydalanuvchi",
                current_refs=current_refs,
                remaining_slots=remaining_slots,
                winners_count=winners_count
            )
            markup = kb.flash_promo_kb(uid)
            await bot.send_message(uid, text, reply_markup=markup, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
            sent_cnt += 1
            await asyncio.sleep(0.04)
        except Exception:
            fail_cnt += 1
            await asyncio.sleep(0.02)

        if (idx + 1) % 25 == 0 or (idx + 1) == len(user_ids):
            try:
                await status_msg.edit_text(
                    f"🚀 <b>VIP Aksiya tarqatilmoqda:</b> {idx + 1}/{len(user_ids)}\n"
                    f"✅ Yuborildi: <b>{sent_cnt} ta</b>\n"
                    f"⚠️ Bloklagan/Xato: <b>{fail_cnt} ta</b>",
                    parse_mode=ParseMode.HTML
                )
            except Exception:
                pass

    await status_msg.edit_text(
        f"🎉 <b>VIP AKSIYA BARCHA FOYDALANUVCHILARGA TARQATILDI!</b>\n\n"
        f"✅ Yetkazildi: <b>{sent_cnt} ta foydalanuvchiga</b>\n"
        f"⚠️ Yetkazilmadi (bloklaganlar): <b>{fail_cnt} ta</b>\n"
        f"👥 Jami qamrov: <b>{len(user_ids)} ta</b>",
        parse_mode=ParseMode.HTML
    )


@router.message(Command("update"))
async def cmd_admin_update(message: Message, bot: Bot):
    await handle_admin_git_update(message, bot)


@router.callback_query(F.data == "admin_git_update")
async def cb_admin_git_update(call: CallbackQuery, bot: Bot):
    await handle_admin_git_update(call, bot)


async def handle_admin_git_update(event: Message | CallbackQuery, bot: Bot):

    user_id = event.from_user.id

    if not is_admin_user(user_id):

        if isinstance(event, CallbackQuery):

            await event.answer("Siz admin emassiz!", show_alert=True)

        else:

            await event.answer(f"{ce('warning')} Siz admin emassiz!")

        return



    if isinstance(event, CallbackQuery):

        await event.answer("Yangilanish tekshirilmoqda...")

        status_msg = await event.message.answer(

            f"{ce('sparkles')} <b>GitHub'dan yangilanishlar tekshirilmoqda...</b>\n<i>Iltimos, kuting...</i>",

            parse_mode=ParseMode.HTML

        )

    else:

        status_msg = await event.answer(

            f"{ce('sparkles')} <b>GitHub'dan yangilanishlar tekshirilmoqda...</b>\n<i>Iltimos, kuting...</i>",

            parse_mode=ParseMode.HTML

        )



    success, result_text = await asyncio.to_thread(execute_git_update)



    if not success:

        await status_msg.edit_text(

            f"{ce('cross_red')} <b>Yangilashda xatolik yuz berdi:</b>\n\n"

            f"<code>{html.escape(str(result_text))}</code>",

            parse_mode=ParseMode.HTML

        )

        return



    if result_text == "ALREADY_UP_TO_DATE":

        await status_msg.edit_text(

            f"{ce('check_green')} <b>Bot allaqachon eng so'nggi versiyada!</b>\n\n"

            f"GitHub omborida yangi o'zgarishlar mavjud emas.",

            reply_markup=kb.admin_panel_kb(),

            parse_mode=ParseMode.HTML

        )

        return



    # Muvaffaqiyatli yangilandi

    summary_lines = [line.strip() for line in result_text.splitlines() if line.strip()][:6]

    summary = "\n".join(summary_lines)



    await status_msg.edit_text(

        f"{ce('party')} <b>YANGILANISH MUVAFFAQIYATLI YUKLANDI!</b>\n\n"

        f"<b>Git hisoboti:</b>\n"

        f"<code>{summary}</code>\n\n"

        f"{ce('restart')} <b>Bot 2 soniyada qayta ishga tushadi...</b>",

        parse_mode=ParseMode.HTML

    )



    await asyncio.sleep(2)

    sys.stdout.flush()

    sys.stderr.flush()



    # Yangi kod va ma'lumotlar bilan botni qayta ishga tushirish

    executable = sys.executable

    args = [executable] + sys.argv

    try:

        os.execvp(executable, args)

    except Exception as e:

        logger.error(f"os.execvp xatosi: {e}. os.execv sinab ko'rilmoqda...")

        try:

            os.execv(executable, args)

        except Exception as e2:

            logger.error(f"os.execv ham xato berdi: {e2}. Process exit qilinmoqda...")

            os._exit(0)





@router.message(Command("help", "menu"))

async def cmd_help_menu(message: Message, state: FSMContext):

    await state.clear()

    is_admin = is_admin_user(message.from_user.id)

    text = (

        f"{ce('film')} <b>DORAMA HUB — Asosiy Menyu</b>\n\n"

        f"{ce('popcorn')} Botdan foydalanish:\n"

        f"• Dorama nomini yoki kodini (masalan: <code>101</code>) yozing\n"

        f"• 1-3 qismlar mutlaqo bepul, keyingi qismlar uchun do'stlaringizni taklif qiling yoki VIP oling\n\n"

        f"Quyidagi bo'limlardan birini tanlang:"

    )

    await message.answer(text, reply_markup=kb.main_menu_kb(is_admin=is_admin), parse_mode=ParseMode.HTML)





@router.error()

async def global_error_handler(event: ErrorEvent):

    logger.error(f"Global unhandled exception: {event.exception}", exc_info=True)

    try:

        if event.update.callback_query:

            await event.update.callback_query.answer("⚠️ Texnik xatolik yuz berdi. Iltimos, qayta urinib ko'ring.", show_alert=True)

    except Exception:

        pass





# ---------------------------------------------------------------------------

# Asosiy bot ishga tushirish

# ---------------------------------------------------------------------------



# ========================================================
# DORAMA FIKR BILDIRISH (USER PLAYER FEEDBACK FLOW)
# ========================================================

@router.callback_query(F.data.startswith("dorama_feedback:"))
async def cb_dorama_feedback(call: CallbackQuery, state: FSMContext):
    parts = call.data.split(":")
    dorama_id = int(parts[1])
    d = await db.get_dorama_by_id(dorama_id)
    if not d:
        await safe_answer(call, "Dorama topilmadi!", show_alert=True)
        return

    await state.clear()
    await state.set_state(BotStates.waiting_for_dorama_feedback)
    await state.update_data(
        feedback_dorama_id=dorama_id,
        feedback_dorama_title=d["title"],
        feedback_dorama_code=d["code"]
    )

    cancel_kb = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="Bekor qilish",
                callback_data=f"view_dorama:{dorama_id}",
                icon_custom_emoji_id=kb.ICON_BACK
            )
        ]]
    )

    text = (
        f"{ce('bulb')} <b>«{html.escape(d['title'])}» haqida fikringiz</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Ushbu film/serial haqidagi taassurotlaringiz, fikringiz yoki izohingizni yozib yuboring.\n\n"
        f"{ce('sparkles')} <i>Fikringiz adminlarimiz va boshqa tomoshabinlar uchun juda qadrli!</i>\n\n"
        f"<i>Bekor qilish uchun /cancel deb yozing yoki pastdagi tugmani bosing.</i>"
    )
    await call.message.answer(text, reply_markup=cancel_kb, parse_mode=ParseMode.HTML)
    await safe_answer(call)


@router.message(BotStates.waiting_for_dorama_feedback)
async def process_dorama_feedback(message: Message, state: FSMContext, bot: Bot):
    feedback_text = (message.text or message.caption or "").strip()
    if feedback_text.lower() in ["/cancel", "bekor qilish"]:
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=kb.main_menu_kb(is_admin=is_admin_user(message.from_user.id)))
        return

    if not feedback_text:
        await message.answer(f"{ce('warning')} Iltimos, fikringizni matn ko'rinishida yozing.")
        return

    data = await state.get_data()
    dorama_id = data.get("feedback_dorama_id")
    title = data.get("feedback_dorama_title", "Noma'lum dorama")
    code = data.get("feedback_dorama_code", "---")
    await state.clear()

    u = message.from_user
    fb_id = await db.add_dorama_feedback(
        dorama_id=dorama_id or 0,
        dorama_code=int(code) if str(code).isdigit() else 0,
        dorama_title=title,
        user_id=u.id,
        username=u.username,
        first_name=u.first_name,
        feedback_text=feedback_text
    )

    # 1. Foydalanuvchiga minnatdorchilik
    back_markup = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="Doramaga qaytish",
                callback_data=f"view_dorama:{dorama_id}" if dorama_id else "menu_home",
                icon_custom_emoji_id=kb.ICON_SERIES
            ),
            InlineKeyboardButton(
                text="Bosh menyu",
                callback_data="menu_home",
                icon_custom_emoji_id=kb.ICON_HOME
            )
        ]]
    )
    user_reply = (
        f"{ce('check_green')} <b>Katta rahmat! Fikringiz qabul qilindi.</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🎬 <b>«{html.escape(title)}»</b> haqidagi fikringiz adminlarimizga yetkazildi.\n\n"
        f"{ce('sparkles')} <i>Biz bilan birga bo'lganingiz uchun tashakkur!</i>"
    )
    await message.answer(user_reply, reply_markup=back_markup, parse_mode=ParseMode.HTML)

    # 2. Adminga sof fikr / taqriz bildirishnomasi
    admin_targets = list(config.ADMIN_IDS)
    safe_u_name = html.escape(u.first_name or "Foydalanuvchi")
    safe_u_user = html.escape(u.username or "username_yoq")
    safe_text = html.escape(feedback_text)
    admin_notify = (
        f"{ce('bulb')} <b>YANGI DORAMA TAQRIZI / FIKRI #{fb_id}!</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🎬 <b>Dorama:</b> [{code}] {html.escape(title)}\n"
        f"{ce('user')} <b>Foydalanuvchi:</b> {safe_u_name} (@{safe_u_user})\n"
        f"{ce('id_badge')} ID: <code>{u.id}</code>\n\n"
        f"{ce('memo')} <b>Fikr / Izoh:</b>\n"
        f"<blockquote>{safe_text}</blockquote>\n"
        f"━━━━━━━━━━━━━━━━━━"
    )
    admin_markup = kb.dorama_feedback_admin_kb(fb_id, u.id)
    for admin_id in admin_targets:
        try:
            await bot.send_message(admin_id, admin_notify, reply_markup=admin_markup, parse_mode=ParseMode.HTML)
        except Exception as e:
            logger.warning(f"Admin {admin_id} ga dorama fikrini yuborishda xato: {e}")


@router.callback_query(F.data.startswith("fb_read:"))
async def cb_fb_read(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    fb_id = int(call.data.split(":")[1])
    await db.update_feedback_status(fb_id, "read")
    await safe_answer(call, "Fikr o'qildi deb belgilandi.", show_alert=True)
    try:
        await call.message.edit_text(html.escape(call.message.text or "") + f"\n\n{ce('check_green')} <b>[ADMIN: O'QILDI]</b>", parse_mode=ParseMode.HTML)
    except Exception:
        pass


@router.callback_query(F.data.startswith("fb_reply:"))
async def cb_fb_reply(call: CallbackQuery, state: FSMContext):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    parts = call.data.split(":")
    fb_id, user_id = int(parts[1]), int(parts[2])
    fb = await db.get_dorama_feedback(fb_id)
    title = fb.get("dorama_title", "Dorama") if fb else "Dorama"
    await state.set_state(BotStates.waiting_for_feedback_reply)
    await state.update_data(reply_fb_id=fb_id, reply_user_id=user_id, reply_fb_title=title)
    await call.message.answer(
        f"{ce('memo')} <b>«{html.escape(title)}»</b> bo'yicha foydalanuvchiga javob xabaringizni yozing:\n"
        f"<i>Bekor qilish uchun /cancel deb yozing.</i>",
        parse_mode=ParseMode.HTML
    )
    await safe_answer(call)


@router.message(BotStates.waiting_for_feedback_reply)
async def process_feedback_reply(message: Message, state: FSMContext, bot: Bot):
    if not is_admin_user(message.from_user.id):
        return
    reply_text = (message.text or message.caption or "").strip()
    if reply_text.lower() in ["/cancel", "bekor qilish"]:
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=kb.admin_panel_kb())
        return

    data = await state.get_data()
    fb_id = data.get("reply_fb_id")
    user_id = data.get("reply_user_id")
    title = data.get("reply_fb_title", "Dorama")
    await state.clear()

    try:
        await bot.send_message(
            user_id,
            f"{ce('broadcast')} <b>«{html.escape(title)}» haqidagi fikringiz bo'yicha Admin javobi:</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"<blockquote>{html.escape(reply_text)}</blockquote>\n\n"
            f"<i>Fikringiz uchun tashakkur! Maroqli tomosha tilaymiz! {ce('popcorn')}</i>",
            reply_markup=kb.back_to_menu_kb(),
            parse_mode=ParseMode.HTML
        )
        await message.answer(f"{ce('check_green')} <b>Javob foydalanuvchiga muvaffaqiyatli yetkazildi!</b>")
        if fb_id:
            await db.update_feedback_status(fb_id, "replied", reply_text)
    except Exception as e:
        await message.answer(f"{ce('cross_red')} Foydalanuvchiga xabar yetkazib bo'lmadi: {e}")


# ========================================================
# DORAMA TAKLIF QILISH BO'LIMI (USER & ADMIN FLOW)
# ========================================================

@router.callback_query(F.data == "menu_suggest")
@router.message(Command("suggest"))
@router.message(Command("taklif"))
async def trigger_dorama_suggestion(event: CallbackQuery | Message, state: FSMContext):
    await state.clear()
    await state.set_state(BotStates.waiting_for_dorama_suggestion)
    text = (
        f"{ce('bulb')} <b>DORAMA TAKLIF QILISH</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Botimizda ko'rmoqchi bo'lgan sevimli Koreys, Xitoy yoki boshqa serial/kinongiz bormi?\n\n"
        f"{ce('memo')} <b>Dorama nomi</b> (yoki u haqidagi ma'lumotni) shu yerga yozib yuboring.\n"
        f"Adminlarimiz taklifingizni ko'rib chiqib, uni eng yuqori sifatda (Full HD) botga joylashga harakat qilishadi! {ce('popcorn')}\n\n"
        f"<i>Bekor qilish uchun /cancel deb yozing.</i>"
    )
    await render_text_screen(event, text, reply_markup=kb.back_to_menu_kb())
    if isinstance(event, CallbackQuery):
        await safe_answer(event)


@router.message(BotStates.waiting_for_dorama_suggestion)
async def process_dorama_suggestion(message: Message, state: FSMContext, bot: Bot):
    suggestion_text = (message.text or message.caption or "").strip()
    if not suggestion_text:
        await message.answer(f"{ce('warning')} Iltimos, dorama nomini matn ko'rinishida yozing.")
        return

    await state.clear()
    u = message.from_user
    sug_id = await db.add_dorama_suggestion(
        user_id=u.id,
        username=u.username,
        first_name=u.first_name,
        suggestion=suggestion_text
    )

    # Reply immediately with catalog results instead of making users wait for an admin.
    try:
        matches = await db.search_doramas(suggestion_text, limit=5)
        normalized = db.normalize_search_text(suggestion_text)
        exact = next((d for d in matches if
            normalized == str(d.get("code", "")) or
            normalized in {db.normalize_search_text(name) for name in
                [d["title"], re.split(r"[(/]", d["title"], maxsplit=1)[0]]}), None)
        if exact:
            await send_dorama_exists_notification(bot, u.id, sug_id, exact)
            return
        if matches:
            await message.answer(
                f"{ce('search')} <b>So'rovingizga mos doramalar topildi.</b>\n"
                "Quyidagi nomlarni tekshirib, keraklisini bosing. "
                "Siz izlagan dorama ular orasida bo'lmasa, taklifingizni admin ko'rib chiqadi.",
                reply_markup=kb.doramas_list_kb(matches), parse_mode=ParseMode.HTML)
    except Exception:
        logger.exception("Taklifga avtomatik katalog javobini yuborib bo'lmadi: %s", sug_id)

    # 1. Foydalanuvchiga minnatdorchilik
    user_reply = (
        f"{ce('check_green')} <b>Katta rahmat! Taklifingiz qabul qilindi.</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Siz taklif qilgan: <b>{html.escape(suggestion_text)}</b>\n\n"
        f"{ce('sparkles')} Adminlarimiz taklifingizni tez orada ko'rib chiqishadi va dorama botga yuklanganda xabar berishadi!\n\n"
        f"<i>Boshqa dorama tomosha qilish uchun pastdagi tugmani bosing:</i>"
    )
    await message.answer(user_reply, reply_markup=kb.back_to_menu_kb(), parse_mode=ParseMode.HTML)

    # 2. Bazadan ushbu dorama bormi-yo'qligini avtomatik tekshirish!
    matches = await db.search_doramas(suggestion_text, limit=1)
    matched_code = matches[0]["code"] if matches else None
    matched_info = ""
    if matches:
        m = matches[0]
        m_eps = await db.get_episodes(m["id"])
        matched_info = f"\n{ce('search')} <b>Bazada topildi:</b> [{m['code']}] {m['title']} ({len(m_eps)}/{m.get('total_episodes', len(m_eps))} qism)\n"

    # 3. Adminga zudlik bilan bildirishnoma yuborish
    admin_targets = list(config.ADMIN_IDS)
    safe_u_name = html.escape(u.first_name or "Foydalanuvchi")
    safe_u_user = html.escape(u.username or "username_yoq")
    safe_sug_text = html.escape(suggestion_text)
    admin_notify = (
        f"{ce('bulb')} <b>YANGI DORAMA TAKLIFI #{sug_id}!</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{ce('user')} <b>Foydalanuvchi:</b> {safe_u_name} (@{safe_u_user})\n"
        f"{ce('id_badge')} ID: <code>{u.id}</code>\n\n"
        f"{ce('memo')} <b>Taklif qilingan dorama:</b>\n"
        f"<blockquote>{safe_sug_text}</blockquote>\n"
        f"{matched_info}"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Quyidagi tugmalar orqali javob berishingiz mumkin:"
    )
    admin_markup = kb.suggestion_admin_kb(sug_id, u.id, matched_code=matched_code)
    for admin_id in admin_targets:
        try:
            await bot.send_message(admin_id, admin_notify, reply_markup=admin_markup, parse_mode=ParseMode.HTML)
        except Exception as e:
            logger.warning(f"Admin {admin_id} ga taklif xabarini yuborishda xato: {e}")


@router.callback_query(F.data.startswith("sug_accept:"))
async def cb_sug_accept(call: CallbackQuery, bot: Bot):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    parts = call.data.split(":")
    sug_id, user_id = int(parts[1]), int(parts[2])
    await db.update_suggestion_status(sug_id, "accepted", "Qabul qilindi")
    await safe_answer(call, "Taklif qabul qilindi va foydalanuvchiga xabar yuborildi!", show_alert=True)

    # Foydalanuvchiga xabar
    try:
        user_msg = (
            f"{ce('party')} <b>Ajoyib yangilik! Dorama taklifingiz qabul qilindi!</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"Siz taklif qilgan dorama adminlarimiz tomonidan ma'qullandi va tez orada eng yuqori sifatda botga yuklanadi! {ce('popcorn')}\n\n"
            f"<i>Botimizda yangiliklarni kuzatib boring!</i>"
        )
        await bot.send_message(user_id, user_msg, reply_markup=kb.promo_free_kb(), parse_mode=ParseMode.HTML)
    except Exception:
        pass

    try:
        await call.message.edit_text(html.escape(call.message.text or "") + f"\n\n{ce('check_green')} <b>[ADMIN: QABUL QILINDI]</b>", parse_mode=ParseMode.HTML)
    except Exception:
        pass


@router.callback_query(F.data.startswith("sug_reject:"))
async def cb_sug_reject(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    parts = call.data.split(":")
    sug_id = int(parts[1])
    await db.update_suggestion_status(sug_id, "rejected", "Rad etildi")
    await safe_answer(call, "Taklif rad etildi deb belgilandi.", show_alert=True)
    try:
        await call.message.edit_text(html.escape(call.message.text or "") + f"\n\n{ce('cross_red')} <b>[ADMIN: RAD ETILDI]</b>", parse_mode=ParseMode.HTML)
    except Exception:
        pass


@router.callback_query(F.data.startswith("sug_reply:"))
async def cb_sug_reply(call: CallbackQuery, state: FSMContext):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    parts = call.data.split(":")
    sug_id, user_id = int(parts[1]), int(parts[2])
    await state.set_state(BotStates.waiting_for_suggestion_reply)
    await state.update_data(reply_sug_id=sug_id, reply_user_id=user_id)
    await call.message.answer(
        f"{ce('memo')} Foydalanuvchiga yubormoqchi bo'lgan javob xabaringizni yozing:\n"
        f"<i>Bekor qilish uchun /cancel deb yozing.</i>",
        parse_mode=ParseMode.HTML
    )
    await safe_answer(call)


async def send_dorama_exists_notification(bot: Bot, user_id: int, sug_id: int, d: dict):
    code = d.get("code") or d["id"]
    eps = await db.get_episodes(d["id"])
    raw_status = (d.get("status") or "").strip()
    is_ongoing = "ongo" in raw_status.lower()
    total_ep = d.get("total_episodes") or len(eps)

    if is_ongoing and len(eps) < total_ep:
        ep_info = f"1–{len(eps)} qismlar (davomi chiqishi bilan qo'shib boriladi)"
    elif len(eps) > 1:
        ep_info = f"1–{len(eps)} qismlar (barcha qismlar to'liq yuklangan)"
    else:
        ep_info = "To'liq film/dorama yuklangan"

    try:
        bot_info = await bot.get_me()
        bot_user = bot_info.username or "uzkdrama_app"
    except Exception:
        bot_user = "uzkdrama_app"

    safe_exists_title = html.escape(str(d.get('title', '')))
    user_msg = (
        f"Assalomu alaykum! <b>«{safe_exists_title}»</b> doramasi allaqachon botimizda mavjud! 🎉\n\n"
        f"🔑 <b>Kino kodi:</b> <code>{code}</code>\n"
        f"🎞 <b>Mavjud:</b> {ep_info}.\n\n"
        f"Botga <b>{code}</b> deb yozib yoki qidiruv orqali bemalol tomosha qilishingiz mumkin. Maroqli hordiq tilaymiz! 🎬🍿"
    )

    play_kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🎬 Doramani tomosha qilish", icon_custom_emoji_id="5348125953090403204",
                url=f"https://t.me/{bot_user}?start={code}"
            )
        ]
    ])

    await bot.send_message(user_id, user_msg, reply_markup=play_kb, parse_mode=ParseMode.HTML)
    if sug_id:
        await db.update_suggestion_status(sug_id, "exists", f"Allaqachon mavjud ({code}-kod)")


@router.callback_query(F.data.startswith("sug_exist:"))
async def cb_sug_exist(call: CallbackQuery, bot: Bot):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    parts = call.data.split(":")
    sug_id, user_id, code = int(parts[1]), int(parts[2]), int(parts[3])
    d = await db.get_dorama_by_code(code)
    if not d:
        await safe_answer(call, "Bazada bu dorama topilmadi!", show_alert=True)
        return
    try:
        await send_dorama_exists_notification(bot, user_id, sug_id, d)
        await safe_answer(call, f"Foydalanuvchiga [{code}] {d['title']} haqida xabar yuborildi!", show_alert=True)
        try:
            await call.message.edit_text(
                html.escape(call.message.text or "") + f"\n\n{ce('check_green')} <b>[ADMIN: ALLAQACHON MAVJUD ({code}-KOD) DEB JAVOB YUBORILDI]</b>",
                parse_mode=ParseMode.HTML
            )
        except Exception:
            pass
    except Exception as e:
        logger.error(f"Foydalanuvchiga mavjudlik xabari yuborishda xato: {e}")
        await safe_answer(call, f"Xatolik: {e}", show_alert=True)


@router.callback_query(F.data.startswith("sug_exist_ask:"))
async def cb_sug_exist_ask(call: CallbackQuery, state: FSMContext):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    parts = call.data.split(":")
    sug_id, user_id = int(parts[1]), int(parts[2])
    await state.set_state(BotStates.waiting_for_suggestion_exist_code)
    await state.update_data(reply_sug_id=sug_id, reply_user_id=user_id)
    await call.message.answer(
        f"{ce('number')} <b>Ushbu dorama botimizda qaysi kod ostida mavjud?</b>\n\n"
        f"Kino kodini yozib yuboring (masalan: <code>168</code>):\n"
        f"<i>Bekor qilish uchun /cancel deb yozing.</i>",
        parse_mode=ParseMode.HTML
    )
    await safe_answer(call)


@router.message(BotStates.waiting_for_suggestion_exist_code)
async def process_suggestion_exist_code(message: Message, state: FSMContext, bot: Bot):
    if not is_admin_user(message.from_user.id):
        return
    raw = (message.text or "").strip()
    if raw.lower() == "/cancel":
        await state.clear()
        await message.answer(f"{ce('cross_red')} Bekor qilindi.")
        return
    if not raw.isdigit():
        await message.answer(f"{ce('warning')} Iltimos, faqat dorama kodini (raqam) kiriting yoki /cancel qiling:")
        return

    code = int(raw)
    d = await db.get_dorama_by_code(code)
    if not d:
        await message.answer(f"{ce('cross_red')} <b>{code}</b> kodli dorama bazadan topilmadi! Qaytadan kiriting:")
        return

    data = await state.get_data()
    user_id = data.get("reply_user_id")
    sug_id = data.get("reply_sug_id")
    await state.clear()

    if user_id:
        try:
            await send_dorama_exists_notification(bot, user_id, sug_id, d)
            await message.answer(
                f"{ce('check_green')} <b>Foydalanuvchiga [{code}] «{d['title']}» doramasi mavjudligi haqida xabar yetkazildi!</b>",
                parse_mode=ParseMode.HTML
            )
        except Exception as e:
            await message.answer(f"{ce('cross_red')} Xabar yuborishda xatolik: {e}")


@router.message(BotStates.waiting_for_suggestion_reply)
async def process_suggestion_reply(message: Message, state: FSMContext, bot: Bot):
    if not is_admin_user(message.from_user.id):
        return
    reply_text = (message.text or "").strip()
    if reply_text.lower() == "/cancel":
        await state.clear()
        await message.answer(f"{ce('cross_red')} Javob yozish bekor qilindi.")
        return

    data = await state.get_data()
    user_id = data.get("reply_user_id")
    sug_id = data.get("reply_sug_id")
    await state.clear()

    if user_id:
        # Agar admin faqat raqam (kino kodi) yozsa (masalan: 168):
        if reply_text.isdigit():
            code = int(reply_text)
            d = await db.get_dorama_by_code(code)
            if d:
                try:
                    await send_dorama_exists_notification(bot, user_id, sug_id, d)
                    await message.answer(
                        f"{ce('check_green')} <b>Foydalanuvchiga [{code}] «{d['title']}» doramasi mavjudligi haqida shablon xabar yetkazildi!</b>",
                        parse_mode=ParseMode.HTML
                    )
                    return
                except Exception as e:
                    await message.answer(f"{ce('cross_red')} Xatolik: {e}")
                    return

        try:
            await bot.send_message(
                user_id,
                f"{ce('broadcast')} <b>Dorama taklifingiz bo'yicha Admin javobi:</b>\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"<blockquote>{html.escape(reply_text)}</blockquote>\n\n"
                f"<i>Maroqli tomosha tilaymiz! {ce('popcorn')}</i>",
                reply_markup=kb.back_to_menu_kb(),
                parse_mode=ParseMode.HTML
            )
            await message.answer(f"{ce('check_green')} <b>Javob foydalanuvchiga muvaffaqiyatli yetkazildi!</b>")
            if sug_id:
                await db.update_suggestion_status(sug_id, "replied", reply_text)
        except Exception as e:
            await message.answer(f"{ce('cross_red')} Foydalanuvchiga xabar yetkazib bo'lmadi: {e}")


@router.callback_query(F.data.in_({"admin_suggestions", "admin_suggestions_list"}))
async def cb_admin_suggestions_list(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    suggs = await db.get_dorama_suggestions(limit=25)
    if not suggs:
        await render_text_screen(
            call,
            f"{ce('info')} Hozircha foydalanuvchilar tomonidan hech qanday dorama taklifi yuborilmagan.",
            reply_markup=kb.back_to_menu_kb()
        )
        await safe_answer(call)
        return

    text = (
        f"{ce('clipboard')} <b>FOYDALANUVCHILAR TAKLIFLARI ({len(suggs)} ta):</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Quyidagi ro'yxatdan kerakli taklifni tanlab, unga javob berishingiz yoki qabul qilishingiz mumkin:"
    )
    await render_text_screen(call, text, reply_markup=kb.suggestions_list_kb(suggs))
    await safe_answer(call)


@router.callback_query(F.data.startswith("view_sug:"))
async def cb_view_suggestion(call: CallbackQuery):
    if not is_admin_user(call.from_user.id):
        await safe_answer(call, "Siz admin emassiz!", show_alert=True)
        return
    sug_id = int(call.data.split(":")[1])
    s = await db.get_dorama_suggestion(sug_id)
    if not s:
        await safe_answer(call, "Taklif topilmadi!", show_alert=True)
        return

    st_map = {"pending": "Kutilmoqda", "accepted": "Qabul qilingan", "rejected": "Rad etilgan", "replied": "Javob berilgan"}
    st_text = st_map.get(s.get('status'), s.get('status'))
    text = (
        f"{ce('bulb')} <b>TAKLIF TAFSILOTLARI #{s['id']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{ce('user')} <b>Foydalanuvchi:</b> {html.escape(s['first_name'] or '')} (@{html.escape(s['username'] or 'yoq')})\n"
        f"{ce('id_badge')} ID: <code>{s['user_id']}</code>\n"
        f"{ce('calendar')} Sana: <code>{s['created_at']}</code>\n"
        f"Holati: <b>{st_text}</b>\n\n"
        f"{ce('memo')} <b>Taklif:</b>\n"
        f"<blockquote>{html.escape(s['suggestion'] or '')}</blockquote>"
    )
    if s.get("admin_response"):
        text += f"\n\n{ce('broadcast')} <b>Admin javobi:</b>\n<blockquote>{html.escape(s['admin_response'])}</blockquote>"

    await render_text_screen(call, text, reply_markup=kb.suggestion_admin_kb(s['id'], s['user_id']))
    await safe_answer(call)



# ========================================================
# STATISTIKA BO'LIMI (JONLI STATISTIKA)
# ========================================================

async def _render_statistics_screen(event: CallbackQuery | Message):
    user_id = event.from_user.id
    is_admin = is_admin_user(user_id)

    promo = await db.get_promo_status()
    st_active = f"{ce('check_green')} FAOL (100% Bepul)" if promo["is_active"] else f"{ce('lock')} VIP Paywall Faol"

    if is_admin:
        s = await db.get_admin_detailed_stats()
        uptime_str = get_bot_uptime()

        # Top 5 eng ko'p ko'rilgan seriallar
        top_list_str = ""
        if s["top_doramas"]:
            for idx, item in enumerate(s["top_doramas"], 1):
                d_code, d_title, d_views = item
                clean_title = d_title.split("(")[0].strip()[:24]
                top_list_str += f"  {idx}. <b>{html.escape(clean_title)}</b> (<code>{d_code}</code>) — <b>{d_views:,}</b> ko'rish\n"
        else:
            top_list_str = "  <i>Hozircha ma'lumot yo'q</i>\n"

        # Top referallarni formatlash
        ref_list_str = ""
        if s["top_referrers"]:
            for idx, r in enumerate(s["top_referrers"], 1):
                r_id, r_user, r_name, r_cnt = r
                uname = f"@{r_user}" if r_user else html.escape(r_name or str(r_id))
                ref_list_str += f"  {idx}. {uname} — <b>{r_cnt} ta</b> do'st\n"

        # RAM sarfi
        ram_str = f"{s['ram_used_mb']:,} MB / {s['ram_total_mb']:,} MB ({s['ram_percent']}%)" if s['ram_total_mb'] else "N/A"
        bot_ram_str = f"{s['bot_ram_mb']} MB" if s['bot_ram_mb'] else "N/A"

        text = (
            f"{ce('stats')} <b>BOSH ADMIN — BOSHQARUV STATISTIKASI</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{ce('friends')} <b>Foydalanuvchilar Faolligi:</b>\n"
            f"• Jami a'zolar: <b>{s['total_users']:,} ta</b>\n"
            f"• 🟢 Faol (so'nggi 24 soat): <b>{s['active_24h']:,} ta</b> (DAU)\n"
            f"• 🟡 Faol (so'nggi 7 kun): <b>{s['active_7d']:,} ta</b> (WAU)\n"
            f"• 🔵 Faol (so'nggi 30 kun): <b>{s['active_30d']:,} ta</b> (MAU)\n\n"
            f"{ce('fire')} <b>O'sish Ko'rsatkichlari:</b>\n"
            f"• Bugun qo'shilganlar: <b>+{s['joined_today']} ta</b>\n"
            f"• Hafta davomida: <b>+{s['joined_7d']} ta</b>\n"
            f"• Oy davomida: <b>+{s['joined_30d']} ta</b>\n\n"
            f"{ce('diamond')} <b>Monetizatsiya & Segment:</b>\n"
            f"• Telegram Premium: <b>{s['premium_users']:,} ta</b>\n"
            f"• VIP a'zolar: <b>{s['vip_users']:,} ta</b>\n"
            f"• Do'st taklifi orqali: <b>{s['referred_users']:,} ta</b>\n"
            + (f"• Yetakchilar:\n{ref_list_str}\n" if ref_list_str else "\n") +
            f"{ce('action')} <b>Kontent & Auditoriya:</b>\n"
            f"• Jami doramalar: <b>{s['total_doramas']} ta</b>\n"
            f"• Yuklangan qismlar: <b>{s['total_episodes']} ta</b>\n"
            f"• Jami ko'rishlar: <b>{s['total_views']:,} marta</b>\n"
            f"• Saqlanganlar (Bookmarks): <b>{s['total_bookmarks']:,} ta</b>\n"
            f"• Obunachilar: <b>{s['total_subscribers']:,} ta</b>\n\n"
            f"{ce('star')} <b>Eng Ko'p Ko'rilgan Top-5:</b>\n"
            f"{top_list_str}\n"
            f"{ce('bulb')} <b>Takliflar & Fikrlar:</b>\n"
            f"• Jami kelgan: <b>{s['total_suggestions']} ta</b>\n"
            f"• ⏳ Kutilayotgan: <b>{s['pending_suggestions']} ta</b>\n"
            f"• ✅ Qabul qilingan: <b>{s['approved_suggestions']} ta</b>\n\n"
            f"{ce('settings')} <b>Server & Tizim Holati:</b>\n"
            f"• Server RAM: <b>{ram_str}</b>\n"
            f"• Bot RAM sarfi: <b>{bot_ram_str}</b>\n"
            f"• Kontent bazasi (doramas.db): <b>{s['doramas_db_size']} MB</b>\n"
            f"• Foydalanuvchilar (userdata.db): <b>{s['userdata_db_size']} MB</b>\n"
            f"• Uptime: <b>{uptime_str}</b>\n"
            f"• Aksiya holati: <b>{st_active}</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"<i>Ma'lumotlar jonli SQLite bazasidan yangilandi.</i>"
        )
        markup = kb.admin_stats_kb()
    else:
        stats = await db.get_stats()
        text = (
            f"{ce('stats')} <b>DORAMA HUB — JONLI STATISTIKA</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{ce('friends')} <b>Foydalanuvchilar:</b>\n"
            f"• Jami a'zolar: <b>{stats['total_users']:,} ta</b>\n"
            f"• Bugun qo'shilganlar: <b>+{stats['today_users']} ta</b>\n"
            f"• Telegram Premium: <b>{stats.get('premium_users', 0)} ta</b>\n\n"
            f"{ce('action')} <b>Kino va Seriallar:</b>\n"
            f"• Jami doramalar: <b>{stats['total_doramas']} ta</b>\n"
            f"• Yuklangan qismlar: <b>{stats['total_episodes']} ta</b>\n"
            f"• Jami ko'rishlar: <b>{stats.get('total_views', 0):,} marta</b>\n\n"
            f"{ce('gift')} <b>Aksiya Holati:</b>\n"
            f"• Barcha qismlar: <b>{st_active}</b>\n"
            f"• Cheklov me'yori: <b>{promo['user_count']} / {promo['min_users']} ta</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"<i>Botimizdan maroqli foydalaning! {ce('popcorn')}</i>"
        )
        markup = kb.stats_kb()

    await render_text_screen(event, text, reply_markup=markup)
    if isinstance(event, CallbackQuery):
        await safe_answer(event)


@router.callback_query(F.data == "menu_stats")
async def cb_stats(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await _render_statistics_screen(call)


@router.message(Command("stats"))
@router.message(F.text.in_(["📊 Statistika", "Statistika"]))
async def msg_stats(message: Message, state: FSMContext):
    await state.clear()
    await _render_statistics_screen(message)



# ---------------------------------------------------------------------------
# Qidiruv & Kino Kodi Matn Handlerlari (Kino kodi yoki Nom bo'yicha)
# ---------------------------------------------------------------------------

@router.callback_query(F.data.startswith("search:"))
async def cb_search_page(call: CallbackQuery, state: FSMContext):
    try:
        page = max(0, int(call.data.split(":", 1)[1]))
    except ValueError:
        await safe_answer(call, "Sahifa topilmadi.")
        return
    query = (await state.get_data()).get("search_query")
    if not query:
        await safe_answer(call, "Iltimos, qayta qidiring.", show_alert=True)
        return
    results = await db.search_doramas(query, limit=11, offset=page * 10)
    text = f"{ce('search')} <b>'{html.escape(query)}' bo'yicha natijalar (sahifa {page + 1}):</b>"
    await render_text_screen(call, text, reply_markup=kb.doramas_list_kb(results[:10], prefix="search", page=page, has_next=len(results) > 10))
    await safe_answer(call)


@router.message(StateFilter(None, BotStates.waiting_for_query), F.text, F.text.regexp(r"^\d{1,6}$"))
async def process_numeric_code(message: Message, state: FSMContext, bot: Bot):
    """Foydalanuvchi to'g'ridan-to'g'ri raqam yozganda (Kino Kodi)."""
    await state.clear()
    code = int(message.text.strip())
    d = await db.get_dorama_by_code(code)
    if d:
        if not await is_user_channel_member(bot, message.from_user.id):
            await send_sub_required_notice(message, bot, payload=f"code_{code}")
            return
        await show_dorama_detail(message, d["id"], bot, user_id=message.from_user.id)
    else:
        await message.answer(
            f"{ce('bell')} <b>{code}</b> raqamli dorama topilmadi.\nKodni to'g'ri kiritganingizni tekshiring.",
            reply_markup=kb.back_to_menu_kb(),
            parse_mode=ParseMode.HTML
        )


@router.message(StateFilter(None, BotStates.waiting_for_query), F.text)
async def process_search_query(message: Message, state: FSMContext, bot: Bot):
    if message.text.startswith("/"):
        return

    query = message.text.strip()
    await state.clear()

    # Agar raqam bo'lsa kod bo'yicha qidiramiz
    if query.isdigit():
        code = int(query)
        d = await db.get_dorama_by_code(code)
        if d:
            if not await is_user_channel_member(bot, message.from_user.id):
                await send_sub_required_notice(message, bot, payload=f"code_{code}")
                return
            await show_dorama_detail(message, d["id"], bot, user_id=message.from_user.id)
            return
        else:
            await message.answer(
                f"{ce('bell')} <b>{code}</b> raqamli dorama topilmadi.\nKodni to'g'ri kiritganingizni tekshiring.",
                reply_markup=kb.back_to_menu_kb(),
                parse_mode=ParseMode.HTML
            )
            return

    # Kamida 2 ta harfdan iborat so'zlarnigina qidirish tekshiruvi
    if len(query) < 2:
        await message.answer(
            f"{ce('bell')} <b>Iltimos, qidirish uchun kamida 2 ta harfdan iborat so'z kiriting!</b>\n\n"
            f"<i>Masalan: <code>Doktor</code> yoki <code>101</code></i>",
            reply_markup=kb.back_to_menu_kb(),
            parse_mode=ParseMode.HTML
        )
        return

    results = await db.search_doramas(query, limit=11)
    if not results:
        text = (
            f"{ce('bell')} <b>'{html.escape(query)}'</b> bo'yicha hech narsa topilmadi.\n\n"
            f"{ce('bulb')} <i>Nomini to'g'ri yozganingizni tekshiring yoki kino kodini kiriting (masalan: <code>101</code>).</i>"
        )
        await message.answer(text, reply_markup=kb.back_to_menu_kb(), parse_mode=ParseMode.HTML)
        return

    text = f"{ce('search')} <b>'{html.escape(query)}'</b> bo'yicha topilgan natijalar:"
    await state.update_data(search_query=query)
    markup = kb.doramas_list_kb(results[:10], prefix="search", page=0, has_next=len(results) > 10)
    await message.answer(text, reply_markup=markup, parse_mode=ParseMode.HTML)



def get_inline_thumb_url(poster_url: str | None) -> str:
    """GitHub / jsDelivr yuqori tezlikdagi CDN orqali Telegram Inline thumbnail URL tayyorlaydi."""
    if not poster_url:
        return "https://cdn.jsdelivr.net/gh/zephcodeer/uzkdrama-bot@main/posters/code_101.jpg"
    p = poster_url.strip()
    if p.startswith("http://") or p.startswith("https://"):
        return p
    clean_p = p.lstrip("/\\")
    return f"https://cdn.jsdelivr.net/gh/zephcodeer/uzkdrama-bot@main/{clean_p}"


@router.inline_query()
async def handle_inline_search(inline_query: InlineQuery, bot: Bot):
    """
    Telegram Inline Mode Handler:
    Foydalanuvchi ixtiyoriy chatda @uzkdrama_app <nom yoki kod> deb yozganda
    barcha 430+ ta doramani posteri, qismlar soni va kodi bilan interaktiv va cheksiz (infinite scroll) chiqaradi.
    """
    raw_query = (inline_query.query or "").strip()

    # Telegram Inline cheksiz varaqlash (Infinite Scroll Pagination)
    offset = 0
    if inline_query.offset and inline_query.offset.isdigit():
        offset = max(0, int(inline_query.offset))

    limit = 50  # Telegram Inline API maksimum 50 tagacha bitta sahifada qabul qiladi

    try:
        if raw_query:
            doramas = await db.search_doramas(raw_query, limit=limit, offset=offset)
        else:
            doramas = await db.get_latest_doramas(limit=limit, offset=offset)
    except Exception as e:
        logger.error(f"Inline qidiruvda xatolik: {e}")
        doramas = []

    if not doramas and offset == 0:
        await inline_query.answer(
            results=[],
            cache_time=5,
            is_personal=True,
            switch_pm_text="🔍 Hech narsa topilmadi. Bot orqali qidiring",
            switch_pm_parameter="search_empty"
        )
        return

    try:
        bot_info = await bot.get_me()
        bot_username = bot_info.username or "uzkdrama_app"
    except Exception:
        bot_username = "uzkdrama_app"

    articles = []
    for d in doramas:
        code = d.get("code") or d["id"]
        title = d.get("title", "Nomsiz dorama")
        total_ep = d.get("total_episodes") or 1
        raw_status = (d.get("status") or "Ongoing").strip()
        is_ongoing = "ongo" in raw_status.lower()
        status_text = "Ongoing (Davom etmoqda)" if is_ongoing else "Tugallangan"
        status_badge = ce('green_circle') if is_ongoing else ce('red_circle')
        genre = d.get("genre") or "Dorama"
        country = d.get("country") or "Janubiy Koreya"
        year = d.get("year") or 2026
        thumb = get_inline_thumb_url(d.get("poster_url"))
        raw_desc = (d.get("description") or "").strip()
        short_desc = (raw_desc[:110] + "...") if len(raw_desc) > 113 else raw_desc

        desc_line = f"╭────────────\n╰► Qismlar soni: {total_ep} ta ({status_text})"

        msg_text = (
            f'<a href="{thumb}">&#8203;</a>'
            f"🎬 <b>{html.escape(str(title))}</b>\n\n"
            f"🔑 <b>Kino kodi:</b> <code>{code}</code>\n"
            f"🎞 <b>Qismlar soni:</b> {total_ep} qism\n"
            f"📊 <b>Holati:</b> {status_badge} {status_text}\n"
            f"🎭 <b>Janri:</b> {html.escape(str(genre))}\n"
            f"🌍 <b>Davlat:</b> {html.escape(str(country))} ({year})\n"
        )
        if short_desc:
            msg_text += f"\n<i>{html.escape(short_desc)}</i>\n"
        msg_text += f"\n👇 <b>Tomosha qilish uchun pastdagi tugmani bosing:</b>"

        item_kb = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🎬 Doramani tomosha qilish", icon_custom_emoji_id="5348125953090403204",
                    url=f"https://t.me/{bot_username}?start={code}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔍 Boshqa dorama qidirish",
                    switch_inline_query_current_chat=""
                )
            ]
        ])

        articles.append(
            InlineQueryResultArticle(
                id=f"dorama_{code}_{offset}",
                title=title,
                description=desc_line,
                thumbnail_url=thumb,
                thumbnail_width=500,
                thumbnail_height=750,
                input_message_content=InputTextMessageContent(
                    message_text=msg_text,
                    parse_mode=ParseMode.HTML
                ),
                reply_markup=item_kb
            )
        )

    # Keyingi sahifa mavjud bo'lsa next_offset ga uzatamiz (cheksiz skroll)
    next_offset = str(offset + limit) if len(doramas) == limit else ""

    await inline_query.answer(
        results=articles,
        cache_time=10,
        is_personal=True,
        next_offset=next_offset,
        switch_pm_text="🎬 Bot menyusiga o'tish" if not raw_query else f"🔍 '{raw_query}' bo'yicha to'liq natijalar",
        switch_pm_parameter="from_inline"
    )



# ---------------------------------------------------------------------------
# Admin & Kanal Yangi Qismlar Post Tizimi (/post)
# ---------------------------------------------------------------------------

@router.message(Command("post"))
async def cmd_admin_post_episode(message: Message, command: CommandObject, bot: Bot):
    """Admin buyrug'i: Yangi qismni @uz_kdramalar kanaliga chiroyli post qilib chiqaradi.
    Format: /post <kod> [qism] (masalan: /post 168 7 yoki /post 101)
    """
    if not is_admin_user(message.from_user.id):
        return

    args = (command.args or "").strip().split()
    if not args:
        await message.answer(
            "<b>Yangi qismni kanalga chiqarish:</b>\n\n"
            "Format: <code>/post &lt;kino_kodi&gt; [qism_raqami]</code>\n"
            "Masalan:\n"
            "• <code>/post 168 7</code> — 168-doramaning 7-qism posti\n"
            "• <code>/post 101</code> — 101-doramaning oxirgi qismi",
            parse_mode=ParseMode.HTML
        )
        return

    if not args[0].isdigit():
        await message.answer("❌ Kino kodi faqat raqam bo'lishi kerak!")
        return

    code = int(args[0])
    d = await db.get_dorama_by_code(code)
    if not d:
        await message.answer(f"❌ <code>{code}</code> kodli dorama bazada topilmadi!")
        return

    episodes = await db.get_episodes(d["id"])
    if not episodes:
        await message.answer(f"❌ <code>{code}</code> kodli doramaga hali qism yuklanmagan!")
        return

    ep_text = None
    btn_text = None
    if len(args) > 1:
        raw_ep = args[1].strip()
        if raw_ep.isdigit():
            ep_num = int(raw_ep)
            ep_text = f"{ep_num}-qism"
            btn_text = f"🎬 1–{ep_num} qismgacha ko'rish"
        elif "-" in raw_ep:
            parts = raw_ep.split("-")
            if len(parts) == 2 and parts[0].strip().isdigit() and parts[1].strip().isdigit():
                ep_text = f"{parts[0].strip()}–{parts[1].strip()}-qismlar"
                btn_text = f"🎬 {parts[0].strip()}–{parts[1].strip()} qismlarni ko'rish"
                ep_num = int(parts[1].strip())
    if not ep_text:
        ep_num = max(e["episode_number"] for e in episodes)
        ep_text = f"{ep_num}-qism"
        btn_text = f"🎬 1–{ep_num} qismgacha ko'rish"

    title = str(d.get("title", ""))
    safe_title = html.escape(title)
    caption = (
        "🔔 <b>Yangi qism yuklandi!</b>\n"
        "<i>(Oʻzbek tilida)</i>\n"
        "————————————\n"
        f"« <b>{safe_title}</b> »\n\n"
        f"<blockquote><b>1-fasl | {ep_text}</b>\n"
        f"🔑 Kodi: <code>{code}</code></blockquote>\n\n"
        "👇 <b>Tomosha qilish uchun pastdagi tugmani bosing:</b>"
    )

    kb_post = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=btn_text,
            url=f"https://t.me/uzkdrama_app?start={code}"
        )]
    ])

    poster = d.get("poster_url")
    photo_input = None
    if poster:
        if os.path.exists(poster):
            photo_input = FSInputFile(poster)
        else:
            basename = os.path.basename(poster)
            local_fallback = os.path.join(config.BASE_DIR, "posters", basename)
            if os.path.exists(local_fallback):
                photo_input = FSInputFile(local_fallback)
            elif poster.startswith("http"):
                photo_input = poster

    try:
        if photo_input:
            sent = await bot.send_photo(
                chat_id=config.REQUIRED_CHANNEL_ID,
                photo=photo_input,
                caption=caption,
                reply_markup=kb_post,
                parse_mode=ParseMode.HTML
            )
        else:
            sent = await bot.send_message(
                chat_id=config.REQUIRED_CHANNEL_ID,
                text=caption,
                reply_markup=kb_post,
                parse_mode=ParseMode.HTML
            )
        await message.answer(
            f"✅ <b>{safe_title}</b> ({ep_text}) muvaffaqiyatli kanalga joylandi!\n"
            f"🔗 Post ID: <code>{sent.message_id}</code>",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        await message.answer(f"❌ Kanalga yuborishda xatolik: {e}")



@router.message(Command("card"))
@router.message(Command("premyera"))
async def cmd_admin_post_card(message: Message, command: CommandObject, bot: Bot):
    """Admin buyrug'i: Doramaning to'liq luxury premyera kartasini (expandable syujet bilan) kanalga chiqaradi.
    Format: /card <kino_kodi_yoki_nom>
    """
    if not is_admin_user(message.from_user.id):
        return

    arg = (command.args or "").strip()
    if not arg:
        await message.answer(
            "<b>Dorama Premyera Kartasini kanalga chiqarish:</b>\n\n"
            "Format: <code>/card &lt;kino_kodi_yoki_nom&gt;</code>\n"
            "Masalan: <code>/card 480</code> yoki <code>/card Mukammal ish</code>",
            parse_mode=ParseMode.HTML
        )
        return

    if arg.isdigit():
        d = await db.get_dorama_by_code(int(arg))
    else:
        results = await db.search_doramas(arg, limit=1)
        d = results[0] if results else None

    if not d:
        await message.answer(f"❌ <code>{arg}</code> bo'yicha dorama topilmadi!")
        return

    code = d.get("code") or d.get("id")
    title = html.escape(str(d.get("title", "")))
    orig_title = d.get("original_title") or ""
    sub_title = f"<i>({html.escape(orig_title)})</i>" if orig_title and orig_title.lower() != title.lower() else ""

    c_raw = (d.get("country") or "").lower()
    flag = "🇰🇷" if "kore" in c_raw or "korea" in c_raw else ("🇨🇳" if "xitoy" in c_raw or "china" in c_raw else ("🇯🇵" if "yapon" in c_raw or "japan" in c_raw else "🌏"))
    country_name = d.get("country") or "Osiyo"

    episodes = await db.get_episodes(d["id"])
    ep_count = len(episodes)
    raw_status = (d.get("status") or "").lower()
    is_ongoing = "ongo" in raw_status or "davom" in raw_status

    if is_ongoing:
        status_txt = f"{ep_count} qism (Davom etmoqda) ⏳"
        btn_text = f"🎬 1–{ep_count} qismgacha ko'rish"
    else:
        status_txt = f"{ep_count} qism (To'liq yuklangan) ✅" if ep_count else "Tez kunda"
        btn_text = "🎬 Barcha qismlarni ko'rish"

    year = d.get("year") or 2026
    genre = d.get("genre") or "Drama, Romantika"

    raw_desc = (d.get("description") or "Qiziqarli dorama voqealari...").strip()
    safe_desc = html.escape(raw_desc[:400] + ("..." if len(raw_desc) > 400 else ""))

    caption = (
        f"<blockquote>“<b>{title} 🔥</b>”\n"
        f"{sub_title}</blockquote>\n\n"
        f"► <b>Tili:</b> Oʻzbek tilida\n"
        f"► <b>Davlati:</b> {html.escape(str(country_name))} {flag}\n"
        f"► <b>Yili:</b> {year}\n"
        f"► <b>Qismlar:</b> {status_txt}\n"
        f"► <b>Janri:</b> {html.escape(str(genre))}\n"
        f"► <b>Kodi:</b> <code>{code}</code>\n\n"
        f"<blockquote expandable>🎬 <b>Qisqacha syujet:</b>\n"
        f"{safe_desc}</blockquote>\n\n"
        f"👇 <b>Tomosha qilish uchun pastdagi tugmani bosing:</b>"
    )

    kb_card = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=btn_text,
            url=f"https://t.me/uzkdrama_app?start={code}"
        )]
    ])

    poster = d.get("poster_url")
    photo_input = None
    if poster:
        if os.path.exists(poster):
            photo_input = FSInputFile(poster)
        else:
            basename = os.path.basename(poster)
            local_fallback = os.path.join(config.BASE_DIR, "posters", basename)
            if os.path.exists(local_fallback):
                photo_input = FSInputFile(local_fallback)
            elif poster.startswith("http"):
                photo_input = poster

    try:
        if photo_input:
            sent = await bot.send_photo(
                chat_id=config.REQUIRED_CHANNEL_ID,
                photo=photo_input,
                caption=caption,
                reply_markup=kb_card,
                parse_mode=ParseMode.HTML
            )
        else:
            sent = await bot.send_message(
                chat_id=config.REQUIRED_CHANNEL_ID,
                text=caption,
                reply_markup=kb_card,
                parse_mode=ParseMode.HTML
            )
        await message.answer(
            f"✅ <b>{title}</b> premyera kartasi kanalga muvaffaqiyatli joylandi!\n"
            f"🔗 Post ID: <code>{sent.message_id}</code>",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        await message.answer(f"❌ Xatolik: {e}")


@router.message(Command("restore_btn"))
async def cmd_admin_restore_button(message: Message, command: CommandObject, bot: Bot):
    """Admin buyrug'i: Kanaldagi har qanday postga yo'qolgan inline tugmani qayta ulaydi.
    Format: /restore_btn <post_id> <kino_kodi>
    Masalan: /restore_btn 24 480
    """
    if not is_admin_user(message.from_user.id):
        return

    args = (command.args or "").strip().split()
    if len(args) < 2 or not args[0].isdigit() or not args[1].isdigit():
        await message.answer(
            "<b>Kanal postiga tugma ulash:</b>\n\n"
            "Format: <code>/restore_btn &lt;post_id&gt; &lt;kino_kodi&gt;</code>\n"
            "Masalan: <code>/restore_btn 24 480</code>",
            parse_mode=ParseMode.HTML
        )
        return

    post_id = int(args[0])
    code = int(args[1])
    d = await db.get_dorama_by_code(code)
    if not d:
        await message.answer(f"❌ <code>{code}</code> kodli dorama bazada topilmadi!")
        return

    episodes = await db.get_episodes(d["id"])
    ep_count = len(episodes)
    raw_status = (d.get("status") or "").lower()
    is_ongoing = "ongo" in raw_status or "davom" in raw_status
    btn_text = f"🎬 1–{ep_count} qismgacha ko'rish" if is_ongoing else "🎬 Barcha qismlarni ko'rish"

    kb_restored = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=btn_text, url=f"https://t.me/uzkdrama_app?start={code}")]
    ])

    try:
        await bot.edit_message_reply_markup(
            chat_id=config.REQUIRED_CHANNEL_ID,
            message_id=post_id,
            reply_markup=kb_restored
        )
        await message.answer(
            f"✅ Post <code>{post_id}</code> ga «<b>{html.escape(str(d['title']))}</b>» tugmasi muvaffaqiyatli ulandi!",
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        await message.answer(f"❌ Tugma ulashda xatolik: {e}")

@router.edited_channel_post()
async def on_channel_post_edited(message: Message, bot: Bot):
    """Kanalda post tahrirlanganda (masalan Premium emoji qo'yilganda) bot tugmasini avtomatik qayta ulab qo'yadi."""
    if message.chat.id != config.REQUIRED_CHANNEL_ID and message.chat.username != config.REQUIRED_CHANNEL_USERNAME:
        return

    # Agar tugma o'chib ketgan bo'lsa
    if not message.reply_markup or not message.reply_markup.inline_keyboard:
        text = message.caption or message.text or ""
        import re
        match = re.search(r"(?:kod|kodi)[\s:–—\-]+(\d+)", text, re.IGNORECASE)
        if match:
            code = int(match.group(1))
            d = await db.get_dorama_by_code(code)
            if d:
                episodes = await db.get_episodes(d["id"])
                ep_count = len(episodes)
                raw_status = (d.get("status") or "").lower()
                is_ongoing = "ongo" in raw_status
                btn_text = f"🎬 1–{ep_count} qismgacha ko'rish" if is_ongoing else "🎬 Barcha qismlarni ko'rish"
                kb_restored = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text=btn_text, url=f"https://t.me/uzkdrama_app?start={code}")]
                ])
                try:
                    await bot.edit_message_reply_markup(
                        chat_id=message.chat.id,
                        message_id=message.message_id,
                        reply_markup=kb_restored
                    )
                except Exception:
                    pass


async def auto_git_update_loop(bot: Bot):
    """Har 15 daqiqada GitHub omborini tekshiradi (Silent Background Daemon).
    Yangi commit aniqlansa, avtomatik 'git pull' qilib botni qayta yuklaydi."""
    await asyncio.sleep(180)  # Bot ishga tushishi bilan darhol boshlamaslik (3 daqiqa kutish)
    while True:
        try:
            await asyncio.sleep(900)  # Har 15 daqiqada (stabil va xavfsiz)
            success, result_text = await asyncio.to_thread(execute_git_update)
            if success and result_text != "ALREADY_UP_TO_DATE":
                logger.info(f"🚀 [AUTO-UPDATE] Yangilanish muvaffaqiyatli yuklandi: {result_text}")
                summary_lines = [l.strip() for l in result_text.splitlines() if l.strip()][:5]
                update_msg = (
                    f"{ce('party')} <b>AVTOMATIK YANGILANISH (15-minutlik foniy sikl):</b>\n\n"
                    f"<code>{html.escape(chr(10).join(summary_lines))}</code>\n\n"
                    f"{ce('restart')} Bot yangi kod va baza bilan avtomatik qayta ishga tushmoqda..."
                )
                for admin_id in config.ADMIN_IDS:
                    try:
                        await bot.send_message(
                            chat_id=admin_id,
                            text=update_msg,
                            parse_mode=ParseMode.HTML
                        )
                    except Exception:
                        pass
                await asyncio.sleep(2)
                sys.stdout.flush()
                sys.stderr.flush()
                executable = sys.executable
                args = [executable] + sys.argv
                try:
                    os.execvp(executable, args)
                except Exception:
                    try:
                        os.execv(executable, args)
                    except Exception:
                        os._exit(0)
        except Exception as e:
            logger.warning(f"Avtomatik yangilanish fon siklida ogohlantirish: {e}")


async def auto_backup_loop(bot: Bot):
    """Har 24 soatda faqat ADMIN shaxsiy chatiga userdata.db zaxirasini yuboradi.
    Yangi zaxira yuborilgach, oldingi eski zaxira xabarini avtomatik o'chirib tashlaydi."""
    await asyncio.sleep(300)  # Bot ishga tushgach 5 daqiqadan so'ng ilk zaxira
    last_backup_msg_ids = []

    while True:
        try:
            admin_id = next(iter(config.ADMIN_IDS), None) if getattr(config, "ADMIN_IDS", None) else getattr(config, "ADMIN_ID", None)
            if admin_id:
                userdata_path = os.path.join(config.BASE_DIR, "userdata.db")
                if os.path.exists(userdata_path):
                    size_kb = round(os.path.getsize(userdata_path) / 1024, 1)
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    caption = (
                        f"💾 <b>FOYDALANUVCHILAR BAZASI ZAXIRASI (USERDATA.DB)</b>\n"
                        f"━━━━━━━━━━━━━━━━━━\n"
                        f"👤 Qabul qiluvchi: Admin shaxsiy pochtasi\n"
                        f"📦 Hajmi: <code>{size_kb} KB</code>\n"
                        f"⏰ Vaqti: <code>{now_str}</code>\n"
                        f"━━━━━━━━━━━━━━━━━━\n"
                        f"🛡️ VIP a'zolar, buyurtmalar va foydalanuvchilar to'liq saqlandi.\n"
                        f"<i>(Eski zaxira fayli chatni to'ldirmaslik uchun avtomatik o'chirildi)</i>"
                    )
                    doc = FSInputFile(userdata_path)
                    new_msg = await bot.send_document(
                        chat_id=admin_id,
                        document=doc,
                        caption=caption,
                        parse_mode=ParseMode.HTML
                    )

                    # Eski zaxira xabar(lar)ini o'chirib tashlash (Chat toza turishi uchun)
                    for old_msg_id in last_backup_msg_ids:
                        try:
                            await bot.delete_message(chat_id=admin_id, message_id=old_msg_id)
                        except Exception:
                            pass
                    last_backup_msg_ids = [new_msg.message_id]

            await asyncio.sleep(86400)  # Har 24 soatda bir marta
        except Exception as e:
            logger.warning(f"Avtomatik backup siklida ogohlantirish: {e}")
            await asyncio.sleep(3600)


PENDING_DROPS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts", "pending_drops.json")


def _load_pending_drops() -> dict:
    if os.path.exists(PENDING_DROPS_PATH):
        try:
            with open(PENDING_DROPS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _save_pending_drops(data: dict) -> None:
    tmp = PENDING_DROPS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PENDING_DROPS_PATH)


def _pending_item_from_text(msg_id: str, txt: str) -> dict:
    """Rebuild a pending drop from the admin message text (hosted bot has no pending_drops.json)."""
    m_title = re.search(r"Nomi:\s*(.+)", txt)
    m_ep = re.search(r"Qism:\s*(\d+)", txt)
    m_q = re.search(r"\((\d+p)\)", txt)
    quality = m_q.group(1) if m_q else "720p"
    raw_title = m_title.group(1).strip() if m_title else f"Dorama #{msg_id}"
    first_id = int(msg_id) if str(msg_id).isdigit() else 0
    items = []
    m_list = re.search(r"Qismlar:\s*(.+)", txt)
    if m_list:
        for label, sid in re.findall(r"([\d,\-]+)=(\d+)", m_list.group(1)):
            if "," in label:
                eps = [int(x) for x in label.split(",") if x]
            elif "-" in label:
                lo, hi = (int(x) for x in label.split("-", 1))
                eps = list(range(lo, hi + 1))
            else:
                eps = [int(label)]
            items.append({"storage_msg_id": int(sid), "ep_list": eps, "quality": quality, "size": 0})
    if not items:
        items = [{"storage_msg_id": first_id, "ep_list": [int(m_ep.group(1)) if m_ep else 1], "quality": quality, "size": 0}]
    return {
        "raw_title": raw_title,
        "ep_list": items[0]["ep_list"],
        "quality": quality,
        "size": 0,
        "storage_msg_id": items[0]["storage_msg_id"],
        "is_micro": False,
        "items": items,
    }


def _pending_sub_items(item: dict) -> list:
    return item.get("items") or [
        {
            "storage_msg_id": item["storage_msg_id"],
            "ep_list": item["ep_list"],
            "quality": item["quality"],
            "size": item.get("size", 0),
        }
    ]


def _pending_all_eps(item: dict) -> list:
    return sorted({e for sub in _pending_sub_items(item) for e in sub["ep_list"]})


async def _ingest_pending_item(ap, dorama_id: int, item: dict) -> None:
    for sub in _pending_sub_items(item):
        await ap.ingest_episodes_to_db(
            dorama_id, sub["ep_list"], sub["storage_msg_id"], sub["quality"], sub.get("size", 0),
            allow_same_quality_update=True,
        )


@router.callback_query(F.data.startswith("adm_rename:"))
async def cb_admin_rename(call: CallbackQuery, state: FSMContext):
    if call.from_user.id not in config.ADMIN_IDS:
        return await call.answer("Ruxsat yo'q", show_alert=True)
    dorama_id = int(call.data.split(":", 1)[1])
    d = await db.get_dorama_by_id(dorama_id)
    if not d:
        return await call.answer("Dorama topilmadi", show_alert=True)
    await state.set_state(AdminRenameState.waiting_title)
    await state.update_data(rename_id=dorama_id)
    await call.message.answer(
        f"✏️ <b>Nomini o'zgartirish</b>\n"
        f"Hozirgi nom: <b>{html.escape(d['title'])}</b> (Kod: <code>{d['code']}</code>)\n\n"
        f"Yangi nomni yozing. Bekor qilish: /cancel",
        parse_mode="HTML",
    )
    await call.answer()


@router.message(AdminRenameState.waiting_title)
async def msg_admin_rename(message: Message, state: FSMContext):
    if message.from_user.id not in config.ADMIN_IDS:
        return
    txt = (message.text or "").strip()
    if txt.lower() in ("/cancel", "bekor"):
        await state.clear()
        return await message.answer("❌ Bekor qilindi.")
    data = await state.get_data()
    result = await db.rename_dorama(int(data.get("rename_id", 0)), txt)
    if not result["ok"]:
        reason = result["reason"]
        if reason == "length":
            return await message.answer("❌ Nom 2 dan 120 gacha belgi bo'lishi kerak. Qayta yozing yoki /cancel:")
        if reason == "same":
            return await message.answer("ℹ️ Bu nom hozirgisi bilan bir xil. Boshqa nom yozing yoki /cancel:")
        if reason == "conflict":
            return await message.answer(
                f"❌ Bu nom boshqa doramada bor: <b>{html.escape(result['other_title'])}</b> "
                f"(Kod: <code>{result['other_code']}</code>). Boshqa nom yozing yoki /cancel:",
                parse_mode="HTML",
            )
        await state.clear()
        return await message.answer("❌ Dorama topilmadi.")
    await state.clear()
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
    import autopilot_donor_listener as ap
    try:
        await asyncio.to_thread(ap.publish_catalog_snapshot, ap.DB_PATH)
    except Exception:
        pass
    await message.answer(
        f"✅ <b>Nom o'zgartirildi</b>\n"
        f"Eski: {html.escape(result['old'])}\n"
        f"Yangi: <b>{html.escape(result['new'])}</b>\n"
        f"<i>Eski nom qidiruv uchun taxallus sifatida saqlandi.</i>",
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("dd_cancel:"))
async def cb_dd_cancel(call: CallbackQuery):
    if call.from_user.id not in config.ADMIN_IDS:
        return await call.answer("Ruxsat yo'q", show_alert=True)
    msg_id = call.data.split(":", 1)[1]
    async with _PENDING_DROPS_LOCK:
        pending = _load_pending_drops()
        pending.pop(msg_id, None)
        _save_pending_drops(pending)
    await call.message.edit_text("❌ Bekor qilindi. Yangi dorama qo'shilmadi.")
    await call.answer()


@router.callback_query(F.data.startswith("dd_new:"))
async def cb_dd_new(call: CallbackQuery):
    if call.from_user.id not in config.ADMIN_IDS:
        return await call.answer("Ruxsat yo'q", show_alert=True)
    msg_id = call.data.split(":", 1)[1]
    item = None
    async with _PENDING_DROPS_LOCK:
        pending = _load_pending_drops()
        item = pending.pop(msg_id, None)
        if item:
            _save_pending_drops(pending)

    if not item:
        item = _pending_item_from_text(msg_id, call.message.text or "")

    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
    import autopilot_donor_listener as ap
    async with ap._open_db() as conn:
        dorama_id = await ap.create_new_dorama(conn, item["raw_title"], is_micro_drama=item.get("is_micro", False))
    if not dorama_id:
        return await call.answer("Dorama yaratib bo'lmadi.", show_alert=True)
    await _ingest_pending_item(ap, dorama_id, item)
    try:
        await asyncio.to_thread(ap.publish_catalog_snapshot, ap.DB_PATH)
    except Exception:
        pass
    await call.message.edit_text(
        f"✅ <b>Yangi dorama qo'shildi!</b>\n🎬 {html.escape(item['raw_title'])} (ID: {dorama_id})\n🎞 Qismlar: {_pending_all_eps(item)}",
        parse_mode="HTML",
    )
    await call.answer("Qo'shildi!")


@router.callback_query(F.data.startswith("dd_attach:"))
async def cb_dd_attach(call: CallbackQuery, state: FSMContext):
    if call.from_user.id not in config.ADMIN_IDS:
        return await call.answer("Ruxsat yo'q", show_alert=True)
    msg_id = call.data.split(":", 1)[1]
    raw_title = f"Storage #{msg_id}"
    fallback_item = None

    async with _PENDING_DROPS_LOCK:
        pending = _load_pending_drops()
        if msg_id in pending:
            raw_title = pending[msg_id].get("raw_title", raw_title)
        else:
            fallback_item = _pending_item_from_text(msg_id, call.message.text or "")
            raw_title = fallback_item["raw_title"]

    await state.set_state(AdminDirectDropState.waiting_code)
    await state.update_data(dd_msg_id=msg_id, fallback_item=fallback_item)
    await call.message.answer(
        f"🔗 <b>{html.escape(raw_title)}</b> ni qaysi kino kodiga ulaymiz?\nKino kodini yozing (masalan: <code>168</code>):",
        parse_mode="HTML",
    )
    await call.answer()


@router.message(AdminDirectDropState.waiting_code)
async def msg_dd_attach_code(message: Message, state: FSMContext):
    if message.from_user.id not in config.ADMIN_IDS:
        return
    txt = (message.text or "").strip()
    if not txt.isdigit():
        return await message.answer("❌ Faqat kino kodini (raqam) yozing, masalan: <code>168</code>", parse_mode="HTML")
    code = int(txt)
    data = await state.get_data()
    msg_id = str(data.get("dd_msg_id", ""))
    fallback_item = data.get("fallback_item")
    d = await db.get_dorama_by_code(code)
    if not d:
        return await message.answer(f"❌ <code>{code}</code> kodli dorama topilmadi. Qayta kiriting:", parse_mode="HTML")

    item = None
    async with _PENDING_DROPS_LOCK:
        pending = _load_pending_drops()
        item = pending.pop(msg_id, None)
        if item:
            _save_pending_drops(pending)

    if not item:
        item = fallback_item

    if not item:
        await state.clear()
        return await message.answer("❌ So'rov ma'lumotlari topilmadi.")

    await state.clear()

    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
    import autopilot_donor_listener as ap
    await _ingest_pending_item(ap, d["id"], item)
    await message.answer(
        f"✅ <b>Biriktirildi!</b>\n🎬 {html.escape(d['title'])} (Kod: <code>{code}</code>)\n🎞 Qismlar: {_pending_all_eps(item)}",
        parse_mode="HTML",
    )


async def main():

    errors = config.validate_bot_config()

    if errors:

        print("\n" + "=" * 60)

        print("BOTNI ISHGA TUSHIRISHDA XATOLIK:")

        for err in errors:

            print(f"  ❌ {err}")

        print("=" * 60 + "\n")

        return



    await db.init_db()



    bot = Bot(

        token=config.BOT_TOKEN,

        default=DefaultBotProperties(parse_mode=ParseMode.HTML)

    )

    dp = Dispatcher()
    dp.message.outer_middleware(UserActivityMiddleware())
    dp.callback_query.outer_middleware(UserActivityMiddleware())
    dp.include_router(router)



    bot_info = None

    for attempt in range(1, 11):

        try:

            bot_info = await bot.get_me()

            break

        except Exception as e:

            logger.warning(f"Telegramga ulanish {attempt}/10 muvaffaqiyatsiz ({e}). 3s kutilmoqda...")

            await asyncio.sleep(3)

    if not bot_info:

        logger.error("Telegram API ga ulanib bo'lmadi!")

        return

    print("\n" + "=" * 50)

    print(f"DORAMA HUB BOTI ISHGA TUSHDI: @{bot_info.username}")

    print(f"Maxfiy Kanal ID: {config.STORAGE_CHANNEL_ID}")

    print("=" * 50 + "\n")



    # Telegram bot rasmiy menyusi va buyruqlarini ro'yxatdan o'tkazish

    try:

        commands = [

            BotCommand(command="start", description="🎬 Botni qayta ishga tushirish"),

            BotCommand(command="menu", description="📱 Asosiy menyuni ochish"),

            BotCommand(command="categories", description="📁 Kategoriyalar va Janrlar"),

            BotCommand(command="search", description="🔍 Dorama qidirish (nomi yoki kodi)"),

            BotCommand(command="top", description="🔥 Eng ko'p ko'rilgan doramalar"),

            BotCommand(command="bookmarks", description="⭐️ Saqlangan doramalaringiz"),

            BotCommand(command="vip", description="💎 VIP a'zolik (barcha qismlar)"),

            BotCommand(command="stats", description="📊 Jonli statistika"),

            BotCommand(command="help", description="ℹ️ Yordam va ma'lumot"),

        ]

        await bot.set_my_commands(commands)

        await bot.set_chat_menu_button(menu_button=MenuButtonCommands())

        print("✅ Telegram doimiy 'Menu' tugmasi va buyruqlar to'liq o'rnatildi.")



        # Faqat admin uchun maxsus /update buyrug'i

        try:

            admin_commands = commands + [
            BotCommand(command="orders", description="💳 Kutilayotgan VIP buyurtmalar"),
            BotCommand(command="update", description="🚀 GitHub'dan yangilash"),
            BotCommand(command="card", description="🎴 Dorama kartasini kanalga joylash"),
            BotCommand(command="post", description="🔔 Yangi qismni kanalga chiqarish"),
            BotCommand(command="finish_promo", description="🎁 100 ta a'zoga 3 oylik VIP berish & Aksiyani yopish"),
            BotCommand(command="restore_btn", description="🛠 Kanal postlariga tugma ulash"),
            BotCommand(command="ongoing", description="🟢 Davom etayotgan seriallar"),
            BotCommand(command="autopilot", description="⚡ Avtopilot holati va jurnali")
        ]

            for admin_id in config.ADMIN_IDS:
                try:
                    await bot.set_my_commands(admin_commands, scope=BotCommandScopeChat(chat_id=admin_id))
                except Exception as adm_err:
                    logger.warning(f"Admin {admin_id} buyruqlarini sozlashda ogohlantirish: {adm_err}")

        except Exception as e:

            logger.warning(f"Admin buyruqlarini sozlashda ogohlantirish: {e}")



    except Exception as e:

        logger.warning(f"Menyu tugmasini sozlashda xatolik: {e}")



    try:

        await bot.delete_webhook(drop_pending_updates=False)

        _create_logged_task(memory_cleanup_loop())
        _create_logged_task(auto_git_update_loop(bot))
        _create_logged_task(auto_backup_loop(bot))
        await dp.start_polling(bot)

    finally:

        await bot.session.close()





@router.callback_query(F.data == "ignore")
async def cb_ignore_callback(call: CallbackQuery):
    await safe_answer(call, "Siz hozir shu fasldasiz!")


if __name__ == "__main__":

    try:

        asyncio.run(main())

    except (KeyboardInterrupt, SystemExit):

        print("Bot to'xtatildi.")




