import asyncio

from ai.core.database import connect_database
from ai.core.settings import get_settings
from ai.repositories.migration_runner import apply_migrations


async def main() -> None:
    settings = get_settings()
    database = await connect_database(
        settings.ai_database_url,
        timeout=settings.database_connect_timeout_seconds,
    )
    try:
        await apply_migrations(database)
    finally:
        await database.close()


if __name__ == "__main__":
    asyncio.run(main())
