from contextlib import asynccontextmanager

import pytest

from ai.repositories.product_index import ProductIndexRepository
from ai.services.retrieval_mode import RetrievalMode


class FakeCursor:
    def __init__(self, rows):
        self._rows = rows

    async def fetchall(self):
        return self._rows


class FakeConnection:
    def __init__(self):
        self.calls = []
        self.semantic_scores = [(2, 0.90), (3, 0.20)]

    async def execute(self, query, params=()):
        self.calls.append((query, params))
        if "lower(p.name)" in query:
            return FakeCursor([(9,)])
        if "embedding <=>" in query:
            vector, cutoff, _sort_vector, _limit = params
            assert vector.startswith("[")
            return FakeCursor(
                [
                    (product_id,)
                    for product_id, score in self.semantic_scores
                    if score >= cutoff
                ]
            )
        if "WITH ranked AS" in query:
            ids = params[0]
            return FakeCursor(
                [
                    (product_id, f"Product {product_id}", 100, "Details", [], 1, None)
                    for product_id in ids
                ]
            )
        raise AssertionError(f"Unexpected SQL: {query}")


class FakeDatabase:
    def __init__(self):
        self.connection = FakeConnection()

    @asynccontextmanager
    async def transaction(self):
        yield self.connection


@pytest.mark.asyncio
async def test_semantic_mode_skips_exact_query_and_applies_cutoff() -> None:
    database = FakeDatabase()
    repository = ProductIndexRepository(database)

    products = await repository.retrieve(
        "pc games", [0.1] * 1536, 5, RetrievalMode.SEMANTIC_ONLY, 0.5
    )

    assert [product.id for product in products] == [2]
    assert not any("lower(p.name)" in query for query, _ in database.connection.calls)
    semantic_query, params = next(
        (query, params)
        for query, params in database.connection.calls
        if "embedding <=>" in query
    )
    assert "1 - (embedding <=> %s::vector) >= %s" in semantic_query
    assert params[1] == 0.5


@pytest.mark.asyncio
async def test_hybrid_mode_keeps_exact_matches_below_cutoff() -> None:
    database = FakeDatabase()
    repository = ProductIndexRepository(database)

    products = await repository.retrieve(
        "Product 9", [0.1] * 1536, 5, RetrievalMode.HYBRID, 0.8
    )

    assert [product.id for product in products] == [9, 2]
    assert any("lower(p.name)" in query for query, _ in database.connection.calls)


@pytest.mark.asyncio
async def test_cutoff_can_return_no_semantic_results() -> None:
    database = FakeDatabase()
    repository = ProductIndexRepository(database)

    products = await repository.retrieve(
        "unrelated query", [0.1] * 1536, 5, RetrievalMode.SEMANTIC_ONLY, 0.95
    )

    assert products == []
    assert not any("WITH ranked AS" in query for query, _ in database.connection.calls)
