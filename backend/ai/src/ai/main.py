from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from psycopg import Error as PsycopgError

from ai.api.routes import router
from ai.core.database import connect_database
from ai.core.settings import get_settings
from ai.services.container import ApplicationServices, build_services


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    database = await connect_database(
        settings.ai_database_url,
        timeout=settings.database_connect_timeout_seconds,
    )
    services: ApplicationServices | None = None
    try:
        services = build_services(database, settings)
        app.state.settings = settings
        app.state.services = services
        yield
    finally:
        if services is not None:
            await services.close()
        else:
            await database.close()


app = FastAPI(
    title=get_settings().app_name,
    description="Catalogue search and grounded chat for FazCart",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)


# plain route, welcome route
@app.get("/")
async def root():
    return {
        "message": "Welcome to FazCart AI",
        "status": "running",
    }


# health check
@app.get("/health")
@app.get("/health/live")
async def health_check():
    return {
        "status": "healthy",
        "service": "fazcart-ai",
    }


@app.get("/health/ready")
async def readiness(request: Request) -> dict[str, str]:
    services: ApplicationServices = request.app.state.services
    settings = request.app.state.settings
    try:
        async with services.database.transaction() as connection:
            await connection.execute("SELECT 1 FROM ai.product_index LIMIT 0")
    except PsycopgError:
        raise HTTPException(status_code=503, detail="Database is unavailable") from None
    if (
        services.embeddings is None
        or services.chat is None
        or settings.internal_api_token is None
        or not settings.internal_api_token.get_secret_value().strip()
    ):
        raise HTTPException(
            status_code=503, detail="Required AI configuration is missing"
        )
    return {"status": "ready"}
