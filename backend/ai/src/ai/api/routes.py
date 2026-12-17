import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ai.api.auth import require_internal_token
from ai.schemas.requests import ChatRequest, ChatResponse, SearchRequest, SearchResponse
from ai.services.retrieval import ServiceDependencyError
from ai.services.retrieval_mode import RetrievalMode

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/internal/ai", tags=["AI"])
bearer_scheme = HTTPBearer(auto_error=False)


async def authorize_internal_request(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> None:
    await require_internal_token(request, credentials)


@router.post(
    "/search",
    response_model=SearchResponse,
    dependencies=[Depends(authorize_internal_request)],
)
async def search_products(payload: SearchRequest, request: Request) -> SearchResponse:
    services = request.app.state.services
    if services.retrieval is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Search is not configured",
        )
    try:
        products = await services.retrieval.retrieve(
            payload.query, payload.limit, RetrievalMode.SEMANTIC_ONLY
        )
    except ServiceDependencyError:
        logger.exception("AI product search dependency failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Product search is temporarily unavailable",
        ) from None
    return SearchResponse(products=products)


@router.post(
    "/chat",
    response_model=ChatResponse,
    dependencies=[Depends(authorize_internal_request)],
)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    services = request.app.state.services
    if services.retrieval is None or services.chat is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chat is not configured",
        )
    try:
        products = await services.retrieval.retrieve(
            payload.question, payload.limit, RetrievalMode.HYBRID
        )
        context_products = services.chat.bounded_products(products)
        if products and not context_products:
            answer = (
                "I found a catalogue match, but its record is too large to process safely. "
                "Could you narrow the question?"
            )
        else:
            answer = await services.chat.answer(payload.question, context_products)
    except ServiceDependencyError:
        logger.exception("AI chat dependency failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chat is temporarily unavailable",
        ) from None
    return ChatResponse(
        answer=answer,
        source_product_ids=[product.id for product in context_products],
    )
