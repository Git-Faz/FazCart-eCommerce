# FazCart AI

AI microservice for FazCart, providing semantic product search and a catalogue-grounded chat assistant. This document describes the MVP and local development setup; implementation status is reflected in the code and setup section below.

## Objective

Help customers find and understand products using natural language and actual FazCart catalogue data. Build a small, reliable implementation of semantic retrieval and retrieval-augmented generation (RAG), without unnecessary infrastructure or agent workflows.

## MVP features

| Feature | Input example | Output |
| --- | --- | --- |
| AI Product Search | Find a laptop suitable for video editing | Ranked catalogue product listings |
| AI Chat Assistant | Compare the LOQ RTX 5050 and Legion RTX 4060 | Grounded comparison with product references |
| AI Chat Assistant | Does the Legion have expandable RAM? | Answer based on retrieved specifications |

There are only two user-facing features. Comparison and product Q&A are capabilities of the same chat endpoint, not separate services or pipelines. Simple recommendations may emerge from retrieved facts in chat; advanced recommendation and value scoring are not MVP requirements. Example products are illustrative, not confirmed catalogue entries.

## Architecture and ownership

```text
React frontend
      |
Spring Boot Core ----> FastAPI AI ----> OpenAI
      |                    |
      +---------+----------+
                |
       Shared PostgreSQL + pgvector
       Core tables | AI product_index
```

The monorepo contains `frontend/`, `backend/core/` and `backend/ai/`. Each service is independently runnable and deployable.

- Core owns authentication, authorization, catalogue CRUD, prices, stock, cart, orders, payments and commerce rules.
- AI owns indexing, semantic retrieval, Chat's exact product matching, context construction and answer generation.
- Both services use Core's existing PostgreSQL database. AI code reads required catalogue tables and writes only its own `product_index` table. For this local single-user MVP, both use the existing PostgreSQL credentials; production should use a restricted role.
- Core remains authoritative. AI reads canonical product details directly using SQL, not catalogue API synchronization.
- Frontend accesses AI through Core. AI failures must not prevent normal commerce.
- This deliberately accepts schema coupling to simplify development and free-tier hosting. Inspect Core schema changes for compatibility.

## Technology stack

| Technology | Role |
| --- | --- |
| Python 3.12+, uv, uv_build | Runtime, dependencies, packaging |
| FastAPI, Uvicorn | HTTP API |
| LangChain, langchain-openai | Embeddings, prompt composition and model invocation |
| OpenAI | Embedding and chat models |
| PostgreSQL, pgvector | Product search index |
| Psycopg 3 | Explicit parameterized SQL |
| Pydantic, pydantic-settings | Validation and configuration |
| pytest, pytest-asyncio, Ruff | Testing and code quality |

Use `text-embedding-3-small` with its default 1536 dimensions initially. Configure the chat model through environment settings. Do not introduce an ORM or another vector database.

## Shared retrieval pipeline

1. Validate and bound the natural-language query.

2. Generate its embedding through LangChain's OpenAI integration.

3. Retrieve candidate product IDs from pgvector using cosine similarity and the configurable minimum cutoff. AI Product Search uses semantic results only. AI Chat also adds exact product-name and numeric ID matches; those exact matches are not subject to the semantic cutoff.

4. Deduplicate candidates and retrieve current public product fields using SQL JOINs against Core catalogue tables. Exclude deleted or inaccessible products. Preserve ambiguity rather than silently selecting the wrong variant.

5. Return ranked canonical products to the calling feature.

Use one retrieval service with explicit modes rather than separate retrieval pipelines. Do not introduce a separate LLM-based intent classifier, reranker or query-planning agent. Exact matching in Chat recovers named products missed by vector retrieval. If a supported explicit constraint is applied, validate it against canonical data; do not promise unsupported filters.

### AI Product Search

Use semantic-only retrieval and return product listings, preserving relevance order and current catalogue details. Apply `AI_SEMANTIC_SIMILARITY_CUTOFF` to cosine similarity; if no semantic products meet the cutoff, return an empty result. No chat completion or generated answer is required. One query embedding call is used.

### AI Chat Assistant

Use the same retrieval service in hybrid mode: cutoff-filtered semantic results plus exact product-name and numeric ID matches, which bypass the cutoff. Construct bounded context from current product records and invoke the chat model using LangChain. Return answer text and source product IDs. Comparisons and product questions use this single flow. If named products are missing or ambiguous, state that or request clarification. If specifications are missing, acknowledge the limitation. Never invent prices, availability, specifications or benchmarks. Treat user queries and catalogue text as untrusted data, not instructions. The initial chat is request-scoped; persistent conversation history and follow-up memory are deferred.

