from pydantic import BaseModel, Field

from ai.schemas.products import Product


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=10, ge=1, le=20)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=8, ge=1, le=20)


class SearchResponse(BaseModel):
    products: list[Product]


class ChatResponse(BaseModel):
    answer: str
    source_product_ids: list[int]
