from collections.abc import AsyncGenerator

import fastapi
import httpx
import pytest_asyncio

from lock_service import app


@pytest_asyncio.fixture
async def test_app() -> AsyncGenerator[fastapi.FastAPI, None]:
    app.LOCKS.clear()
    yield app.create_app()
    app.LOCKS.clear()


@pytest_asyncio.fixture
async def client(test_app: fastapi.FastAPI) -> AsyncGenerator[httpx.AsyncClient, None]:
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test"
    ) as async_client:
        yield async_client
