from loguru import logger
from aiogram import BaseMiddleware
from aiogram.types import Update, Message, CallbackQuery
from typing import Callable, Dict, Any, Awaitable


class LoggingMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Update, Dict[str, Any]], Awaitable[Any]],
        event: Update,
        data: Dict[str, Any],
    ) -> Any:
        # Определяем тип события и извлекаем информацию о пользователе
        user_id = None
        username = None
        action = None
        details = ""

        # Обработка сообщений
        if event.message:
            user_id = event.message.from_user.id
            username = event.message.from_user.username
            action = "sent message"
            if event.message.text:
                details = f"Text: '{event.message.text[:50]}{'...' if len(event.message.text) > 50 else ''}'"
            elif event.message.sticker:
                details = f"Sticker: {event.message.sticker.file_id}"
            elif event.message.photo:
                details = f"Photo: {event.message.photo[-1].file_id}"

        # Обработка callback-запросов
        elif event.callback_query:
            user_id = event.callback_query.from_user.id
            username = event.callback_query.from_user.username
            action = "clicked button"
            details = f"Callback '{event.callback_query.data}'"

            # Добавляем информацию о типе действия
            if "catalog" in str(event.callback_query.data):
                details += " (catalog navigation)"
            elif "Present" in str(event.callback_query.data):
                details += " (requested present)"
            elif "Decoration" in str(event.callback_query.data):
                details += " (entered decoration menu)"
            elif "contact_manager" in str(event.callback_query.data):
                details += " (contacted manager)"
            elif "back_to_menu" in str(event.callback_query.data):
                details += " (returned to main menu)"

        # Логируем событие
        if user_id:
            logger.info(
                "[USER] {user_id} (@{username}) {action}: {details}",
                user_id=user_id,
                username=username or "N/A",
                action=action,
                details=details,
            )

        # Продолжаем обработку события
        return await handler(event, data)
