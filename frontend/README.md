# FazCart Frontend

React + TypeScript storefront for FazCart, an eCommerce platform with a Spring Boot Core service and a dedicated FastAPI AI service. This README describes existing storefront responsibilities and the planned AI UI integration; inspect the code for current implementation status.

## Features

- Product catalogue, regular keyword search, filtering and product details.
- JWT-based authentication, account management, cart, checkout and order history.
- Responsive UI with light/dark themes.
- AI Product Search (planned UI): optional semantic search mode integrated into the existing search interface.
- AI Chat Assistant (planned UI): floating, collapsible assistant for catalogue questions and product comparisons.

## Architecture

```text
React frontend (Vite, :5173)
        | REST / JSON / existing authentication
Spring Boot Core (:8080)
        | Internal REST / service authentication
FastAPI AI (:8000) ---- OpenAI (embeddings and chat)

Core and AI use shared PostgreSQL + pgvector with separate roles.
```

Core owns commerce and is the browser's only backend API. AI owns semantic retrieval, embeddings and catalogue-grounded RAG. The frontend never connects directly to FastAPI, OpenAI or the database. AI Search uses semantic-only retrieval with a configurable backend relevance cutoff; Chat uses hybrid retrieval (semantic + exact matching). Retrieval settings remain backend-owned.

## Technology stack

| Technology | Purpose |
| --- | --- |
| React 19 | UI framework |
| TypeScript 5.9 | Static typing |
| Vite 7 | Build and development server |
| Tailwind CSS v4 | Utility styling and theme tokens |
| shadcn/ui, Radix UI | Accessible UI primitives |
| Redux Toolkit | Existing global application state |
| TanStack Query v5 | Server state and data fetching |
| React Router v7 | Client-side routing |
| Axios | HTTP client |
| Framer Motion | Animations and transitions |
| Three.js | 3D background graphics |
| Zustand | Lightweight shared state |
| Sonner | Toast notifications |
| next-themes | Light/dark mode |
| Lucide React | Icons |
| Vitest, React Testing Library | Unit and component testing |

Versions reflect the supplied project documentation; package.json and the lockfile are authoritative.

## AI user experience

### AI Product Search

The existing search interface includes an AI toggle. Regular search remains the default and retains its current API and behavior. In AI mode, an explicit non-empty search submission sends a request to Core's `POST /api/ai/search` endpoint. Mounting, toggling or typing alone does not initiate an AI request. AI results reuse existing product cards and preserve backend relevance ranking; price filters and sorting are hidden in this mode. Empty results, loading and failures are shown explicitly. Guests are prompted to sign in before submitting. Users can return to regular search at any time.

### AI Chat Assistant

A floating chat icon at the bottom-right opens a collapsible chat panel. It supports message input, explicit send, loading and retryable error states, grounded plain-text answers with preserved line breaks, and source product links. The panel matches the storefront theme and adapts to mobile screens. Messages may remain visible in local UI state when collapsed; this does not imply backend conversational memory. The initial MVP is request-scoped and non-streaming.

### API integration

| Feature | Core endpoint |
| --- | --- |
| Regular product search | Existing product search contract (unchanged) |
| AI Product Search | `POST /api/ai/search` |
| AI Chat Assistant | `POST /api/ai/chat` |

Use the existing Axios configuration and auth interceptors. Confirm actual payloads, response types and authorization rules in Core before integration. Search returns ranked canonical products; chat returns answer text and source product IDs. No direct internal API calls or browser-side AI credentials.

## Project structure

```text
frontend/
  src/
    app/          # Store, API client, theme configuration
    components/   # Shared visual components
    features/     # Auth, products, cart, orders, user; AI integration
    pages/        # Route-level pages
    routes/       # Routing configuration
    shared/       # Shared utilities and UI
  package.json
  README.md
  AGENTS.md
```

This is the documented feature-based layout; inspect the actual tree before adding modules. Prefer feature-local API functions, types and components, with shared layout integration for the chat launcher.

## Local development

Prerequisites: a Node.js version supported by the installed Vite version, the repository's package manager and a running Core API. AI features additionally require Core-to-AI integration, the FastAPI service, indexed catalogue and configured backend credentials. Regular commerce should work without AI.

From the repository root (npm examples; use the existing lockfile's package manager):

```sh
cd frontend
npm install
npm run dev
```

Development URL: `http://localhost:5173` (default). Core typically runs at `http://localhost:8080`. Inspect the existing Axios base URL and Vite environment configuration; use the existing variable names rather than introducing duplicate settings. Only public configuration belongs in Vite environment variables. See `../backend/core/README.md` and `../backend/ai/README.md` for backend setup.

## Testing and build

```sh
npm test
npm run build
```

Use the actual package scripts for linting, type checking and watch mode. Vitest and React Testing Library cover components and API behavior with mocked network calls. Add tests for mode-specific search routing, explicit submission, stale results, chatbot open/close and send, source rendering and failure isolation. Verify existing commerce flows, responsive layouts, keyboard accessibility and both themes. Do not make paid AI calls in ordinary frontend tests.

## Engineering principles

Reuse existing UI components and design tokens. Keep AI UI state local where practical, server state in TanStack Query and shared application state in existing stores. Avoid duplicate requests, unnecessary renders, heavy dependencies and intrusive animations. Handle AI outages independently of normal commerce. Treat generated text as untrusted and never expose backend secrets.

## Deployment

Build the Vite SPA using the repository's existing deployment workflow (Vercel for the current storefront). Configure the public Core API URL, SPA routing fallback and Core CORS for the deployed frontend origin. Do not expose the AI service token or OpenAI key. Verify the deployed AI routes and normal commerce flows after integration.

## MVP boundaries

No direct FastAPI access, browser-side embeddings, persistent chat history, streaming, autonomous agents, personalized recommendations or AI-controlled commerce operations. Backend retrieval tuning is outside frontend scope. See AGENTS.md for implementation and verification requirements.
