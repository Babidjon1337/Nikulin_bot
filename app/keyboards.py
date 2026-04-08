from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters.callback_data import CallbackData
from urllib.parse import quote

from config import CHANNEL_ID, MANAGER_ID, MANAGER_NAME

# --- ГЛАВНОЕ МЕНЮ ---
main_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="💍 Магазин украшений", callback_data="Decoration")],
        [
            InlineKeyboardButton(
                text="🙋‍♂️ Индивидуальный заказ", callback_data="Individual_order"
            )
        ],
        [
            InlineKeyboardButton(
                text="🏛 Корпоративные заказы", callback_data="Corporate_clients"
            )
        ],
        [
            InlineKeyboardButton(
                text="🛠 Сервисное обслуживание", callback_data="Service"
            )
        ],
        [InlineKeyboardButton(text="🎁 Получить подарок", callback_data="Present")],
    ]
)


# --- НОВОЕ МЕНЮ КАТЕГОРИЙ ---
categories_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="💍 Кольцо", callback_data="category_Кольцо"),
            InlineKeyboardButton(text="💎 Серьги", callback_data="category_Серьги"),
        ],
        [
            InlineKeyboardButton(text="📿 Подвеска", callback_data="category_Подвеска"),
            InlineKeyboardButton(text="✨ Браслет", callback_data="category_Браслет"),
        ],
        [
            InlineKeyboardButton(text="👑 Колье", callback_data="category_Колье"),
            InlineKeyboardButton(text="🔗 Цепь", callback_data="category_Цепь"),
        ],
        [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_to_menu")],
    ]
)


# --- ДИНАМИЧЕСКОЕ МЕНЮ ЦЕН (Вместо prices_menu) ---
def create_price_menu(available_ranges: list[str]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    # Карта названий кнопок (callback_data -> Текст на кнопке)
    ranges_map = {
        "0-10000": "0 - 10.000",
        "10.000-50.000": "10.000 - 50.000",
        "50.000-100.000": "50.000 - 100.000",
        "100.000-250.000": "100.000 - 250.000",
        "250.000-500.000": "250.000 - 500.000",
    }

    for range_key in available_ranges:
        if range_key in ranges_map:
            builder.row(
                InlineKeyboardButton(
                    text=ranges_map[range_key], callback_data=range_key
                )
            )

    builder.row(
        InlineKeyboardButton(text="⬅️ Назад к категориям", callback_data="Decoration")
    )
    return builder.as_markup()


back_to_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_to_menu")]
    ]
)


def bonus_url(telegram_id: str):
    copy_text = f"Присоединяйся к N I K U L I N:\n\nhttps://t.me/nikulin_store_bot?start={telegram_id}"
    share_url = f"https://t.me/share/url?url={quote(copy_text)}"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📤 Отправить другу", url=share_url)],
            [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_to_menu")],
        ]
    )
    return keyboard


def btn_manager_callback(
    question: str,
) -> InlineKeyboardMarkup:

    encode_text = quote(question)
    menager_url = f"https://t.me/{MANAGER_NAME}?text={encode_text}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💬 Написать менеджеру", url=menager_url)]
        ]
    )


sub_btn = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Подписаться на канал", url=f"https://t.me/{CHANNEL_ID}"
            )
        ],
        [InlineKeyboardButton(text="Я подписался", callback_data="check_subscription")],
    ]
)

admin_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Обновить таблицу 🔄", callback_data="update_table"
            )
        ],
        [
            InlineKeyboardButton(
                text="Рассылка всем пользователям 📩", callback_data="message_all_users"
            )
        ],
    ]
)
btn_back_admin = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="⬅️ Назад", callback_data="back_admin"),
        ]
    ]
)
btn_send_msg = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Разослать", callback_data="to_send"),
            InlineKeyboardButton(text="❌ Отменить", callback_data="back_admin"),
        ],
    ]
)


class CatalogCallback(CallbackData, prefix="catalog"):
    price_range: str
    page: int


async def get_catalog_keyboard(
    price_range: str,
    current_page: int,
    total_items: int,
    callback_manager: bool = True,
) -> InlineKeyboardMarkup:

    builder = InlineKeyboardBuilder()

    # Кнопки пагинации
    if total_items > 1:
        prev_page = current_page - 1 if current_page > 1 else total_items
        next_page = current_page + 1 if current_page < total_items else 1

        builder.row(
            InlineKeyboardButton(
                text="<<<",
                callback_data=CatalogCallback(
                    price_range=price_range, page=prev_page
                ).pack(),
            ),
            InlineKeyboardButton(
                text=f"{current_page}/{total_items}", callback_data="ignore"
            ),
            InlineKeyboardButton(
                text=">>>",
                callback_data=CatalogCallback(
                    price_range=price_range, page=next_page
                ).pack(),
            ),
        )

    # Основные кнопки
    if callback_manager:
        builder.row(
            InlineKeyboardButton(
                text="💬 Связь с менеджером", callback_data="contact_manager"
            )
        )
    else:
        builder.row(
            InlineKeyboardButton(
                text="💬 Связь с менеджером", url=f"https://t.me/{MANAGER_NAME}"
            )
        )
    # Возвращаемся не в меню, а к выбору цен или категорий
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="Decoration"))

    return builder.as_markup()
