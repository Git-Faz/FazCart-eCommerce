from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from starlette.requests import Request

from ai.api.routes import chat, search_products
from ai.schemas.products import Product, index_product
from ai.schemas.requests import ChatRequest, SearchRequest
from ai.services.chat import ChatService
from ai.services.retrieval import RetrievalService
from ai.services.retrieval_mode import RetrievalMode


def make_product(product_id: int) -> Product:
    return Product(
        id=product_id,
        name=f"Product {product_id}",
        price=100,
        description="Canonical detail",
        categories=["category"],
        stock=4,
        imageUrl=None,
    )


def test_index_text_uses_stable_catalogue_fields_only() -> None:
    product = Product(
        id=3,
        name="  Monitor ",
        price=999,
        description="  4K display ",
        categories=["video", "electronics"],
        stock=5,
        imageUrl="https://example.test/image.png",
    )

    indexed = index_product(product)

    assert indexed.id == 3
    assert indexed.document == (
        "Name: Monitor\nCategories: electronics, video\nDescription: 4K display"
    )
    assert "999" not in indexed.document
    assert "stock" not in indexed.document.lower()


@pytest.mark.asyncio
async def test_retrieval_returns_joined_products_from_repository() -> None:
    repository = SimpleNamespace(retrieve=AsyncMock(return_value=[make_product(1)]))
    embeddings = SimpleNamespace(aembed_query=AsyncMock(return_value=[0.1] * 1536))
    service = RetrievalService(repository, embeddings, similarity_cutoff=0.25)

    products = await service.retrieve("Product 1", 5, RetrievalMode.SEMANTIC_ONLY)

    assert [item.id for item in products] == [1]
    assert products[0].description == "Canonical detail"
    repository.retrieve.assert_awaited_once_with(
        "Product 1", [0.1] * 1536, 5, RetrievalMode.SEMANTIC_ONLY, 0.25
    )


@pytest.mark.asyncio
async def test_search_route_uses_retrieval_without_chat_model() -> None:
    retrieval = SimpleNamespace(retrieve=AsyncMock(return_value=[make_product(7)]))
    services = SimpleNamespace(retrieval=retrieval, chat=None)
    request = make_request(services)

    response = await search_products(SearchRequest(query="Product 7"), request)

    assert [product.id for product in response.products] == [7]
    retrieval.retrieve.assert_awaited_once_with(
        "Product 7", 10, RetrievalMode.SEMANTIC_ONLY
    )


@pytest.mark.asyncio
async def test_chat_uses_retrieval_results_and_returns_their_ids() -> None:
    product = make_product(9)
    retrieval = SimpleNamespace(retrieve=AsyncMock(return_value=[product]))
    chat_service = SimpleNamespace(
        answer=AsyncMock(return_value="Grounded answer"),
        bounded_products=lambda items: items,
    )
    request = make_request(SimpleNamespace(retrieval=retrieval, chat=chat_service))

    response = await chat(ChatRequest(question="Tell me about product 9"), request)

    assert response.answer == "Grounded answer"
    assert response.source_product_ids == [9]
    retrieval.retrieve.assert_awaited_once_with(
        "Tell me about product 9", 8, RetrievalMode.HYBRID
    )
    chat_service.answer.assert_awaited_once_with("Tell me about product 9", [product])


@pytest.mark.asyncio
async def test_chat_does_not_call_model_when_retrieval_is_empty() -> None:
    model = SimpleNamespace(ainvoke=AsyncMock())
    service = ChatService(model)

    answer = await service.answer("Compare products", [])

    assert "couldn't find" in answer
    model.ainvoke.assert_not_awaited()


def test_chat_context_drops_oversized_records_without_truncating_them() -> None:
    too_large = make_product(10).model_copy(update={"description": "x" * 13_000})
    valid = make_product(11)

    bounded = ChatService.bounded_products([too_large, valid])

    assert [product.id for product in bounded] == [11]


def make_request(services: SimpleNamespace) -> Request:
    app = SimpleNamespace(state=SimpleNamespace(services=services))
    scope = {"type": "http", "app": app, "headers": [], "query_string": b""}
    return Request(scope)
