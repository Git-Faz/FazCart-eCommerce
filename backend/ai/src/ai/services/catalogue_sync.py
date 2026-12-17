import hashlib

from langchain_openai import OpenAIEmbeddings

from ai.repositories.product_index import ProductIndexRepository, vector_literal
from ai.schemas.products import index_product


class EmbeddingDependencyError(Exception):
    pass


async def sync_catalogue(
    repository: ProductIndexRepository,
    embeddings: OpenAIEmbeddings,
    embedding_model: str,
    max_products: int,
) -> tuple[int, int]:
    products = await repository.catalogue(max_products)
    documents = [index_product(product) for product in products]
    existing = await repository.existing_hashes()
    digests = {
        product.id: hashlib.sha256(
            f"{embedding_model}\n{product.document}".encode()
        ).hexdigest()
        for product in documents
    }
    changed = [
        product
        for product in documents
        if existing.get(product.id) != digests[product.id]
    ]

    for offset in range(0, len(changed), 100):
        batch = changed[offset : offset + 100]
        try:
            vectors = await embeddings.aembed_documents(
                [product.document for product in batch]
            )
        except Exception as exc:
            raise EmbeddingDependencyError(
                "Could not embed catalogue products"
            ) from exc
        if len(vectors) != len(batch) or any(len(vector) != 1536 for vector in vectors):
            raise EmbeddingDependencyError(
                "Embedding response has an unexpected dimension"
            )
        await repository.upsert(
            [
                (
                    product.id,
                    product.document,
                    vector_literal(vector),
                    digests[product.id],
                )
                for product, vector in zip(batch, vectors, strict=True)
            ]
        )

    # An empty catalogue can result from a misconfigured source connection or
    # permission change. Never interpret it as an instruction to clear the
    # index. Real Core product deletions cascade through the foreign key.
    removed = (
        await repository.remove_missing([product.id for product in products])
        if products
        else 0
    )
    return len(changed), removed
