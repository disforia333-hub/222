import asyncio
import json
import logging
import os
import secrets
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
import db
from astralgram import issue_asset, AstralGramAPIError

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("astralgram-bot")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()]
CATEGORIES = {"nft_gift", "nft_username", "nft_number", "stars", "verification", "ton", "astralgram_premium"}
CATEGORY_LABELS = {
    "nft_gift": "NFT-подарок", "nft_username": "NFT-юзернейм", "nft_number": "NFT-номер",
    "stars": "Stars", "verification": "Верификация", "ton": "TON", "astralgram_premium": "AstralGram Premium",
}

if not BOT_TOKEN or OWNER_ID <= 0:
    raise RuntimeError("Set BOT_TOKEN and OWNER_ID in .env")

bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


def menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📦 Остатки", callback_data="stock"), InlineKeyboardButton(text="➕ Добавить актив", callback_data="add_help")],
        [InlineKeyboardButton(text="🚀 Выдать актив", callback_data="issue_help"), InlineKeyboardButton(text="📜 История", callback_data="history")],
        [InlineKeyboardButton(text="🛡 Администраторы", callback_data="admins")],
    ])


async def require_admin(message: Message) -> bool:
    if not await db.is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещён.")
        return False
    return True


@dp.message(CommandStart())
async def start(message: Message):
    if await db.is_admin(message.from_user.id):
        await message.answer("<b>ASTRALGRAM · выдача активов</b>\nАдминистративная панель.", reply_markup=menu())
    else:
        await message.answer("ASTRALGRAM BOT работает в закрытом режиме. Доступ отсутствует.")


@dp.message(Command("admin"))
async def admin_panel(message: Message):
    if await require_admin(message):
        await message.answer("<b>Панель управления ASTRALGRAM</b>", reply_markup=menu())


@dp.message(Command("stock"))
async def stock_command(message: Message):
    if not await require_admin(message): return
    rows = await db.list_assets()
    summary = "\\n".join(
        f"{CATEGORY_LABELS.get(r['category'], r['category'])}: {r['status']} — {r['amount']}"
        for r in rows
    )
    await message.answer("<b>Остатки</b>\\n" + (summary if summary else "База пока пуста."))


@dp.callback_query(F.data == "stock")
async def stock_cb(call: CallbackQuery):
    if not await db.is_admin(call.from_user.id):
        await call.answer("Доступ запрещён", show_alert=True); return
    rows = await db.list_assets()
    text = "<b>Остатки</b>\n" + ("\n".join(f"{CATEGORY_LABELS.get(r['category'], r['category'])}: {r['status']} — {r['amount']}" for r in rows) if rows else "База пока пуста.")
    await call.message.answer(text)
    await call.answer()


@dp.callback_query(F.data == "add_help")
async def add_help(call: CallbackQuery):
    if not await db.is_admin(call.from_user.id):
        await call.answer("Доступ запрещён", show_alert=True); return
    await call.message.answer("Добавление актива:\n<code>/addasset CATEGORY ASSET_KEY JSON</code>\nКатегории: " + ", ".join(sorted(CATEGORIES)) + "\nПример: <code>/addasset stars stars-001 {&quot;amount&quot;:100}</code>")
    await call.answer()


@dp.callback_query(F.data == "issue_help")
async def issue_help(call: CallbackQuery):
    if not await db.is_admin(call.from_user.id):
        await call.answer("Доступ запрещён", show_alert=True); return
    await call.message.answer("Выдача одного актива:\n<code>/issue ASSET_ID ASTRALGRAM_USER_ID</code>\nID актива можно посмотреть командой /available. Реальная выдача включится после подключения серверного API AstralGram.")
    await call.answer()


@dp.callback_query(F.data == "history")
async def history_cb(call: CallbackQuery):
    if not await db.is_admin(call.from_user.id):
        await call.answer("Доступ запрещён", show_alert=True); return
    rows = await db.history()
    text = "<b>Последние выдачи</b>\n" + ("\n".join(f"#{r['id']} актив {r['asset_id']} → {r['astralgram_user_id']} · {r['status']}" for r in rows) if rows else "История пуста.")
    await call.message.answer(text)
    await call.answer()


