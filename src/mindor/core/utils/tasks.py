from typing import Awaitable, List, Any
import asyncio

async def gather_or_cancel(*awaitables: Awaitable[Any]) -> List[Any]:
    """`asyncio.gather` that does not leave siblings running after a failure.

    A plain `gather` raises on the first failure but lets the remaining awaitables
    run to completion in the background, where they keep producing side effects
    nobody is waiting for. Here they are cancelled and awaited before the original
    exception propagates.
    """
    tasks = [ asyncio.ensure_future(awaitable) for awaitable in awaitables ]

    try:
        return await asyncio.gather(*tasks)
    except (Exception, asyncio.CancelledError):
        for task in tasks:
            task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)

        raise
