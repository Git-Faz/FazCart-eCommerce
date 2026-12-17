from langchain_openai import OpenAIEmbeddings

from ai.repositories.product_index import ProductIndexRepository
from ai.schemas.products import Product
from ai.services.retrieval_mode import RetrievalMode


class ServiceDependencyError(Exception):
    pass


class RetrievalService:
    def __init__(
        self,
        repository: ProductIndexRepository,
        embeddings: OpenAIEmbeddings,
        similarity_cutoff: float,
    ) -> None:
        self._repository = repository
        self._embeddings = embeddings
        self._similarity_cutoff = similarity_cutoff

    async def retrieve(
        self, query: str, limit: int, mode: RetrievalMode
    ) -> list[Product]:
        normalized_query = query.strip()
        if not normalized_query:
            return []
        try:
            embedding = await self._embeddings.aembed_query(normalized_query)
            if len(embedding) != 1536:
                raise ServiceDependencyError(
                    "Embedding response has an unexpected dimension"
                )
            products = await self._repository.retrieve(
                normalized_query,
                embedding,
                limit,
                mode,
                self._similarity_cutoff,
            )
        except ServiceDependencyError:
            raise
        except Exception as exc:
            raise ServiceDependencyError(
                "Product retrieval is temporarily unavailable"
            ) from exc

        return products
