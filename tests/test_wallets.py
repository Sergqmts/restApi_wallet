import pytest


@pytest.mark.asyncio
async def test_create_wallet(client):
    response = await client.post("/api/v1/wallets")
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["balance"] == 0.0


@pytest.mark.asyncio
async def test_get_wallet_balance(client, test_wallet):
    response = await client.get(f"/api/v1/wallets/{test_wallet.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_wallet.id
    assert data["balance"] == 1000.0


@pytest.mark.asyncio
async def test_get_wallet_not_found(client):
    response = await client.get(f"/api/v1/wallets/{'123e4567-e89b-12d3-a456-426614174000'}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_deposit(client, test_wallet):
    response = await client.post(
        f"/api/v1/wallets/{test_wallet.id}/operation",
        json={"operation_type": "DEPOSIT", "amount": 500.0}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["operation_type"] == "DEPOSIT"
    assert data["amount"] == 500.0
    assert data["balance"] == 1500.0


@pytest.mark.asyncio
async def test_withdraw(client, test_wallet):
    response = await client.post(
        f"/api/v1/wallets/{test_wallet.id}/operation",
        json={"operation_type": "WITHDRAW", "amount": 300.0}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["operation_type"] == "WITHDRAW"
    assert data["amount"] == 300.0
    assert data["balance"] == 700.0


@pytest.mark.asyncio
async def test_withdraw_insufficient_funds(client, test_wallet):
    response = await client.post(
        f"/api/v1/wallets/{test_wallet.id}/operation",
        json={"operation_type": "WITHDRAW", "amount": 2000.0}
    )
    assert response.status_code == 400
    assert "Insufficient funds" in response.json()["detail"]


@pytest.mark.asyncio
async def test_concurrent_operations():
    import asyncio
    from httpx import AsyncClient, ASGITransport
    from app.main import app
    from app.core.database import get_db, Wallet, Base, async_session
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    import uuid

    TEST_DATABASE_URL = "postgresql+asyncpg://wallet_user:wallet_pass@localhost:5432/wallet_test_db"
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    try:
        session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

        wallet = Wallet(id=str(uuid.uuid4()), balance=1000.0)
        async with session_maker() as session:
            session.add(wallet)
            await session.commit()
            wallet_id = wallet.id

        async def override_get_db():
            async with session_maker() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            tasks = [
                client.post(
                    f"/api/v1/wallets/{wallet_id}/operation",
                    json={"operation_type": "WITHDRAW", "amount": 100.0}
                )
                for _ in range(10)
            ]
            results = await asyncio.gather(*tasks)

        success_count = sum(1 for r in results if r.status_code == 200)
        assert success_count == 10

        async with session_maker() as session:
            from sqlalchemy import select
            result = await session.execute(select(Wallet).where(Wallet.id == wallet_id))
            wallet = result.scalar_one()
            assert wallet.balance == 0.0

    finally:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()
        app.dependency_overrides.clear()