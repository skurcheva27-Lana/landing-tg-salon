import logging
import asyncio
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ConversationHandler, filters,
)

from bot.config import BOT_TOKEN
from bot.states import *
from bot.handlers import (
    start, main_menu_callback,
    start_booking, choose_service,
    choose_date, choose_time,
    enter_name, enter_phone, confirm_booking,
    my_bookings, cancel_booking_handler,
    faq_menu, faq_answer, contacts,
    cancel_command, unknown_message,
)
from bot.database import init_db

logging.basicConfig(
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def build_app() -> Application:
    app = Application.builder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            CommandHandler("menu",  start),
        ],
        states={
            MAIN_MENU: [
                CallbackQueryHandler(start_booking,           pattern="^book$"),
                CallbackQueryHandler(my_bookings,             pattern="^my_bookings$"),
                CallbackQueryHandler(cancel_booking_handler,  pattern="^cancel_booking$"),
                CallbackQueryHandler(faq_menu,                pattern="^faq$"),
                CallbackQueryHandler(faq_answer,              pattern="^faq_"),
                CallbackQueryHandler(contacts,                pattern="^contacts$"),
                CallbackQueryHandler(main_menu_callback,      pattern="^main_menu$"),
            ],
            CHOOSING_SERVICE: [
                CallbackQueryHandler(choose_service,     pattern="^service_"),
                CallbackQueryHandler(main_menu_callback, pattern="^main_menu$"),
                CallbackQueryHandler(start_booking,      pattern="^book$"),
            ],
            CHOOSING_DATE: [
                CallbackQueryHandler(choose_date, pattern="^date_"),
                CallbackQueryHandler(choose_date, pattern="^choose_another_date$"),
                CallbackQueryHandler(choose_date, pattern="^book$"),
            ],
            CHOOSING_TIME: [
                CallbackQueryHandler(choose_time, pattern="^time_"),
                CallbackQueryHandler(choose_date, pattern="^choose_another_date$"),
            ],
            ENTERING_NAME:  [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_name)],
            ENTERING_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_phone)],
            CONFIRMING: [
                CallbackQueryHandler(confirm_booking, pattern="^confirm_"),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel_command),
            CommandHandler("start",  start),
            MessageHandler(filters.TEXT & ~filters.COMMAND, unknown_message),
        ],
        allow_reentry=True,
        per_user=True,
        per_chat=True,
    )

    app.add_handler(conv)
    app.add_handler(CommandHandler("cancel", cancel_command))
    return app


async def main():
    await init_db()
    logger.info("БД инициализирована")

    app = build_app()
    logger.info("Бот запущен. Ctrl+C для остановки.")

    await app.initialize()
    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)

    stop = asyncio.Event()
    try:
        await stop.wait()
    except asyncio.CancelledError:
        pass
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен")
