"""Queue clients must not put a read timeout on their Redis connection.

Consumers block on the server side (XREAD while a stream is idle, BRPOP while the
queue is empty). redis-py 8 started defaulting `socket_timeout` to 5 seconds, which
aborts such a read from the client side: a stream pausing that long, for example on
a slow first token, failed although its worker was healthy.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from mindor.core.controller.adapters.services.queue_subscriber.drivers.redis import RedisCommonQueueSubscriberControllerAdapterService
from mindor.core.controller.queue.drivers.redis import RedisControllerQueueService
from mindor.dsl.schema.controller import RedisControllerQueueConfig, RedisQueueSubscriberControllerAdapterConfig

redis_asyncio = pytest.importorskip("redis.asyncio")


@pytest.fixture
def anyio_backend():
    return "asyncio"


class ClientCreated(Exception):
    pass


@pytest.fixture
def created_clients(monkeypatch):
    clients, from_url = [], redis_asyncio.from_url

    def _from_url(*args, **kwargs):
        clients.append(from_url(*args, **kwargs))
        raise ClientCreated()

    monkeypatch.setattr(redis_asyncio, "from_url", _from_url)

    return clients


def _get_socket_timeout(client):
    # Built from the pool so that the library's own default is taken into account.
    pool = client.connection_pool

    return pool.connection_class(**pool.connection_kwargs).socket_timeout


class TestRedisQueueClientTimeout:
    @pytest.mark.anyio
    async def test_dispatcher(self, created_clients):
        service = RedisControllerQueueService(RedisControllerQueueConfig(driver="redis"))

        with pytest.raises(ClientCreated):
            await service._start()

        assert _get_socket_timeout(created_clients[0]) is None

    @pytest.mark.anyio
    async def test_subscriber(self, created_clients):
        config = RedisQueueSubscriberControllerAdapterConfig(type="queue-subscriber", driver="redis")
        service = RedisCommonQueueSubscriberControllerAdapterService(config, MagicMock(workflow_schemas={}), daemon=False)

        with pytest.raises(ClientCreated):
            await service._serve()

        assert _get_socket_timeout(created_clients[0]) is None
