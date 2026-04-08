import asyncio
from aiogram import F, Router
from aiogram.types import (
    Message,
    CallbackQuery,
    InputMediaAnimation,
    InputMediaPhoto,
    InputMediaVideo,
    InlineKeyboardMarkup,
)
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton

import app.keyboards as kb
import app.database.requests as rq

from config import CHANNEL_ID, MANAGER_ID

DEFAULT_PHOTO = "AgACAgIAAxkBAAIHIGlipw1ZRAxVoSQvT-LrrGtWbi2YAAI4Emsb1_MRS5DVr4TMS7h4AQADAgADeQADOAQ"

client_router = Router()


class Service_state(StatesGroup):
    Service_text = State()


class Individual_order_state(StatesGroup):
    Individual_text = State()


class Corporate_clients_state(StatesGroup):
    Corporate_clients_text = State()


class ShopState(StatesGroup):
    selected_category = State()
    items = State()
    current_page = State()
    price_range = State()


async def check_subscription(channel_id: str, user_id: int, message: Message) -> bool:
    try:
        chat_member = await message.bot.get_chat_member(
            chat_id=channel_id, user_id=user_id
        )
        return chat_member.status != "left"
    except Exception as e:
        print(f"Ошибка при проверке подписки: {e}")
        return False


@client_router.message(CommandStart())
async def start_command(message: Message, command: CommandObject, state: FSMContext):
    await state.clear()
    await rq.add_user(message.from_user.id, message.from_user.username, command.args)

    referral = await rq.get_user(command.args)

    if referral:
        if referral.number_of_referrals == 3:
            is_subscribed = await check_subscription(
                f"@{CHANNEL_ID}", referral.telegram_id, message
            )
            if is_subscribed:
                await message.bot.send_message(
                    chat_id=referral.telegram_id,
                    text="<b>🎉 Поздравляем!</b>\nТы получаешь скидку 5к!",
                )
            else:
                await message.bot.send_message(
                    chat_id=referral.telegram_id,
                    text="Для скидки необходимо подписаться на наш канал!",
                    reply_markup=kb.sub_btn,
                )

    await message.answer(
        """👋 Здравствуйте!

Меня зовут <b>Антон Никулин</b> и я поздравляю, теперь у вас есть возможность <b>выгодно</b> приобретать ювелирные украшения! 💎

Специально для вас я создал <b>закрытый шоурум</b> прямо здесь! ✨

⬇️ Вам остается только выбрать ниже кнопку <b>«магазин украшений»</b> и появится список изделий на ваш бюджет!

🛠 Требуется отремонтировать или обновить ваше украшение? Жмите кнопку <b>«Сервис»</b>, наш специалист решит вашу задачу.

💼 И нажмите кнопку <b>«корпоративные подарки»</b>, чтобы получить лучшее предложение для вашей компании!

🎁 Чуть не забыл: у меня для вас <b>подарок</b>. Нажмите на кнопку и он ваш!

С нами просто, правда? 😉"""
    )
    await asyncio.sleep(1)
    await message.answer("Меню", reply_markup=kb.main_menu)


@client_router.callback_query(F.data == "check_subscription")
async def callback_check_subscription(callback: CallbackQuery):
    is_subscribed = await check_subscription(
        f"@{CHANNEL_ID}", callback.from_user.id, callback.message
    )
    if is_subscribed:
        await callback.message.edit_text(
            "<b>🎉 Поздравляем!</b>\nТы получаешь скидку 5к!"
        )
    else:
        await callback.answer(
            "Вы еще не подписались на канал. Пожалуйста, подпишитесь и нажмите снова.",
            show_alert=True,
        )


