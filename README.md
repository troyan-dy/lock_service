# lock_service

Lightweight HTTP lock service built with FastAPI and `asyncio`.

Clients acquire and release named locks over HTTP (`POST /take` and `POST /put`). When a key is already locked, concurrent `/take` requests wait asynchronously until the current holder releases it.

> **Note:** Lock state is kept in memory within a single process, so run a single worker/instance.

## Requirements

- Python 3.13+ (tested on 3.13 and 3.14)
- Docker / Docker Compose (optional, for containerized runs)

## Quick Start

### Run with Docker Compose

```bash
make start
# Stop with:
make stop
```

### Run Locally

```bash
make setup
uvicorn lock_service.app:app --host 0.0.0.0 --port 5000
```

Set the `PORT` environment variable when running `python -m lock_service.app` (defaults to `5000`).

## API

### Acquire a lock

Blocks until the lock for `key` becomes available, then returns `true`.

```bash
curl -X POST "http://localhost:5000/take?key=123"
```

### Release a lock

Releases the lock for `key` and wakes the next waiting caller, returning `true`.

```bash
curl -X POST "http://localhost:5000/put?key=123"
```

## Example with `aiohttp`

See [examples/aiohttp_example.py](examples/aiohttp_example.py):

```python
import asyncio
from contextlib import asynccontextmanager

import aiohttp


@asynccontextmanager
async def distributed_locking(name: str):
    async with aiohttp.ClientSession() as session:
        async with session.post("http://localhost:5000/take", params={"key": name}):
            print(f"Take lock '{name}'")
        try:
            yield
        finally:
            async with session.post("http://localhost:5000/put", params={"key": name}):
                print(f"Put lock '{name}'")


async def task_to_be_blocked(lock_name: str, task_name: str):
    print(f"start {task_name}")
    async with distributed_locking(name=lock_name):
        print(f"start do job at {task_name}")
        await asyncio.sleep(3)
        print(f"finish do job at {task_name}")


async def main():
    coros = [
        task_to_be_blocked(lock_name="any_lock", task_name="Task 1"),
        task_to_be_blocked(lock_name="any_lock", task_name="Task 2"),
    ]
    await asyncio.gather(*coros)


if __name__ == "__main__":
    asyncio.run(main())
```

Output:

```text
start Task 1
start Task 2
Take lock 'any_lock'
start do job at Task 1
finish do job at Task 1
Put lock 'any_lock'
Take lock 'any_lock'
start do job at Task 2
finish do job at Task 2
Put lock 'any_lock'
```

## Development

- `make setup` — install runtime and development dependencies
- `make test` — run `pytest` test suite
- `make lint` — run `mypy` and `flake8` (including `wemake-python-styleguide`)
- `make wps` — run `wemake-python-styleguide` checks only
- `make format` — format code with `black` and `isort`
