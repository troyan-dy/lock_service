import asyncio

import httpx
import pytest

HTTP_OK = 200
LOCK_WAIT_TIMEOUT = 0.2
OPERATION_TIMEOUT = 2
TAKE_URL = "/take"
PUT_URL = "/put"
KEY_PARAM = "key"
SHARED_KEY = "shared"


async def _take(client: httpx.AsyncClient, key: str) -> httpx.Response:
    return await client.post(TAKE_URL, params={KEY_PARAM: key})


async def _put(client: httpx.AsyncClient, key: str) -> httpx.Response:
    return await client.post(PUT_URL, params={KEY_PARAM: key})


@pytest.mark.asyncio
async def test_timeout(client: httpx.AsyncClient) -> None:
    response = await _take(client, "123")
    assert response.status_code == HTTP_OK
    assert response.json() is True
    with pytest.raises(TimeoutError):
        async with asyncio.timeout(LOCK_WAIT_TIMEOUT):
            await _take(client, "123")


@pytest.mark.asyncio
async def test_correct_work(client: httpx.AsyncClient) -> None:
    async with asyncio.timeout(OPERATION_TIMEOUT):
        first = await _take(client, "222")
        release = await _put(client, "222")
        second = await _take(client, "222")
    assert first.status_code == HTTP_OK
    assert release.status_code == HTTP_OK
    assert second.status_code == HTTP_OK


@pytest.mark.asyncio
async def test_mutual_exclusion_on_handoff(client: httpx.AsyncClient) -> None:
    await _take(client, SHARED_KEY)
    waiter_one = asyncio.create_task(_take(client, SHARED_KEY))
    waiter_two = asyncio.create_task(_take(client, SHARED_KEY))
    await asyncio.sleep(0)

    await _put(client, SHARED_KEY)
    done, pending = await asyncio.wait(
        {waiter_one, waiter_two},
        timeout=LOCK_WAIT_TIMEOUT,
        return_when=asyncio.FIRST_COMPLETED,
    )
    assert len(done) == 1
    assert len(pending) == 1

    async with asyncio.timeout(OPERATION_TIMEOUT):
        responses = await asyncio.gather(_put(client, SHARED_KEY), *pending)
    assert responses[1].status_code == HTTP_OK


@pytest.mark.asyncio
async def test_independent_keys(client: httpx.AsyncClient) -> None:
    await _take(client, "key-a")
    async with asyncio.timeout(OPERATION_TIMEOUT):
        response = await _take(client, "key-b")
    assert response.status_code == HTTP_OK
    assert response.json() is True


@pytest.mark.asyncio
async def test_put_unlocked_key(client: httpx.AsyncClient) -> None:
    response = await _put(client, "missing")
    assert response.status_code == HTTP_OK
    assert response.json() is True