@client_router.message(Command("menu"))
async def menu_command(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Меню", reply_markup=kb.main_menu)


@client_router.callback_query(F.data == "Present")
async def callback_present(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Пригласи 3-х друзей и получи скидку 5к!\n\n" "Ваша ссылка на подарок 🎁\n",
        reply_markup=kb.bonus_url(callback.from_user.id),
    )


@client_router.callback_query(F.data == "Decoration")
async def callback_decoration(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()

    # Применяем надежную логику и здесь, так как вход может быть с разного типа сообщений
    try:
        await callback.message.edit_text(
            "<b>Выберите категорию украшения:</b>", reply_markup=kb.categories_menu
        )
    except Exception:
        try:
            await callback.message.delete()
            await callback.message.answer(
                "<b>Выберите категорию украшения:</b>",
                reply_markup=kb.categories_menu,
                parse_mode="HTML",
            )
        except Exception:
            try:
                await callback.message.edit_reply_markup(reply_markup=None)
            except:
                pass
            await callback.message.answer(
                "<b>Выберите категорию украшения:</b>",
                reply_markup=kb.categories_menu,
                parse_mode="HTML",
            )


@client_router.callback_query(F.data.startswith("category_"))
async def callback_category_select(callback: CallbackQuery, state: FSMContext):
    category = callback.data.split("_")[1]

    items = await rq.get_items_by_category(category)

    if not items:
        await callback.answer(
            "К сожалению, товаров в этой категории сейчас нет в наличии.",
            show_alert=True,
        )
        return

    await state.set_state(ShopState.selected_category)
    await state.update_data(selected_category=category)

    price_ranges_defs = [
        ("0-10000", 0, 10000),
        ("10.000-50.000", 10000, 50000),
        ("50.000-100.000", 50000, 100000),
        ("100.000-250.000", 100000, 250000),
        ("250.000-500.000", 250000, 500000),
    ]

    available_ranges = set()
    for item in items:
        for r_key, r_min, r_max in price_ranges_defs:
            if r_min <= item.price <= r_max:
                available_ranges.add(r_key)

    sorted_available_ranges = [
        r[0] for r in price_ranges_defs if r[0] in available_ranges
    ]

    if not sorted_available_ranges:
        await callback.answer(
            "Товары есть, но они не попадают в известные диапазоны цен.",
            show_alert=True,
        )
        return

    await callback.answer()

    if len(sorted_available_ranges) == 1:
        target_range = sorted_available_ranges[0]
        await show_catalog_by_range(callback, state, category, target_range)
    else:
        # Здесь тоже используем Edit -> Delete -> New
        text = f"<b>Категория: {category}</b>\nВыберите ваш бюджет 💸"
        markup = kb.create_price_menu(sorted_available_ranges)

        try:
            await callback.message.edit_text(text, reply_markup=markup)
        except Exception:
            try:
                await callback.message.delete()
                await callback.message.answer(
                    text, reply_markup=markup, parse_mode="HTML"
                )
            except Exception:
                try:
                    await callback.message.edit_reply_markup(reply_markup=None)
                except:
                    pass
                await callback.message.answer(
                    text, reply_markup=markup, parse_mode="HTML"
                )


@client_router.callback_query(F.data == "Service")
async def callback_service(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()

    # Логика перехода: Edit -> Delete -> New
    text = "<b>🛠 Ремонт украшений</b>\n\nНапишите ваш вопрос:"
    markup = kb.back_to_menu

    try:
        cls_mes = await callback.message.edit_text(text, reply_markup=markup)
    except Exception:
        try:
            await callback.message.delete()
            cls_mes = await callback.message.answer(
                text, reply_markup=markup, parse_mode="HTML"
            )
        except Exception:
            try:
                await callback.message.edit_reply_markup(reply_markup=None)
            except:
                pass
            cls_mes = await callback.message.answer(
                text, reply_markup=markup, parse_mode="HTML"
            )

    await state.set_state(Service_state.Service_text)
    await state.update_data(Service_text=cls_mes)


@client_router.message(Service_state.Service_text)
async def process_service_message(message: Message, state: FSMContext):
    data = await state.get_data()
    cls_mes = data.get("Service_text")
    if cls_mes:
        try:
            await cls_mes.edit_reply_markup(reply_markup=None)
        except:
            pass

    if message.photo:
        text = message.caption
    else:
        try:
            text = message.text
        except Exception:
            text = " "

    if message.from_user.username:
        await message.answer(
            "📱 Ваше сообщение отправлено менеджеру.\n"
            "Он свяжется с вами в ближайшее время."
        )

        await message.bot.send_message(
            chat_id=MANAGER_ID,
            text=f"<b>🛠 Вопрос по ремонту</b> от @{message.from_user.username}:\n\n{text}",
        )

    else:
        await message.answer(
            "<b>🔒 Ваш профиль закрыт.</b>\n\n"
            "Чтобы менеджер смог вам ответить, пожалуйста, начните диалог первым, нажав на кнопку ниже. "
            "Это необходимо из-за настроек приватности вашего аккаунта.",
            reply_markup=kb.btn_manager_callback(
                question=f"🛠 Вопрос по ремонту\n\n{text}"
            ),
        )

    await message.answer("Меню", reply_markup=kb.main_menu)
    await state.clear()


@client_router.callback_query(F.data == "Individual_order")
async def callback_individual_order(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()

    text = "<b>🙋‍♂️ Индивидуальный заказ</b>\n\nНапишите ваш вопрос:"
    markup = kb.back_to_menu

    try:
        cls_mes = await callback.message.edit_text(text, reply_markup=markup)
    except Exception:
        try:
            await callback.message.delete()
            cls_mes = await callback.message.answer(
                text, reply_markup=markup, parse_mode="HTML"
            )
        except Exception:
            try:
                await callback.message.edit_reply_markup(reply_markup=None)
            except:
                pass
            cls_mes = await callback.message.answer(
                text, reply_markup=markup, parse_mode="HTML"
            )

    await state.set_state(Individual_order_state.Individual_text)
    await state.update_data(Individual_text=cls_mes)


@client_router.message(Individual_order_state.Individual_text, F.text)
async def process_individual_order_message(message: Message, state: FSMContext):
    data = await state.get_data()
    cls_mes = data.get("Individual_text")

    if cls_mes:
        try:
            await cls_mes.edit_reply_markup(reply_markup=None)
        except:
            pass

    if message.photo:
        text = message.caption
    else:
        try:
            text = message.text
        except Exception:
            text = " "

    if message.from_user.username:
        await message.answer(
            "📱 Ваше сообщение отправлено менеджеру.\n"
            "Он свяжется с вами в ближайшее время."
        )

        await message.bot.send_message(
            chat_id=MANAGER_ID,
            text=f"<b>🙋‍♂️ Вопрос по индивидуальному заказу</b> от @{message.from_user.username}:\n\n{text}",
        )

    else:
        await message.answer(
            "<b>🔒 Ваш профиль закрыт.</b>\n\n"
            "Чтобы менеджер смог вам ответить, пожалуйста, начните диалог первым, нажав на кнопку ниже. "
            "Это необходимо из-за настроек приватности вашего аккаунта.",
            reply_markup=kb.btn_manager_callback(
                question=f"🙋‍♂️ Вопрос по индивидуальному заказу\n\n{text}"
            ),
        )

    await message.answer("Меню", reply_markup=kb.main_menu)
    await state.clear()


@client_router.callback_query(F.data == "Corporate_clients")
async def callback_corporate_clients(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()

    text = "<b>🏛 Корпоративные заказы</b>\n\nНапишите ваш вопрос:"
    markup = kb.back_to_menu

    try:
        cls_mes = await callback.message.edit_text(text, reply_markup=markup)
    except Exception:
        try:
            await callback.message.delete()
            cls_mes = await callback.message.answer(
                text, reply_markup=markup, parse_mode="HTML"
            )
        except Exception:
            try:
                await callback.message.edit_reply_markup(reply_markup=None)
            except:
                pass
            cls_mes = await callback.message.answer(
                text, reply_markup=markup, parse_mode="HTML"
            )

    await state.set_state(Corporate_clients_state.Corporate_clients_text)
    await state.update_data(Corporate_clients_text=cls_mes)


@client_router.message(Corporate_clients_state.Corporate_clients_text, F.text)
async def process_corporate_clients_message(message: Message, state: FSMContext):
    data = await state.get_data()
    cls_mes = data.get("Corporate_clients_text")

    if cls_mes:
        try:
            await cls_mes.edit_reply_markup(reply_markup=None)
        except:
            pass

    if message.photo:
        text = message.caption
    else:
        try:
            text = message.text
        except Exception:
            text = " "

    if message.from_user.username:
        await message.answer(
            "📱 Ваше сообщение отправлено менеджеру.\n"
            "Он свяжется с вами в ближайшее время."
        )

        await message.bot.send_message(
            chat_id=MANAGER_ID,
            text=f"<b>🏛 Вопрос по корпоративным заказам</b> от @{message.from_user.username}:\n\n{text}",
        )

    else:
        await message.answer(
            "<b>🔒 Ваш профиль закрыт.</b>\n\n"
            "Чтобы менеджер смог вам ответить, пожалуйста, начните диалог первым, нажав на кнопку ниже. "
            "Это необходимо из-за настроек приватности вашего аккаунта.",
            reply_markup=kb.btn_manager_callback(
                question=f"🏛 Вопрос по корпоративным заказам\n\n{text}"
            ),
        )

    await message.answer("Меню", reply_markup=kb.main_menu)
    await state.clear()


@client_router.callback_query(
    F.data.in_(
        [
            "0-10000",
            "10.000-50.000",
            "50.000-100.000",
            "100.000-250.000",
            "250.000-500.000",
        ]
    )
)
async def handle_price_range(callback: CallbackQuery, state: FSMContext):
    price_range = callback.data
    data = await state.get_data()
    category = data.get("selected_category")

    if not category:
        await callback.answer("Пожалуйста, выберите категорию заново.")
        await callback.message.edit_text(
            "Выберите категорию:", reply_markup=kb.categories_menu
        )
        return

    await callback.answer()
    await show_catalog_by_range(callback, state, category, price_range)


# Вспомогательная функция для показа каталога
async def show_catalog_by_range(
    callback: CallbackQuery, state: FSMContext, category: str, price_range: str
):
    min_price, max_price = map(
        lambda x: int(x.replace(".", "")), price_range.split("-")
    )

    items = await rq.get_items_filtered(category, min_price, max_price)

    if not items:
        # Если товаров нет - редактируем текст обратно на выбор категорий
        await callback.message.edit_text(
            "К сожалению, в этом диапазоне товары закончились.",
            reply_markup=kb.categories_menu,
        )
        return

    await state.update_data(items=items, current_page=1, price_range=price_range)

    item = items[0]
    message_text = (
        f"💎 <b>{item.item_name}</b>\n\n"
        f"✨ {item.description}\n\n"
        f"💰 Цена: {f'{item.price:,}'.replace(',', '.')} руб."
    )

    media_id = str(item.photo).strip() if item.photo else DEFAULT_PHOTO

    callback_manager = True if callback.from_user.username else False

    markup = await kb.get_catalog_keyboard(
        price_range=price_range,
        current_page=1,
        total_items=len(items),
        callback_manager=callback_manager,
    )

    # Формируем объект медиа в зависимости от типа файла
    if media_id.startswith("Cg"):
        InputMediaClass = InputMediaAnimation
        media_type = "animation"
    elif media_id.startswith("BA"):
        InputMediaClass = InputMediaVideo
        media_type = "video"
    else:
        InputMediaClass = InputMediaPhoto
        media_type = "photo"

    media_object = InputMediaClass(
        media=media_id, caption=message_text, parse_mode="HTML"
    )

    # --- ГЛАВНОЕ ИЗМЕНЕНИЕ ---
    try:
        # Попытка №1: Отредактировать сообщение (Превращает Текст -> Фото/Анимацию)
        await callback.message.edit_media(media=media_object, reply_markup=markup)
    except Exception as e:
        print(f"Не удалось отредактировать сообщение (переход Text->Media): {e}")
        # Попытка №2: Если edit не сработал (редкий случай), удаляем и шлем новое
        try:
            await callback.message.delete()
        except:
            pass  # Если уже удалено

        try:
            if media_type == "animation":
                await callback.message.answer_animation(
                    animation=media_id,
                    caption=message_text,
                    parse_mode="HTML",
                    reply_markup=markup,
                )
            elif media_type == "video":
                await callback.message.answer_video(
                    video=media_id,
                    caption=message_text,
                    parse_mode="HTML",
                    reply_markup=markup,
                )
            else:
                await callback.message.answer_photo(
                    photo=media_id,
                    caption=message_text,
                    parse_mode="HTML",
                    reply_markup=markup,
                )
        except Exception as e_send:
            print(f"Ошибка отправки медиа ({media_id}): {e_send}. Ставим заглушку.")
            # Попытка №3: Если файл битый, шлем заглушку
            await callback.message.answer_photo(
                photo=DEFAULT_PHOTO,
                caption=message_text,
                parse_mode="HTML",
                reply_markup=markup,
            )


@client_router.callback_query(kb.CatalogCallback.filter())
async def handle_catalog_pagination(
    callback: CallbackQuery, callback_data: kb.CatalogCallback, state: FSMContext
):
    await callback.answer()
    data = await state.get_data()
    items = data.get("items", [])
    category = data.get("selected_category", "")

    if data.get("price_range") != callback_data.price_range:
        min_price, max_price = map(
            lambda x: int(x.replace(".", "")), callback_data.price_range.split("-")
        )
        items = await rq.get_items_filtered(category, min_price, max_price)
        await state.update_data(items=items, price_range=callback_data.price_range)

    await state.update_data(current_page=callback_data.page)

    callback_manager = True if callback.from_user.username else False

    if 0 < callback_data.page <= len(items):
        item = items[callback_data.page - 1]
        message_text = (
            f"💎 <b>{item.item_name}</b>\n\n"
            f"✨ {item.description}\n\n"
            f"💰 Цена: {f'{item.price:,}'.replace(',', '.')} руб."
        )

        media_id = str(item.photo).strip() if item.photo else DEFAULT_PHOTO

        # Формируем объект медиа в зависимости от типа файла
        if media_id.startswith("Cg"):
            InputMediaClass = InputMediaAnimation
        elif media_id.startswith("BA"):
            InputMediaClass = InputMediaVideo
        else:
            InputMediaClass = InputMediaPhoto

        try:
            await callback.message.edit_media(
                media=InputMediaClass(
                    media=media_id,
                    caption=message_text,
                    parse_mode="HTML",
                ),
                reply_markup=await kb.get_catalog_keyboard(
                    price_range=callback_data.price_range,
                    current_page=callback_data.page,
                    total_items=len(items),
                    callback_manager=callback_manager,
                ),
            )
        except Exception as e:
            await callback.message.edit_media(
                media=InputMediaPhoto(
                    media=DEFAULT_PHOTO,
                    caption=message_text,
                    parse_mode="HTML",
                ),
                reply_markup=await kb.get_catalog_keyboard(
                    price_range=callback_data.price_range,
                    current_page=callback_data.page,
                    total_items=len(items),
                    callback_manager=callback_manager,
                ),
            )
    else:
        await callback.message.edit_text(
            "Товар не найден",
            reply_markup=await kb.get_catalog_keyboard(
                price_range=callback_data.price_range,
                current_page=callback_data.page,
                total_items=len(items),
                callback_manager=callback_manager,
            ),
        )


@client_router.callback_query(F.data == "ignore")
async def contact_manager_ignore(callback: CallbackQuery):
    await callback.answer()


@client_router.callback_query(F.data == "contact_manager")
async def contact_manager(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    if callback.message.caption:
        await state.update_data(original_caption=callback.message.caption)

    await callback.bot.send_message(
        chat_id=MANAGER_ID,
        text=f"<b>💍 Запрос по украшению</b> от @{callback.from_user.username}",
    )
    await callback.message.forward(chat_id=MANAGER_ID)

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⬅️ Назад к товарам", callback_data="back_to_catalog"
                )
            ]
        ]
    )

    if callback.message.caption is not None:
        await callback.message.edit_caption(
            caption="📱 Ваш запрос отправлен менеджеру:\n• Мы ответим в течение 15 минут!",
            reply_markup=markup,
        )
    else:
        await callback.message.edit_text(
            text="📱 Мы отправили ваш запрос менеджеру:\n• Мы ответим в течение 15 минут!",
            reply_markup=markup,
        )


@client_router.callback_query(F.data.in_(["back_to_menu", "back_to_catalog"]))
async def back_to_menu(callback: CallbackQuery, state: FSMContext):
    # ЛОГИКА ДЛЯ "НАЗАД К ТОВАРАМ"
    if callback.data == "back_to_catalog":
        data = await state.get_data()
        category = data.get("selected_category", "")
        if "price_range" in data:
            min_price, max_price = map(
                lambda x: int(x.replace(".", "")), data["price_range"].split("-")
            )
            items = await rq.get_items_filtered(category, min_price, max_price)
            if items:
                await state.update_data(items=items)
                item = items[0]
                message_text = (
                    f"💎 <b>{item.item_name}</b>\n\n"
                    f"✨ {item.description}\n\n"
                    f"💰 Цена: {f'{item.price:,}'.replace(',', '.')} руб."
                )

                media_id = str(item.photo).strip() if item.photo else DEFAULT_PHOTO

                # Формируем объект медиа в зависимости от типа файла
                if media_id.startswith("Cg"):
                    InputMediaClass = InputMediaAnimation
                elif media_id.startswith("BA"):
                    InputMediaClass = InputMediaVideo
                else:
                    InputMediaClass = InputMediaPhoto

                callback_manager = True if callback.from_user.username else False

                try:
                    await callback.message.edit_media(
                        media=InputMediaClass(
                            media=media_id,
                            caption=message_text,
                            parse_mode="HTML",
                        ),
                        reply_markup=await kb.get_catalog_keyboard(
                            price_range=data["price_range"],
                            current_page=1,
                            total_items=len(items),
                            callback_manager=callback_manager,
                        ),
                    )
                except Exception:
                    await callback.message.edit_media(
                        media=InputMediaPhoto(
                            media=DEFAULT_PHOTO,
                            caption=message_text,
                            parse_mode="HTML",
                        ),
                        reply_markup=await kb.get_catalog_keyboard(
                            price_range=data["price_range"],
                            current_page=1,
                            total_items=len(items),
                            callback_manager=callback_manager,
                        ),
                    )
            else:
                await callback.message.edit_text(
                    "К сожалению, в этом диапазоне нет товаров",
                    reply_markup=kb.categories_menu,
                )

    # ЛОГИКА ДЛЯ "НАЗАД В МЕНЮ"
    else:
        await state.clear()

        # 1. Пробуем изменить сообщение
        try:
            await callback.message.edit_text(
                "Выберите действие:",
                reply_markup=kb.main_menu,
            )
        except Exception:
            # 2. Если не вышло (например, было фото) — удаляем и шлем новое
            try:
                await callback.message.delete()
                await callback.message.answer(
                    "Выберите действие:",
                    reply_markup=kb.main_menu,
                )
            except Exception:
                # 3. Если не вышло удалить — удаляем клавиатуру и шлем новое
                try:
                    await callback.message.edit_reply_markup(reply_markup=None)
                except:
                    pass
                await callback.message.answer(
                    "Выберите действие:",
                    reply_markup=kb.main_menu,
                )
    await callback.answer()
