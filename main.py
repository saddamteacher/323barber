import asyncio
import logging
import os
from html import escape

from aiohttp import web
from dotenv import load_dotenv
from telegram import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)


NAME, PHONE, DAY, TIME, CONFIRM = range(5)


logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def build_order_text(data: dict, user) -> str:
    username = f"@{user.username}" if user.username else "yo'q"
    full_name = user.full_name or data["name"]

    return (
        "📌 <b>Yangi buyurtma qabul qilindi</b>\n\n"
        f"👤 <b>Ism:</b> {escape(data['name'])}\n"
        f"📞 <b>Telefon:</b> {escape(data['phone'])}\n"
        f"📅 <b>Kun:</b> {escape(data['day'])}\n"
        f"⏰ <b>Vaqt:</b> {escape(data['time'])}\n"
        f"👤 <b>Foydalanuvchi:</b> {escape(full_name)}\n"
        f"🔗 <b>Username:</b> {escape(username)}"
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "Salom! Bu bot orqali sartaroshxonaga yozilishingiz mumkin.\n\n"
        "Ismingizni yuboring:",
        reply_markup=ReplyKeyboardRemove(),
    )
    return NAME


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["name"] = update.message.text.strip()
    contact_keyboard = ReplyKeyboardMarkup(
        [[KeyboardButton("Telefon raqamni yuborish", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await update.message.reply_text(
        "Telefon raqamingizni yuboring yoki qo'lda yozing.",
        reply_markup=contact_keyboard,
    )
    return PHONE


async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message.contact:
        phone = update.message.contact.phone_number
    else:
        phone = update.message.text.strip()

    context.user_data["phone"] = phone
    day_keyboard = ReplyKeyboardMarkup(
        [["Bugun", "Ertaga"], ["Indin", "Boshqa kun"]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await update.message.reply_text(
        "Qaysi kuni kelasiz?",
        reply_markup=day_keyboard,
    )
    return DAY


async def get_day(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["day"] = update.message.text.strip()
    await update.message.reply_text(
        "Soat nechada? Masalan: 10:00 yoki 17:30",
        reply_markup=ReplyKeyboardRemove(),
    )
    return TIME


async def get_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["time"] = update.message.text.strip()

    preview = build_order_text(context.user_data, update.effective_user)
    confirm_keyboard = ReplyKeyboardMarkup(
        [["Tasdiqlash", "Bekor qilish"]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await update.message.reply_text(
        "Buyurtma tayyor. Tasdiqlasangiz guruhga yuboraman.\n\n" + preview,
        reply_markup=confirm_keyboard,
        parse_mode=ParseMode.HTML,
    )
    return CONFIRM


async def confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    answer = update.message.text.strip().lower()

    if answer == "bekor qilish":
        await update.message.reply_text(
            "Buyurtma bekor qilindi. Qaytadan boshlash uchun /start bosing.",
            reply_markup=ReplyKeyboardRemove(),
        )
        context.user_data.clear()
        return ConversationHandler.END

    if answer != "tasdiqlash":
        await update.message.reply_text("Iltimos, 'Tasdiqlash' yoki 'Bekor qilish' tugmasini bosing.")
        return CONFIRM

    group_chat_id = context.bot_data["group_chat_id"]
    order_text = build_order_text(context.user_data, update.effective_user)
    await context.bot.send_message(
        chat_id=group_chat_id,
        text=order_text,
        parse_mode=ParseMode.HTML,
    )
    await update.message.reply_text(
        "Buyurtmangiz qabul qilindi! Tez orada siz bilan bog'lanishadi.",
        reply_markup=ReplyKeyboardRemove(),
    )
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "Jarayon to'xtatildi. Qaytadan boshlash uchun /start bosing.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ConversationHandler.END


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Botda xatolik yuz berdi", exc_info=context.error)


def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} .env ichida berilishi kerak")
    return value


async def health(request: web.Request) -> web.Response:
    return web.Response(text="OK")


async def run_web_server() -> None:
    port = int(os.getenv("PORT", 8080))
    app = web.Application()
    app.router.add_get("/", health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Health-check server {port}-portda ishga tushdi")


async def main() -> None:
    load_dotenv()

    token = get_required_env("BOT_TOKEN")
    group_chat_id = int(get_required_env("GROUP_CHAT_ID"))

    application = Application.builder().token(token).build()
    application.bot_data["group_chat_id"] = group_chat_id

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            PHONE: [
                MessageHandler(filters.CONTACT, get_phone),
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone),
            ],
            DAY: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_day)],
            TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_time)],
            CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, confirm)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    application.add_handler(conv_handler)
    application.add_error_handler(error_handler)

    await run_web_server()

    logger.info("Bot ishga tushdi")
    async with application:
        await application.start()
        await application.updater.start_polling()
        await asyncio.Event().wait()  # to'xtatilguncha ishlaydi


if __name__ == "__main__":
    asyncio.run(main())