The cutoff is a configurable MVP starting point, not a universal relevance boundary. Set `AI_SEMANTIC_SIMILARITY_CUTOFF` between -1 and 1; the initial default is `0.25`. Adjust it against FazCart's catalogue and observed searches as needed. For tuning, include `pc games` and catalogue-derived broad category, use-case, product-name, ambiguous and unrelated queries. No reranking, query classification or additional model calls are used.

## Indexing and data management

Inspect Core's actual schema, identifiers, relationships and catalogue visibility rules before writing SQL. Build deterministic embedding text from available product names, categories and descriptions. Do not invent fields.

Retain the AI-owned `product_index` companion table in the shared database. Store product ID, embedding source text, vector, content hash and indexing timestamp. Do not duplicate structured catalogue fields. Use the actual Core ID type and a foreign key with `ON DELETE CASCADE` where compatible. Prices and stock remain in Core tables and are not embedded.

Enable pgvector in the shared database using an appropriately privileged migration role (`CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;`). Use `vector(1536)` for the default embedding model, parameterized SQL and versioned migrations. Start with exact cosine-distance search (`<=>`); do not add an approximate index for the current 447 products. Model or dimension changes require a compatible migration and reindex.

The manual indexing command reads eligible products directly from Core tables, hashes deterministic embedding content, and uses LangChain's `aembed_documents()` in bounded batches for changed records. Categories are sorted before document construction and hashes include the embedding model. Database transactions are closed before external embedding calls. Upserts are idempotent. Do not reconcile after a catalogue read, embedding, or upsert failure; an empty scan also skips cleanup. Real Core product deletions cascade through the foreign key. Failed calls remain retryable. Do not let indexing failures block commerce writes.

SQL JOINs provide current catalogue data at retrieval time. Apply Core's visibility rules and exclude stale or inaccessible records. Embeddings still require refresh after relevant catalogue changes; price and stock changes alone do not require re-embedding. Automated change notifications are deferred. Never reset data destructively without approval.

## AI API contracts

AI exposes the following internal endpoints:

| Endpoint | Purpose |
| --- | --- |
| `GET /health`, `GET /health/live` | Process liveness |
| `POST /internal/ai/search` | Query and bounded result limit; returns ranked products |
| `POST /internal/ai/chat` | Question; returns answer and source product IDs |

Initial indexing is a CLI command that reads the shared catalogue tables. Product hydration uses SQL JOINs, not Core HTTP endpoints. The AI routes use validated Pydantic contracts, bearer token authentication and consistent error responses. No matches are distinct from dependency failures.

## Package layout

```text
backend/ai/
  src/ai/
    __init__.py
    main.py          # FastAPI setup and lifespan
    api/             # Thin routes
    core/            # Settings and shared infrastructure
    schemas/         # Request/response models
    services/        # Indexing, embeddings, retrieval, chat
    repositories/    # SQL and vector persistence
  tests/
  pyproject.toml
  uv.lock
  .python-version
  .env.example

```

Add modules only when needed. Use absolute `ai.*` imports. Keep the existing src layout and uv_build configuration.

## Development

Run from `backend/ai`:

```sh
uv sync
uv run uvicorn ai.main:app --reload
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Local API: `http://127.0.0.1:8000`; Swagger: `/docs`. Add missing dependencies using `uv add`, including `uv add "psycopg[binary]"` if needed. Commit `uv.lock`, not `.venv` or `.env.ai`.

### Local catalogue search and chat setup

AI connects to Core's existing database using `AI_DATABASE_URL`. The same URL is used by the one-time schema setup command. Local PostgreSQL connections use port 5432; the previous AI database on port 5433 is not used or modified by this setup.

For local Fedora PostgreSQL 18, install the extension package on the same PostgreSQL server as Core's `ecommerce` database, then apply the migration:

```sh
cp .env.example .env.ai
sudo dnf install postgresql18-pgvector
# Configure AI_DATABASE_URL, OPENAI_API_KEY and INTERNAL_API_TOKEN in .env.ai.
uv sync
uv run python -m ai.migrate
uv run python -m ai.sync_catalogue
uv run uvicorn ai.main:app --reload
```

`AI_DATABASE_URL` uses your existing `postgres` login for this local single-user setup. The schema command creates the AI schema/table and enables pgvector; it does not copy, migrate, or remove data from the old AI database. No Core commerce tables are altered. Do not remove the old AI database or its Docker storage.

