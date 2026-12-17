import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from psycopg import AsyncConnection
from psycopg.conninfo import conninfo_to_dict


class Database:
    """Small serialized async connection wrapper for the MVP service."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection
        self._lock = asyncio.Lock()

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[AsyncConnection]:
        async with self._lock, self._connection.transaction():
            yield self._connection

    async def close(self) -> None:
        await self._connection.close()


async def connect_database(url: str, timeout: float) -> Database:
    options = conninfo_to_dict(url)
    if "@" in options.get("host", ""):
        raise ValueError(
            "Database URL is malformed; URL-encode reserved characters in its credentials"
        )
    connection = await AsyncConnection.connect(
        url,
        connect_timeout=timeout,
        autocommit=True,
    )
    await connection.execute("SET search_path TO public, extensions, ai")
    return Database(connection)
