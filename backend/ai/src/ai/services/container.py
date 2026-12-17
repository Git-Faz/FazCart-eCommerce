from dataclasses import dataclass

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from ai.core.database import Database
from ai.core.settings import Settings
from ai.repositories.product_index import ProductIndexRepository
from ai.services.chat import ChatService
from ai.services.retrieval import RetrievalService


@dataclass(slots=True)
class ApplicationServices:
    database: Database
    repository: ProductIndexRepository
    embeddings: OpenAIEmbeddings | None
    retrieval: RetrievalService | None
    chat: ChatService | None

    async def close(self) -> None:
        await self.database.close()


def build_services(database: Database, settings: Settings) -> ApplicationServices:
    repository = ProductIndexRepository(database)
    embeddings = None
    retrieval = None
    chat = None
    if settings.openai_api_key and settings.openai_api_key.get_secret_value().strip():
        api_key = settings.openai_api_key.get_secret_value()
        embeddings = OpenAIEmbeddings(
            model=settings.openai_embedding_model,
            api_key=api_key,
            request_timeout=30.0,
            max_retries=2,
        )
        retrieval = RetrievalService(
            repository,
            embeddings,
            settings.ai_semantic_similarity_cutoff,
        )
        chat = ChatService(
            ChatOpenAI(
                model=settings.openai_chat_model,
                api_key=api_key,
                temperature=0,
                timeout=30.0,
                max_retries=2,
            )
        )
    return ApplicationServices(
        database=database,
        repository=repository,
        embeddings=embeddings,
        retrieval=retrieval,
        chat=chat,
    )
