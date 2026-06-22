"""Базовая обвязка для тестов (можете менять под себя).

Что здесь есть:
- `client`   — httpx.AsyncClient, ходит в приложение напрямую (ASGI), без сети.
- `db_session` — отдельная сессия для подготовки данных и проверок в БД.
- `gift_card` — фабрика: создаёт продукт + гифт-карту с нужными параметрами.

Важно про конкуренцию: зависимость `get_db` переопределена так, что КАЖДЫЙ запрос
получает свою сессию против реального Postgres. Это нужно, чтобы тест на
конкурентный доступ (несколько операций по одной карте через asyncio.gather)
действительно проверял блокировки/атомарность, а не гонял всё в одной транзакции.

БД берётся из TEST_DATABASE_URL (по умолчанию — та же dev-база из docker-compose).
Схема создаётся через Base.metadata.create_all, поэтому новые таблицы, которые вы
добавите (журнал операций, обработанные события и т.п.), подхватятся автоматически
— главное, чтобы их модели были импортированы (например, лежали в app/models.py).
"""
import os
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import get_db
from app.main import app
from app.models import Base, GiftCard, Product

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://baxity:baxity_secret@localhost:5432/baxity_test",
)

test_engine = create_async_engine(TEST_DATABASE_URL)
TestSessionLocal = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest_asyncio.fixture(autouse=True)
async def _setup_schema():
    """Создаёт таблицы (идемпотентно) перед тестами."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


async def _override_get_db():
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client():
    """HTTP-клиент к приложению. Каждый запрос → своя сессия (см. модуль-докстринг)."""
    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def db_session():
    """Отдельная сессия для подготовки данных / проверок."""
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def gift_card(db_session: AsyncSession):
    """Фабрика гифт-карт. Пример:

        card = await gift_card(balance="50.00", status="active")
        card = await gift_card(balance="10.00", expires_at=<прошлое>, status="expired")

    Возвращает закоммиченный объект GiftCard (его увидят параллельные запросы).
    Все созданные карты и продукты удаляются после теста.
    """
    created_card_ids: list[uuid.UUID] = []
    created_product_ids: list[uuid.UUID] = []

    async def _make(
        *,
        balance: str | Decimal = "50.00",
        initial_balance: str | Decimal | None = None,
        status: str = "active",
        currency: str = "USD",
        expires_at: datetime | None = None,
        code: str | None = None,
    ) -> GiftCard:
        product = Product(
            id=uuid.uuid4(),
            name="Test Product",
            category="gaming",
            price=Decimal("50.00"),
            currency=currency,
        )
        db_session.add(product)
        await db_session.flush()

        if code is None:
            h = uuid.uuid4().hex[:12].upper()
            code = f"BXTY-{h[0:4]}-{h[4:8]}-{h[8:12]}"
        if expires_at is None:
            expires_at = datetime.now(timezone.utc) + timedelta(days=365)
        balance = Decimal(balance)
        initial = Decimal(initial_balance) if initial_balance is not None else balance

        card = GiftCard(
            id=uuid.uuid4(),
            code=code,
            product_id=product.id,
            initial_balance=initial,
            balance=balance,
            currency=currency,
            status=status,
            expires_at=expires_at,
        )
        db_session.add(card)
        await db_session.commit()

        created_card_ids.append(card.id)
        created_product_ids.append(product.id)
        return card

    yield _make

    # teardown: убираем за собой
    if created_card_ids:
        await db_session.execute(
            delete(GiftCard).where(GiftCard.id.in_(created_card_ids))
        )
    if created_product_ids:
        await db_session.execute(
            delete(Product).where(Product.id.in_(created_product_ids))
        )
    await db_session.commit()
