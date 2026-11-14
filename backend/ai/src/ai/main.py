from fastapi import FastAPI

app = FastAPI(
    title="FazCart AI",
    description="Product-aware RAG microservice for FazCart",
    version="1.0.0",
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to FazCart AI",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "fazcart-ai",
    }