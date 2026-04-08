"""N I K U L I N"""

import asyncio
import sys
from loguru import logger
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.bot import DefaultBotProperties

from config import BOT_TOKEN
from app.handlers.Client import client_router
from app.handlers.Admin import admin_router
from app.database.models import async_main
from app.middlewares.logging_middleware import LoggingMiddleware


# НАСТРОЙКА ЦВЕТНОГО ЛОГИРОВАНИЯ С ПОДСВЕТКОЙ
logger.remove()

# Определяем цвета для разных уровней
logger.level("INFO", color="<green>")

# Добавляем новый с цветами и форматированием
logger.add(
    sink=sys.stderr,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
    colorize=True,
    level="INFO",
    backtrace=True,
    diagnose=True,
)


bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()

dp.update.middleware(LoggingMiddleware())


async def on_startup(dispatcher: Dispatcher):
    """Функция, вызываемая при запуске бота"""
    logger.info("[SYSTEM] Запуск бота Nikulin Store...")


async def main():
    await async_main()
    dp.include_routers(client_router, admin_router)
    await bot.delete_webhook(drop_pending_updates=True)
    await on_startup(dp)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.warning("Бот остановлен вручную пользователем")
