# FazCart Core — Agent Instructions

Scope: `backend/core/`. Follow repository-root AGENTS.md where present. Read this service's README.md and inspect actual code, pom.xml, configuration, tests and API contracts before making changes. Implement only the requested milestone.

## Responsibilities and boundaries

Core is authoritative for authentication, authorization, users, catalogue CRUD, prices, stock, cart, checkout, orders and commerce rules. Preserve traditional product search, filtering, sorting and pagination. Do not move business logic into FastAPI or implement embeddings, vector retrieval, RAG or LLM calls in Core.

Core and AI share one PostgreSQL database. Core owns commerce tables; AI owns `product_index` and its schema setup. AI may read required public catalogue fields and write only its own index. The local single-user MVP reuses the existing database credentials; production deployments should use separate restricted roles. Coordinate changes to product IDs, catalogue schema and deletion behavior with AI; preserve referential integrity. Do not reset or drop shared data, use destructive Hibernate schema settings against shared environments, or let Core migrations overwrite AI tables. Manual embedding refresh is sufficient for the MVP; do not introduce synchronous embedding calls into commerce writes.

## Stack and layout

Use the Java version and Spring Boot dependencies declared in pom.xml (current intended Java target: 25), Maven, Spring MVC, Spring Security, Spring Data JPA, PostgreSQL, Bean Validation, JWT, Bucket4j and SpringDoc. Preserve `com.faz.ecommerce` and existing packages. Keep controllers thin, business logic in services, SQL/persistence in repositories, API contracts in DTOs, and cross-cutting concerns in existing config/security/exception packages. Follow existing conventions and avoid speculative abstractions or dependencies.

## Commerce correctness

Validate inputs at API boundaries. Enforce ownership and role checks server-side; never trust client-provided user IDs, prices, totals or roles. Keep checkout and related stock/order changes transactional where applicable. Preserve existing domain invariants and error contracts. Use precise monetary types, parameterized queries and bounded pagination. Avoid N+1 queries and unnecessary database round trips. Never expose JPA entities containing sensitive fields directly. Inspect existing transaction and concurrency behavior before modifying it.

## AI integration

Core is the frontend-facing entry point for AI Product Search and AI Chat Assistant. Reuse existing authentication and authorization; apply separate bounded AI rate limits. Forward validated requests to FastAPI using a configured URL and internal bearer token. Verify actual internal endpoint contracts in `../ai/` before implementation. Preserve ranked products, answer text and source product IDs. Do not forward user JWTs as service credentials or expose internal secrets. Configure timeouts, bounded concurrency and controlled failure responses. Do not hold database transactions or connections during remote AI calls. AI outages must not break normal commerce. Do not add a dedicated gateway, queues or new infrastructure without approval.

## Security and reliability

Preserve Spring Security configuration, JWT validation, CORS policy and Bucket4j protections. Never weaken authorization to make tests pass. Use environment configuration for credentials; never log tokens, passwords or sensitive customer data. Preserve consistent exception handling and avoid leaking internal errors. Keep resource usage suitable for free-tier deployment; coordinate connection pool sizes with AI and avoid unbounded threads, retries or requests.

## Verification and change discipline

Run applicable checks from `backend/core/`: `./mvnw test`, `./mvnw verify` (or `mvn` if wrapper is absent). Test authorization, validation, commerce invariants, transaction behavior and API compatibility for affected features. Mock AI HTTP calls in ordinary tests; cover successful forwarding, invalid input, authorization, rate limits and dependency failures when implementing integration. Use isolated PostgreSQL integration tests for PostgreSQL-specific behavior; never run destructive tests against shared production data. Report checks not run and why. Update README and affected API contracts when behavior changes. Do not claim planned functionality is implemented. Avoid unrelated edits; ask before changing service boundaries, expanding scope or adding infrastructure.