@dp.callback_query(F.data == "admins")
async def admins_cb(call: CallbackQuery):
    if not await db.is_admin(call.from_user.id):
        await call.answer("Доступ запрещён", show_alert=True); return
    await call.message.answer(f"Владелец: <code>{OWNER_ID}</code>\nДобавить администратора: <code>/addadmin TELEGRAM_ID</code>\nУдалить администратора: <code>/deladmin TELEGRAM_ID</code>\nУправлять администраторами может только владелец.")
    await call.answer()


@dp.message(Command("addasset"))
async def addasset(message: Message):
    if not await require_admin(message): return
    parts = (message.text or "").split(maxsplit=3)
    if len(parts) != 4:
        await message.answer("Формат: <code>/addasset CATEGORY ASSET_KEY JSON</code>"); return
    _, category, asset_key, payload_text = parts
    if category not in CATEGORIES or len(asset_key) > 120:
        await message.answer("Неизвестная категория или слишком длинный ASSET_KEY."); return
    try:
        payload = json.loads(payload_text)
        if not isinstance(payload, dict): raise ValueError()
    except ValueError:
        await message.answer("Последний аргумент должен быть корректным JSON-объектом."); return
    try:
        asset_id = await db.add_asset(category, asset_key, json.dumps(payload, ensure_ascii=False), message.from_user.id)
    except Exception as exc:
        log.warning("Could not add asset: %s", type(exc).__name__)
        await message.answer("Не удалось добавить актив. Проверьте, что ASSET_KEY уникален."); return
    await message.answer(f"✅ Актив добавлен. ID: <code>{asset_id}</code> · {CATEGORY_LABELS[category]}")


@dp.message(Command("available"))
async def available(message: Message):
    if not await require_admin(message): return
    rows = await db.list_available(limit=30)
    await message.answer("<b>Доступные активы</b>\n" + ("\n".join(f"ID {r['id']} · {CATEGORY_LABELS.get(r['category'],r['category'])} · <code>{r['asset_key']}</code>" for r in rows) if rows else "Нет доступных активов."))


@dp.message(Command("issue"))
async def issue(message: Message):
    if not await require_admin(message): return
    parts = (message.text or "").split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        await message.answer("Формат: <code>/issue ASSET_ID ASTRALGRAM_USER_ID</code>"); return
    asset_id, target_id = int(parts[1]), parts[2]
    key = secrets.token_urlsafe(24)
    asset = await db.reserve_asset(asset_id, target_id, message.from_user.id, key)
    if not asset:
        await message.answer("Актив не найден или уже зарезервирован/выдан."); return
    try:
        await issue_asset(asset_id=asset_id, category=asset["category"], asset_key=asset["asset_key"],
                          payload=json.loads(asset["payload_json"]), astralgram_user_id=target_id, idempotency_key=key)
    except AstralGramAPIError as exc:
        msg = str(exc)
        status = "unknown" if "uncertain" in msg.lower() or "reconcile" in msg.lower() else "failed"
        await db.finish_issuance(asset_id, key, status, msg)
        await message.answer(f"⚠️ Выдача не подтверждена сервером AstralGram. Статус: <b>{status}</b>. Актив не возвращён в свободный остаток, чтобы избежать двойной выдачи. Причина: {msg}")
        return
    await db.finish_issuance(asset_id, key, "issued", "AstralGram confirmed status=issued")
    await message.answer(f"✅ Сервер AstralGram подтвердил выдачу.\nАктив: <code>{asset_id}</code>\nПолучатель: <code>{target_id}</code>")


@dp.message(Command("addadmin"))
async def addadmin(message: Message):
    if message.from_user.id != OWNER_ID:
        await message.answer("⛔ Только владелец может управлять администраторами."); return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Формат: /addadmin TELEGRAM_ID"); return
    uid = int(parts[1])
    if uid == OWNER_ID:
        await message.answer("Владелец уже имеет полный доступ."); return
    await db.add_admin(uid)
    await message.answer(f"✅ Администратор <code>{uid}</code> добавлен.")


@dp.message(Command("deladmin"))
async def deladmin(message: Message):
    if message.from_user.id != OWNER_ID:
        await message.answer("⛔ Только владелец может управлять администраторами."); return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Формат: /deladmin TELEGRAM_ID"); return
    await db.remove_admin(int(parts[1]))
    await message.answer("Готово. Если ID был администратором, доступ отозван.")


async def main():
    await db.init_db(OWNER_ID, ADMIN_IDS)
    log.info("ASTRALGRAM bot starting; owner_id=%s", OWNER_ID)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
