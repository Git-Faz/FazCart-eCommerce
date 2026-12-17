# FazCart Core — Spring Boot Service

Core is the authoritative commerce backend for FazCart. It exposes REST APIs to the React frontend and acts as the entry point for AI features provided by the FastAPI service.

## Responsibilities

- Authentication and authorization using Spring Security and JWT.
- Product catalogue management, traditional search, filtering, sorting and pagination.
- Shopping cart, checkout, transactional order placement and order history.
- User profiles and role-based access control.
- API validation, rate limiting and consistent error responses.
- Authenticated forwarding of AI search and chat requests (target integration).

Core does not generate embeddings, perform vector retrieval or invoke LLMs. Those responsibilities belong to `backend/ai/`.

## Architecture

```text
React frontend
      |
Spring Boot Core ---- authenticated HTTP ---- FastAPI AI
      |                                         |    |
      |                                         |    +-- OpenAI
      +------ Shared PostgreSQL + pgvector ------+
              Commerce tables | product_index
```

Both backend services are independently deployable. Core owns commerce data and business rules. AI reads the required public catalogue data and writes its own `product_index` table. For this local single-user MVP, both use the existing PostgreSQL credentials. AI must not access customer, cart or order data. Core must not manage embeddings or AI-owned schema setup.

AI schema setup uses `AI_DATABASE_URL` to enable pgvector and create the `ai` schema. Local Fedora PostgreSQL 18 requires the matching `postgresql18-pgvector` server package. Supabase deployments should enable `vector` in the `extensions` schema. Both services target the same database. See `../ai/README.md` for schema setup and indexing commands. Use a restricted AI runtime role for production deployments.

The shared database architecture is intentional for this portfolio project and reduces hosting and operational overhead. Catalogue schema changes must be coordinated with AI's SQL queries. Embeddings still require refresh when indexed content changes; manual indexing is sufficient for the MVP. Normal commerce must remain functional when AI is unavailable.

## Technology stack

| Technology | Purpose |
|---|---|
| Java 25 | Runtime and language target |
| Spring Boot, Spring MVC | REST API and application framework |
| Spring Security, JJWT | JWT authentication and authorization |
| Spring Data JPA, Hibernate | Commerce persistence |
| PostgreSQL | Shared relational database |
| Bean Validation | Request validation |
| Bucket4j | API rate limiting |
| SpringDoc OpenAPI | API documentation |
| Lombok | Boilerplate reduction |
| Maven | Build and dependency management |
| JUnit 5, Mockito, MockMvc, H2 | Existing testing stack |
| Docker | Multi-stage deployment build |

Use `pom.xml` as the source of truth for exact dependency versions and Java compatibility. The older repository README contains inconsistent Java version references.

## Package layout

```text
backend/core/
  pom.xml
  Dockerfile
  src/main/java/com/faz/ecommerce/
    config/       # Security, CORS, OpenAPI
    controller/   # REST endpoints
    dto/          # Request and response contracts
    entity/       # JPA entities
    enums/        # Domain enums
    exception/    # Exception handling
    repository/   # Persistence queries
    security/     # JWT and rate limiting
    service/      # Business logic
  src/main/resources/ # Application configuration
  src/test/           # Automated tests
```

Preserve the actual package structure; inspect the repository before adding modules.

## API contracts

Existing documented endpoints (verify controllers for exact contracts):

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register |
| POST | `/api/auth/login` | Authenticate |
| GET | `/api/products` | List products |
| GET | `/api/products/{id}` | Product details |
| GET | `/api/cart` | Current user's cart |
| POST | `/api/cart` | Add cart item |
| DELETE | `/api/cart/{id}` | Remove cart item |
| POST | `/api/orders` | Place order |
| GET | `/api/orders` | Order history |
| GET | `/api/user/profile` | User profile |

Swagger UI: `http://localhost:8080/swagger-ui.html` (confirm configured path).

## AI integration (target architecture)

Expose frontend-facing AI search and chat routes through Core; proposed paths are `POST /api/ai/search` and `POST /api/ai/chat`. Forward validated requests to AI's `/internal/ai/search` and `/internal/ai/chat` endpoints using a configured service URL and internal bearer token. Preserve response contracts, ranked results and source product IDs. Apply appropriate authorization and separate AI rate limits. Configure bounded timeouts and concurrency; do not hold database transactions or connections while waiting for AI. Return controlled errors when AI is unavailable. Never expose the internal token or OpenAI credentials to the frontend. Confirm implementation status and exact configuration names in code.

## Local development

Prerequisites: JDK 25 (verify against pom.xml), Maven 3.9+ or Maven wrapper, PostgreSQL, and optional Docker. Use an existing local commerce database or create one named `ecommerce`. Configure the active Spring profile and credentials using environment variables or untracked local configuration.

```sh
cd backend/core
export SPRING_DATASOURCE_URL=jdbc:postgresql://localhost:5432/ecommerce
export SPRING_DATASOURCE_USERNAME=your_username
export SPRING_DATASOURCE_PASSWORD=your_password
./mvnw spring-boot:run
```

Commands use POSIX shell syntax; use `mvn` if the wrapper is absent. Configure the JWT secret and other required settings according to actual application properties. Core defaults to port 8080. AI is optional for ordinary commerce; see `../ai/README.md` for pgvector and indexing setup. Both services must point to the same database when testing AI integration.

## Testing

```sh
./mvnw test
./mvnw verify
```

The existing documentation describes MVC tests for authentication, product listing and missing products, cart authorization and clearing, plus application-context tests using H2. Add focused tests for changed behavior. Use a disposable PostgreSQL database for PostgreSQL-specific behavior and shared-schema integration; H2 cannot verify pgvector or all PostgreSQL semantics. Mock AI HTTP calls in ordinary Core tests.

## Deployment

Build from `backend/core/`:

```sh
docker build -t fazcart-core .
```

Deploy Core independently using its multi-stage Dockerfile. Existing deployment uses Render and Supabase PostgreSQL; configure the Render root directory as `backend/core`. Keep JVM memory, Tomcat threads and Hikari connection limits appropriate for the free-tier instance. Budget database connections across both services. Never commit credentials or point tests at production. Verify runtime and build JDK compatibility.

## Scope and status

Preserve existing commerce functionality. AI integration and shared database changes describe the agreed target architecture, not a claim that the migration is complete. Do not introduce payment providers, messaging infrastructure, new commerce features or a dedicated gateway without explicit approval. See `AGENTS.md` for implementation rules.
