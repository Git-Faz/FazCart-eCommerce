from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from ai.schemas.products import Product
from ai.services.catalogue_sync import EmbeddingDependencyError, sync_catalogue


def product(product_id: int, name: str = "Laptop") -> Product:
    return Product(
        id=product_id,
        name=name,
        price=1000,
        description="Portable computer",
        categories=["Computers"],
        stock=3,
        imageUrl="https://example.test/image.png",
    )


class FakeRepository:
    def __init__(self) -> None:
        self.hashes: dict[int, str] = {}
        self.upserted: list[int] = []
        self.removed_calls = 0

    async def catalogue(self, _max_products: int) -> list[Product]:
        return [product(1), product(2, "Desktop")]

    async def existing_hashes(self) -> dict[int, str]:
        return self.hashes.copy()

    async def upsert(self, rows) -> None:
        for product_id, _source_text, _vector, digest in rows:
            self.hashes[product_id] = digest
            self.upserted.append(product_id)

    async def remove_missing(self, product_ids: list[int]) -> int:
        self.removed_calls += 1
        missing = set(self.hashes) - set(product_ids)
        for product_id in missing:
            del self.hashes[product_id]
        return len(missing)


@pytest.mark.asyncio
async def test_sync_is_repeatable_and_embeds_only_changed_products() -> None:
    repository = FakeRepository()
    repository.hashes[99] = "stale"
    embeddings = SimpleNamespace(
        aembed_documents=AsyncMock(return_value=[[0.1] * 1536, [0.2] * 1536])
    )

    changed, removed = await sync_catalogue(
        repository, embeddings, "test-embedding", 100
    )

    assert (changed, removed) == (2, 1)
    assert embeddings.aembed_documents.await_count == 1
    embeddings.aembed_documents.reset_mock()

    changed, removed = await sync_catalogue(
        repository, embeddings, "test-embedding", 100
    )

    assert (changed, removed) == (0, 0)
    embeddings.aembed_documents.assert_not_awaited()


@pytest.mark.asyncio
async def test_sync_rejects_unexpected_embedding_dimensions() -> None:
    repository = FakeRepository()
    embeddings = SimpleNamespace(
        aembed_documents=AsyncMock(return_value=[[0.1] * 3, [0.2] * 3])
    )

    with pytest.raises(EmbeddingDependencyError, match="unexpected dimension"):
        await sync_catalogue(repository, embeddings, "test-embedding", 100)

    assert repository.hashes == {}
    assert repository.removed_calls == 0


@pytest.mark.asyncio
async def test_embedding_failure_never_reconciles_existing_index() -> None:
    repository = FakeRepository()
    repository.hashes[99] = "old-hash"
    embeddings = SimpleNamespace(
        aembed_documents=AsyncMock(side_effect=RuntimeError("provider down"))
    )

    with pytest.raises(EmbeddingDependencyError):
        await sync_catalogue(repository, embeddings, "test-embedding", 100)

    assert repository.hashes == {99: "old-hash"}
    assert repository.removed_calls == 0
