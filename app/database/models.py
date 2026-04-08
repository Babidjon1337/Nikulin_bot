import asyncio

from sqlalchemy import BigInteger, String, Integer, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, mapped_column, relationship
from sqlalchemy.ext.asyncio import create_async_engine, AsyncAttrs, async_sessionmaker

engine = create_async_engine(url="sqlite+aiosqlite:///app/database/db.sqlite3")

async_session = async_sessionmaker(engine)


class Base(AsyncAttrs, DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    telegram_id = mapped_column(BigInteger, primary_key=True)  # Telegram ID
    user_name = mapped_column(String(255))
    number_of_referrals = mapped_column(
        Integer, default=0
    )  # за 3 бонуса 1 сертификат на 5000 руб
    referrar_by = mapped_column(BigInteger, nullable=True)


class Store(Base):
    __tablename__ = "store"

    id = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_name = mapped_column(String(255))  # Название
    description = mapped_column(String)  # Описание товара
    price = mapped_column(Integer, nullable=False)
    photo = mapped_column(String)


async def async_main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


if __name__ == "__main__":
    asyncio.run(async_main())
