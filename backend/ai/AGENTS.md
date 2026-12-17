# FazCart AI — Agent Instructions

Scope: `backend/ai/`. Follow the repository-root AGENTS.md where present. Read this service's README.md for architecture, scope and implementation order. Inspect actual code before assuming any planned feature exists.

## MVP scope

Implement only two user-facing features:

1. AI Product Search: return ranked canonical catalogue products from semantic-only retrieval. Do not invoke a chat completion for search.
2. AI Chat Assistant: use the shared retrieval service in hybrid mode (semantic retrieval plus exact product-name and numeric ID matches) and LangChain to answer catalogue questions and compare products, returning answer text and source product IDs.

Do not build separate comparison or Q&A endpoints, duplicate retrieval pipelines, advanced recommendation engines, value scoring, complex filters, LLM intent classifiers, advanced rerankers, persistent chat memory, streaming, personalization, document RAG or autonomous agents unless explicitly requested. Simple grounded suggestions within chat are acceptable. Implement only the requested milestone.

## Stack and layout

Use Python 3.12+, uv, uv_build, FastAPI, LangChain/langchain-openai, OpenAI, PostgreSQL + pgvector, Psycopg 3, HTTPX and Pydantic Settings. Preserve `src/ai/` and absolute `ai.*` imports. Put routes in `api/`, contracts in `schemas/`, orchestration in `services/`, SQL in `repositories/`, settings/shared infrastructure in `core/`. Keep main.py focused on app setup and lifespan. Add files only as needed. Use uv add for dependencies and commit uv.lock. No ChromaDB, SQLAlchemy, Redis, Kafka, Celery or additional RAG frameworks without approval.

## Service boundaries and retrieval

Core is authoritative for commerce. AI and Core share Core's existing PostgreSQL database. AI may read only the required Core catalogue tables directly using SQL and must never mutate Core-owned tables or commerce state. AI owns its `product_index` table and may read/write it. For this local single-user MVP, the existing PostgreSQL credentials may be reused for both runtime and schema setup; don't add role provisioning or credentials unless deployment requirements change. Frontend continues to access AI through Core.

Inspect actual product models, identifiers, relationships, visibility rules and schema; do not invent fields or contracts. Replace catalogue API synchronization and hydration with direct SQL reads and JOINs. Do not create a separate AI database or duplicate product seed data. Remove the dedicated ai-db service without destructively removing existing data or volumes.

Retain `product_index` as a companion table storing product ID, embedding source text, embedding, content hash and indexing timestamp. Avoid duplicating structured product fields. Use the actual product ID type and a foreign key with ON DELETE CASCADE where compatible. Use parameterized SQL, versioned migrations, correct vector dimensions and idempotent indexing. Start with repeatable manual indexing in bounded batches; call LangChain `aembed_documents()` and embed only new or changed content. Sort categories and keep source-text formatting stable before hashing. Never reconcile after an incomplete scan, embedding error, or failed upsert; an empty catalogue scan must not clear the index. Never silently reset data. Price and stock are read from Core tables and need not trigger re-embedding when excluded from embedding content.

Reuse one retrieval service with an explicit mode: Product Search is semantic-only; Chat combines semantic and exact name/ID matches. Apply the configurable cosine similarity cutoff to semantic results only. Chat exact matches bypass the cutoff. Return no semantic results when none meet it. Use exact pgvector cosine-distance search (`<=>`); do not add an approximate index for the current catalogue size. Retrieve current product details using SQL JOINs before returning listings or constructing chat context. Exclude stale/deleted records and preserve Core visibility rules. Never fabricate product facts. Chat sources must refer to returned product IDs. Do not keep a database transaction open while calling OpenAI or another external service. The cutoff is configurable and catalogue-dependent; do not present the initial value as universal or add reranking/query-classification calls.

## Coding conventions

Async-first for I/O: HTTPX AsyncClient where needed, async Psycopg and supported LangChain methods (`ainvoke`, `aembed_query`, `aembed_documents`). Verify interfaces; do not call blocking I/O directly on the event loop. Use normal def for pure helpers. Reuse clients through lifespan and close resources. Use type annotations, Pydantic validation, focused functions and thin routes. Prefer the simplest working solution over speculative abstractions.

## Security and reliability

Use environment configuration for credentials and authenticated internal APIs. Preserve Core authorization and catalogue visibility. AI code must issue no writes to Core-owned tables and no schema-wide DDL outside the explicit schema setup command. Treat user and retrieved catalogue text as untrusted data. No arbitrary model-generated SQL or commerce mutations. Bound input, retrieval context, results, timeouts and retries. Do not leak secrets or internal errors. Distinguish no results from dependency failure and liveness from readiness. AI outages and indexing failures must not break normal commerce. Keep the semantic similarity cutoff configurable; its initial MVP default is tunable and not universal.

## Verification and change discipline

Run applicable checks from backend/ai: `uv sync`, `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`. Mock paid model calls in ordinary tests. Use an isolated test database for integration checks. Test retrieval modes, cutoff filtering and Chat exact-match bypass, search without chat completion, grounded chat with sources, indexing lifecycle, unchanged-content skipping, current catalogue hydration, missing data and failure handling. Report checks not run and why. Do not claim planned features are implemented. Update README/contracts when behavior changes. Avoid unrelated edits and ask before further changes to service boundaries, adding infrastructure or expanding MVP scope.
