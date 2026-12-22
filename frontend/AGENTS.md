# FazCart Frontend — Agent Instructions

Scope: `frontend/`. Follow repository-root AGENTS.md where present. Read this service's README.md and inspect actual code, package.json, API clients, routes, theme tokens and backend contracts before editing. Do not assume planned features already exist.

## Scope and architecture

Maintain the React storefront: authentication, catalogue browsing, regular search, filters, product details, cart, checkout, orders and account features. Implement two AI-facing additions: AI Product Search and AI Chat Assistant. All browser API traffic goes through Spring Boot Core; never call FastAPI, OpenAI or PostgreSQL directly. Preserve existing authentication, commerce behavior and API contracts.

## AI Product Search — required implementation

- Integrate an accessible AI search toggle into the existing product search interface. Default to regular search; clearly communicate the active mode. Reuse the existing search input and product listing components.
- When AI mode is off, use the existing keyword search flow unchanged. Never call `/api/ai/search` in regular mode.
- When AI mode is on, send a valid non-empty submitted query to `POST /api/ai/search` through the existing Axios client. Inspect Core's actual request/response DTOs before implementing; do not invent fields or bypass authorization.
- Toggling alone, mounting, focusing or typing must not trigger paid AI requests. Prefer explicit submission (Enter or search action); prevent duplicate in-flight submissions. Keep regular search's existing trigger behavior.
- Use separate query keys/state for regular and AI results; cancel obsolete requests where possible and ignore stale responses after mode/query changes. Never display an old AI response as regular results. Preserve semantic relevance order; do not silently apply incompatible keyword filters, sorting or pagination. Inspect existing controls and explicitly handle unsupported combinations.
- Render canonical product cards with existing navigation and commerce actions. Provide loading, empty, error and retry states. No relevant results is not an error; do not silently fall back to keyword search. Regular search must remain available if AI fails.

## AI Chat Assistant — required implementation

- Add a floating chat-icon button fixed at the bottom-right of the storefront's shared layout. Mount once, not per page. Use Lucide React and existing button primitives. Keep the panel closed initially; clicking opens or collapses it. Provide an accessible close control.
- Build a responsive, collapsible chat panel with header, scrollable message area, input, send action, loading state and clear error/retry feedback. Respect mobile safe areas, keyboard, viewport height, existing overlays and checkout controls. Avoid obscuring essential actions.
- Submit only explicit non-empty messages through Core's chat API (expected `POST /api/ai/chat`; verify the actual route and DTOs). Prevent duplicate submissions while pending. No automatic requests when opening, closing or navigating.
- Render grounded answer text and source product links using existing product routes and returned source IDs. Treat model output as untrusted; escape text or use a safe Markdown renderer with raw HTML disabled and safe links. Never invent product details or source IDs.
- Keep messages in ephemeral frontend state across collapse/reopen while the layout remains mounted. The MVP backend is request-scoped: do not imply follow-up memory or send history unless the verified contract supports it. Do not persist conversations or add streaming, tools, personalization or new chat endpoints.
- Use keyboard-accessible controls, visible focus, appropriate labels, aria-expanded on the launcher and polite live announcements for response status. Support Escape to close and restore focus; use appropriate dialog semantics and focus handling for modal mobile layouts. Respect reduced-motion preferences.

## Stack and layout

Use React 19, TypeScript, Vite, Tailwind CSS v4, shadcn/ui, Radix UI, Redux Toolkit, TanStack Query v5, React Router v7, Axios, Framer Motion, Three.js, Zustand, Sonner, next-themes and Lucide React as already used in the repository. Use Vitest and React Testing Library for tests. package.json and lockfile are authoritative for versions and package manager.

Preserve existing feature-based organization (`src/app`, `features`, `components`, `pages`, `routes`, `shared` where present). Keep API functions and types near their feature; reuse the configured Axios instance, auth interceptors and existing query conventions. Use TanStack Query for server state, local React state for transient UI, and existing Redux/Zustand conventions only when shared state is necessary. Do not introduce another state library or duplicate server data into global state.

## UI and performance

- Inspect existing screens and reuse design tokens, shadcn primitives, product cards, typography, spacing, borders, radii and interaction patterns. Match both light and dark themes; avoid hardcoded theme colors, flashy gradients, glow and unnecessary motion.
- Keep AI controls visually integrated and unobtrusive. Use responsive sizing, accessible contrast and touch targets. Verify narrow mobile and desktop layouts, long answers, overflow and keyboard interaction.
- Keep rendering localized; avoid re-rendering the storefront on every chat keystroke. Lazy-load heavier chat UI if useful, avoid adding large dependencies and avoid unnecessary memoization or animations. Preserve existing catalogue performance.
- Use bounded requests, cancellation/stale-result guards and deliberate retry behavior. Do not automatically retry paid AI requests or poll AI endpoints. Keep loading state scoped to the affected feature.

## Security and reliability

Use the existing Core API base URL and authentication flow. Never expose internal service tokens, database credentials or OpenAI keys in browser code or VITE_* variables. Preserve existing authorization and error handling. Do not log sensitive messages or credentials. AI failures must not block browsing, cart, checkout or other normal commerce actions.

## Verification and change discipline

Inspect package scripts and run applicable tests, lint, type checking and production build using the existing package manager. Add focused Vitest/React Testing Library tests with mocked APIs:

- Default regular mode never calls AI; AI submission calls only the AI search endpoint; toggling/mounting/typing alone does not call AI.
- Empty queries, duplicate submissions, stale responses, result order, empty results and failures behave correctly.
- Chat launcher opens/closes, keyboard controls work, explicit send calls Core, messages and source links render, and errors recover without breaking commerce.
- Existing product search, auth and cart behavior remains intact.

Manually verify mobile/desktop, both themes, focus, overlays and reduced motion where possible. Report checks not run and why. Do not claim unverified functionality. Avoid unrelated refactors, dependency additions or API changes; ask before expanding scope. Update README when behavior or setup changes.
