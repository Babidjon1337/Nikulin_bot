from sqlalchemy import select, update, delete

from app.database.models import User, Store, async_session


async def add_user(telegram_id: int, user_name: str, args: str | None) -> None:
    async with async_session() as session:

        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))

        if not user:
            session.add(
                User(
                    telegram_id=telegram_id,
                    user_name=user_name,
                    referrar_by=args,
                )
            )
            user_ref = await session.scalar(
                select(User).where(User.telegram_id == args)
            )
            if args and user_ref:
                await session.execute(
                    update(User)
                    .where(User.telegram_id == args)
                    .values(number_of_referrals=user_ref.number_of_referrals + 1)
                )

        await session.commit()


async def get_user(telegram_id: int) -> User | None:
    async with async_session() as session:
        return await session.scalar(select(User).where(User.telegram_id == telegram_id))


async def get_items_by_category(category: str):
    async with async_session() as session:
        # 1. Загружаем все товары
        result = await session.execute(select(Store))
        all_items = result.scalars().all()

        # 2. Фильтруем внутри Python (это решает проблему регистра для русских букв)
        # Приводим и категорию, и название товара к маленьким буквам (.lower())
        filtered_items = [
            item for item in all_items if category.lower() in item.item_name.lower()
        ]

        return filtered_items


async def get_items_filtered(category: str, min_price: int, max_price: int):
    async with async_session() as session:
        # 1. Фильтруем базой данных по ЦЕНЕ (числа база понимает хорошо)
        result = await session.execute(
            select(Store)
            .where(Store.price >= min_price, Store.price <= max_price)
            .order_by(Store.price)
        )
        items = result.scalars().all()

        # 2. Дополнительно фильтруем по КАТЕГОРИИ через Python
        if category:
            items = [
                item for item in items if category.lower() in item.item_name.lower()
            ]

        return items


# Старая функция для совместимости (можно оставить)
async def get_items(min_price: int, max_price: int):
    return await get_items_filtered(
        category="", min_price=min_price, max_price=max_price
    )


async def update_all_items(all_data: list[list[str]]) -> None:
    async with async_session() as session:
        await session.execute(delete(Store))
        for row in all_data:
            if (
                len(row) >= 4 and "" not in row
            ):  # Проверяем, что есть и ключ, и значение
                item_name, description, price, photo = (
                    row[0],
                    str(row[1]).replace("\\n", "\n").rstrip(),
                    int(row[2]),
                    row[3],
                )
                if item_name:  # Игнорируем пустые ключи
                    session.add(
                        Store(
                            item_name=item_name,
                            description=description,
                            price=price,
                            photo=photo,
                        )
                    )
        await session.commit()


async def get_all_users() -> list[int]:
    async with async_session() as session:
        result = await session.execute(select(User.telegram_id))
        return [row[0] for row in result.fetchall()]