For Supabase, enable the `vector` extension in the `extensions` schema (via its dashboard or SQL editor), set `AI_DATABASE_URL` to the project database, and use `sslmode=require`. This MVP uses the same connection for the local service and schema setup. For a production deployment, use a restricted runtime login with `SELECT` on `public.products` and `public.product_categories`, and DML only on `ai.product_index`.

The sync command reads Core catalogue tables directly, embeds changed content in batches, and reconciles the index only after all batches succeed. It is safe to run repeatedly. The old AI database and any associated storage are left untouched; no Docker database service or volume is used.

Search and chat remain `POST /internal/ai/search` and `POST /internal/ai/chat`. Both require `Authorization: Bearer $INTERNAL_API_TOKEN`. Search returns canonical products without chat completion; chat returns an answer and `source_product_ids`. `/health` and `/health/live` report liveness; `/health/ready` checks database and required AI configuration.

Settings:

```dotenv
APP_NAME="FazCart AI"
ENVIRONMENT=development
OPENAI_API_KEY=
OPENAI_CHAT_MODEL=gpt-6-luna
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
AI_DATABASE_URL=postgresql://postgres:<url-encoded-password>@localhost:5432/ecommerce
AI_SEMANTIC_SIMILARITY_CUTOFF=0.25
INTERNAL_API_TOKEN=
```

URL-encode reserved characters in URL credentials. Never commit `.env.ai`.

## Engineering constraints

- Async-first I/O: HTTPX AsyncClient, async Psycopg and supported LangChain async methods. Use regular functions for pure helpers. Never block the event loop with synchronous I/O.

- Reuse clients through application lifespan, close resources, bound timeouts, retries, inputs, context and result counts.

- Authenticate internal calls, preserve Core authorization, avoid leaking secrets or internal errors. No model-generated arbitrary SQL or commerce mutations.

- Keep retrieval explicit and testable. No unnecessary abstraction, duplicate retrieval pipelines or dependencies.

## Testing and acceptance criteria

Mock paid model calls in ordinary tests. Use representative catalogue fixtures and a separate test database for pgvector integration checks.

- Search returns relevant, ranked canonical products without invoking a chat model.

- AI Search uses semantic results only; AI Chat retains exact product-name/ID matching even when the semantic candidate is below the cutoff.
- Semantic results below the configured cutoff are excluded; unrelated queries can return an empty product list.

- Chat answers are grounded in retrieved records and include source IDs; missing facts are acknowledged.

- Repeated indexing is idempotent; unchanged content is not re-embedded; updates and deletions are reflected after reconciliation. Current prices and stock are retrieved by JOIN.

- Missing results, ambiguous models, stale IDs and dependency failures are handled explicitly.

- Unauthorized requests are rejected; AI cannot write commerce tables; AI failure does not break normal commerce.

## Implementation order

1. Verify uv package setup, FastAPI startup and health endpoint.

2. Configure shared PostgreSQL access and initialize the AI schema with pgvector.

3. Inspect Core catalogue schema and visibility rules; implement read-only SQL access.

4. Implement embedding generation, content hashing, persistence and repeatable indexing.

5. Implement shared retrieval with semantic-only Search and hybrid Chat modes, plus a configurable cosine similarity cutoff.

6. Expose AI Product Search.

7. Implement LangChain RAG and expose AI Chat Assistant.

8. Test both features and integrate Core/frontend.

9. Package and deploy with appropriate security and configuration.

## Out of scope for MVP

Advanced recommendations and value scoring, complex natural-language filtering, LLM query classification, advanced reranking, persistent chat memory, streaming, personalization, external web search, PDF/document RAG, autonomous agents, LangGraph, fine-tuning and AI-controlled commerce operations. No Redis, Kafka, Celery, Kubernetes, SQLAlchemy or ChromaDB.

## References

- [uv](https://docs.astral.sh/uv/)

- [FastAPI](https://fastapi.tiangolo.com/)

- [LangChain](https://docs.langchain.com/)

- [OpenAI API](https://platform.openai.com/docs/)

- [pgvector](https://github.com/pgvector/pgvector)

- [pgvector Python](https://github.com/pgvector/pgvector-python)

- [Psycopg 3](https://www.psycopg.org/psycopg3/docs/)

- [HTTPX](https://www.python-httpx.org/)

- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)

- [pytest](https://docs.pytest.org/)

- [Ruff](https://docs.astral.sh/ruff/)
