import asyncio
import logging

from langchain_openai import OpenAIEmbeddings

from ai.core.database import connect_database
from ai.core.settings import get_settings
from ai.services.catalogue_sync import sync_catalogue
from ai.services.container import build_services

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main() -> None:
    settings = get_settings()
    if (
        settings.openai_api_key is None
        or not settings.openai_api_key.get_secret_value().strip()
    ):
        raise RuntimeError("OPENAI_API_KEY is required to synchronize products")
    database = await connect_database(
        settings.ai_database_url,
        timeout=settings.database_connect_timeout_seconds,
    )
    services = None
    try:
        services = build_services(database, settings)
        embeddings = services.embeddings
        if not isinstance(embeddings, OpenAIEmbeddings):
            raise TypeError("OpenAI embeddings are not configured")
        changed, removed = await sync_catalogue(
            repository=services.repository,
            embeddings=embeddings,
            embedding_model=settings.openai_embedding_model,
            max_products=settings.max_sync_products,
        )
        logger.info(
            "Catalogue sync complete: %s embedded, %s removed", changed, removed
        )
    finally:
        if services is not None:
            await services.close()
        else:
            await database.close()


if __name__ == "__main__":
    asyncio.run(main())
