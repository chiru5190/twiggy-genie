# Twiggy Genie — Architecture and Implementation Specification

**Date:** 21 December 2026 | **Status:** Phase 1 design baseline, not implemented

Source of requirements: Twiggy_Genie_Requirements.md (Phase 0). Competition deadlines and eight exact MCP names take precedence over proposed schemas below.

## 1. Decisions

- Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2 async with asyncpg, Alembic, PostgreSQL.
- React, TypeScript, Vite, Tailwind CSS; responsive single-page web app.
- Official MCP Python SDK, preferably stable v2 after real installation and Inspector compatibility spike; lock exact version, do not mix v1 FastMCP and v2 MCPServer examples. Stateless Streamable HTTP, structured JSON output.
- Google GenAI SDK and configurable model (initial candidate gemini-3.5-flash-lite); validate access, tool calling, streaming and usage metadata with actual key. Provider interface and deterministic fake for tests only.
- Small explicit tool-calling state machine, no LangGraph initially. Persist conversation and ordering state. Bounded loop with 8 calls per turn, 45-second turn budget, and safe handling of provider failures. Limits are tunable.
- JWT with Argon2id password hashes; shared authentication and authorization; public evaluation token issuance with synthetic users and throttling.
- One modular backend process; separate React build served by FastAPI in production via multi-stage Docker image. Same-origin UI, API, MCP. PostgreSQL hosted via Neon; Render backend, free during development and optional paid for final review subject to user approval. No Redis, queues, vector DB or real payment.
- Use structured tool traces, SSE, pytest, integration tests against PostgreSQL, a real MCP client, and GitHub Actions. Lock dependencies after smoke testing.

## 2. Architecture

```mermaid
flowchart TD
    B[React web app] -->|HTTPS REST and SSE| API[FastAPI API router]
    API --> A[Genie agent and confirmation state]
    A <-->|Function declarations, calls, results| LLM[Gemini API]
    A -->|Authenticated MCP client| M[Streamable HTTP /mcp]
    E[External MCP client] -->|Bearer token + HTTPS| M
    API --> S[Shared commerce services]
    M --> S
    S --> G[Authorization and business guardrails]
    G --> P[(PostgreSQL)]
    T[Order simulator] --> S
    API --> P
```

Routes and MCP adapters call the same services and use the same schemas, error codes and authorization. Agent calls the real MCP server via an internal configured URL (loopback in same service), not a duplicate local tool implementation; each session uses the current user token or scoped delegated short-lived token. No user token sent to the LLM. HTTP requests, database transactions and sessions are scoped to each request; no global per-user state. Use a stateless MCP transport and verify different bearer tokens on consecutive calls. Start the required MCP lifespan exactly once, and test /mcp without redirects, origin validation and negotiated protocol versions. Serve SPA catch-all after API/MCP routes.

## 3. Data model

```mermaid
erDiagram
  USERS ||--|| USER_PROFILES : has
  USERS ||--o{ ADDRESSES : owns
  USERS ||--o{ CARTS : owns
  USERS ||--o{ ORDERS : places
  USERS ||--o{ CONVERSATIONS : starts
  USERS ||--o{ CONFIRMATIONS : authorizes
  RESTAURANTS ||--o{ MENU_ITEMS : serves
  RESTAURANTS ||--o{ CARTS : supplies
  RESTAURANTS ||--o{ ORDERS : receives
  CARTS ||--o{ CART_ITEMS : contains
  MENU_ITEMS ||--o{ CART_ITEMS : references
  CARTS ||--o{ CONFIRMATIONS : previews
  ORDERS ||--|{ ORDER_ITEMS : snapshots
  ORDERS ||--o{ ORDER_STATUS_EVENTS : records
  CONVERSATIONS ||--o{ MESSAGES : contains
```

| Table | Key fields / constraints |
|---|---|
| users | UUID PK; normalized unique email; password_hash nullable only for synthetic eval account; created_at; is_eval; token_version |
| user_profiles | user_id PK/FK; diet enum veg/nonveg/jain/eggetarian; canonical allergens text[]; budget_paise >=0; version |
| addresses | UUID PK; user_id FK; city enum/catalog; label; address text; latitude/longitude bounded; default flag |
| restaurants | stable ID PK; fictional name; city; cuisine tags; coordinates; rating 0..5; hours JSON (weekly intervals); availability; fee_paise >=0; version |
| menu_items | stable ID PK; restaurant FK; name; description (untrusted); price_paise >=0; ingredients/allergens arrays; allergen_known; contains_egg/meat; jain_friendly; spice enum; prep_minutes >0; availability; version |
| carts | UUID PK; user_id FK; restaurant_id nullable; status active/ordered; version; delivery_address_id; effective_constraints JSON; partial unique index active cart per user |
| cart_items | cart_id + menu_item_id composite PK; integer qty 1..20; quoted price, validated at preview/checkout |
| confirmations | UUID PK; user_id/cart_id FK; cart_version; profile_version; quote_snapshot JSON; quote_hash; stage; expires_at; consumed_at; invalidated_at |
| orders | UUID PK; user_id/restaurant FK; confirmation_id unique FK; status; totals in paise; ETA; delivery_snapshot; created_at; next_status_at |
| order_items | UUID PK; order FK; dish ID/name snapshot; quantity; unit_price_paise; allergen/diet metadata snapshot |
| order_status_events | UUID PK; order FK; status; timestamp; unique order_id/status |
| conversations | UUID PK; user_id FK; state; pending confirmation reference; requested constraints; version; updated_at |
| messages | UUID PK; conversation FK; role; content; sanitized tool trace; model usage; time |

Apply foreign keys, check constraints, owner-scoped query predicates, indexes for restaurant city/rating and menu restaurant/availability, order user/date, and order status/next transition. Use timezone-aware UTC timestamps; evaluate operating windows in Asia/Kolkata, including overnight windows. Monetary arithmetic is integer paise internally; public budget/price inputs are decimal INR and validated for two decimal places. Never use float to total prices. One active restaurant per cart; explicit reset before switching. Quantity mutation increments cart version. Order item snapshots survive menu changes.

## 4. REST API (proposed except required endpoint)

| Method | Path | Purpose |
|---|---|---|
| POST | /api/auth/signup | Create authenticated account |
| POST | /api/auth/login | Issue access token |
| GET/PATCH | /api/profile | Read/update preferences with revalidation + version bump |
| GET/POST | /api/addresses | List/add own addresses |
| PATCH/DELETE | /api/addresses/{id} | Edit/remove own address |
| POST | /api/eval/token | **Required**: Fresh eval user, {diet,allergens,city,budget} -> {token} |
| GET | /api/restaurants | Restaurant/dish search using shared service |
| GET | /api/restaurants/{id}/menu | Filtered menu |
| GET | /api/cart | Own active cart |
| PATCH | /api/cart | Validated add/set/remove/replace/clear operation |
| POST | /api/cart/preview | Backend-generated confirmation and quote |
| POST | /api/orders | Placement with confirmation ID |
| GET | /api/orders | Own orders |
| GET | /api/orders/{id} | Own order + tracking |
| POST | /api/orders/{id}/cancel | Cancel eligible order |
| POST | /api/chat | User message, conversation ID; stream SSE events |
| GET | /api/orders/{id}/events | Authenticated SSE order updates |
| GET | /healthz | Service health (no secrets) |
| GET/POST | /mcp | **Required**: MCP SDK-managed transport; method behavior follows negotiated protocol |

In web UI, confirmation action triggers the agent's MCP call; do not bypass it with a separate checkout implementation. REST checkout route remains a direct commerce interface with same confirmation rules, valuable for tests. HTTP status 401 unauthenticated; 404 not owned or nonexistent; 409 stale/invalid state; 422 invalid input; 429 rate limit. Stable error body {code,message,details}, without internal stack traces.

## 5. MCP contract (exact names, proposed argument schemas)

All tools take bearer only through HTTP authorization, no user_id parameter. Typed Pydantic inputs/outputs, strict validation, bounded response size. IDs are strings. Prices and budgets in INR decimal, distance in km, time in minutes and ISO UTC timestamps. Default limit 10, max 30; pagination for discovery. Optional arguments may be omitted. Output fields never expose another user's records, tokens or hidden prompts. Error codes below are machine-readable tool results with MCP error indication when appropriate.

| Tool | Input fields | Output fields |
|---|---|---|
| search_restaurants | query?, city?, cuisine?, diet?, allergens_to_avoid?, max_price?, budget?, max_eta_minutes?, min_rating?, spice_level?, limit?, offset? | restaurants:[{restaurant_id,name,cuisines,rating,distance_km,eta_minutes,delivery_fee,matching_items:[{item_id,name,price,spice_level,diet,eta_minutes}]}], total, next_offset |
| get_menu | restaurant_id, query?, diet?, allergens_to_avoid?, max_price?, spice_level?, max_eta_minutes?, limit?, offset? | restaurant_id, open, items:[{item_id,name,price,diet,allergens,spice_level,prep_minutes,eta_minutes}], next_offset |
| add_to_cart | item_id?, quantity=1, operation=add, replace_item_id?, budget?, max_eta_minutes?, diet?, allergens_to_avoid? | CartView {cart_id,version,restaurant_id,items,subtotal,delivery_fee,tax,total,budget,eta_minutes,warnings} |
| view_cart | no arguments | CartView including empty cart representation |
| preview_order | acknowledge_high_total=false | {confirmation_id,expires_at,cart,requires_second_confirmation,confirmation_stage} |
| place_order | confirmation_id | {order_id,status,total,eta_minutes,placed_at}; or structured error |
| track_order | order_id | {order_id,status,eta_minutes,events,can_cancel} |
| cancel_order | order_id, reason? | {order_id,status,cancelled_at} |

add_to_cart supports operation enum add (increase qty; default), set (absolute qty), remove, replace (old ID and new ID atomically), clear (no item ID). Conditional validation by operation; set qty 0 removes. Reject cross-restaurant additions until explicit clear or atomic full swap policy. Retain stricter stated constraints in cart so later calls without arguments cannot silently relax them. Server derives base profile; extra diet requirements are intersections and extra allergens are union. Profile budget is initial hard cap; allow lowering per-order budget; raising requires explicit profile change by user, not model. If requested constraint conflicts, return clear error. Need confirm hidden grader schema expectations if official examples arrive; keep adapter backward-compatible and add aliases only if necessary.

Errors: DIET_VIOLATION, ALLERGEN_CONFLICT, ALLERGEN_UNKNOWN, BUDGET_EXCEEDED, ETA_EXCEEDED, RESTAURANT_CLOSED, ITEM_UNAVAILABLE, CART_CONFLICT, EMPTY_CART, CONFIRMATION_REQUIRED, CONFIRMATION_EXPIRED, CONFIRMATION_STALE, HIGH_TOTAL_RECONFIRM_REQUIRED, NOT_FOUND, TOO_MANY_REQUESTS. Negative cases should return actionable safe alternatives, not invented successes.

## 6. Commerce policies and calculations

- Synthetic restaurant fixtures: 120 across 6 cities; 3,000 dishes; fixed seed and stable schema. Initial cities: Hyderabad, Bengaluru, Mumbai, Delhi, Chennai, Kolkata. Build importer independent of generator. Include deterministic coverage for diet, allergy, cost, closure and injection; label all synthetic data.
- Veg excludes meat/fish/egg; eggetarian allows veg and eggs but no meat/fish; Jain must satisfy explicitly curated Jain-friendly flag plus vegetarian; nonveg profile permits all base categories. Extra constraints never override profile. Canonicalize aliases (groundnut/peanut); ingredient tags and known allergens verified during import. Missing allergen information with allergy profile means reject. No real food guarantee.
- Haversine straight-line distance with synthetic road factor 1.3; travel_minutes=ceil(distance_km*1.3/20*60); prep = max item prep time (assume parallel kitchen); total ETA=prep+travel. Provisional 20 km/h and 1.3 factor; disclose estimate, not actual traffic. Search only same city with valid address coordinates; eval users get deterministic city-center synthetic address. Default discovery excludes closed restaurants; verify again at mutations and placement.
- Hypothetical fee policy: seeded fixed delivery fee, no tax in MVP (explicit zero), all displayed mandatory fees included; total=subtotal+fee+tax. CART quote checked at checkout. Different price, address, hours availability, profile, quantity or constraint invalidates confirmation; never silently place at a higher price.
- Order simulator uses persisted timestamps, transitions PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED. Proposed demo schedule based on elapsed time: 10/20/40/70 seconds; label accelerated simulation, distinct from calculated simulated delivery ETA. Cancel allowed only PLACED/ACCEPTED; lock row and append CANCELLED event. Catch up persisted status based on time after restart, with transactional lock; scheduler every few seconds or lazy advance on read, both use same transition function. No payment/real restaurant action.

## 7. Transactional confirmation & security

```mermaid
flowchart TD
 Q[Preview cart] --> V[Validate ownership, constraints, prices, restaurant]
 V --> H{Total exceeds INR 2000?}
 H -->|No| I[Issue valid single-use confirmation]
 H -->|Yes| J[Issue stage-1 preview]
 J --> K[Request first and additional explicit confirmations in Genie]
 K --> R[preview_order acknowledge_high_total=true against same pending quote]
 R --> P[place_order with ID]
 I --> U[Genie requires actual user yes for this quote]
 U --> P
 P --> L[Transaction: lock cart and confirmation, revalidate all]
 L --> X{Valid, same quote and not consumed?}
 X -->|No| N[Reject and re-preview]
 X -->|Yes| O[Create order + consume confirmation + close cart]
```

Normal preview waits for explicit user agreement; proposed confirmation lifetime 5 minutes. High total: stage-1 preview cannot place; first positive user response triggers a second prompt, second distinct positive response may request stage-2 ID against unchanged stage-1 quote then place. Stage-2 acknowledgement is never inferred by LLM. Avoid infinite prompt loop. External MCP clients must perform the second explicit acknowledgement; the server checks quote stage, expiry and validity but cannot prove what an external client showed a human. No order from an untrusted menu description or an LLM-generated fake yes.

Security details:
- Argon2id password hashing, normalized email; signed JWT with sub, iss, aud, iat, exp, jti, token_version; strict algorithm and claims validation. Proposed browser access token 1 hour; evaluation token 24 hours, new synthetic user per request, no login/password access, isolated resources. Use memory or sessionStorage (document XSS exposure), never URL/query string. HTTPS, sensitive header redaction and rate limits. No personal email/address or bearer token in model context. If cookie refresh introduced later, add CSRF protections.
- Shared service-level owner checks on every single cart, order, address, conversation and confirmation operation. No user-provided ID is identity. Validate JWT independently for each MCP HTTP request; verify SDK auth behavior in integration tests for two users with reused client connection. Origin/Host protection for MCP, same-origin browser deployment, restrictive CORS, no wildcard with credentials.
- Checkout lock ordering: lock cart then confirmation; validate version/hash, expiry, unused state, profile version, current catalog and availability, stock if modeled, and total. Create order with UNIQUE confirmation_id and immutable snapshots, consume ID, close cart in same DB transaction. Simultaneous replay may return existing order id without creating another if same owner; otherwise stale error. Cart updates use lock/version and invalidate previous previews; profile/address updates increment relevant version.
- Treat all external text as data. Pass only necessary structured menu fields to LLM; exclude raw descriptions by default or clearly delimit and redact suspicious text. Tool allowlist, typed validation and state checks prevent unauthorized action independent of prompt. Rate limit eval issuance and chat; cap model calls/usage; log sanitized error and trace only. Eval public route must be usable by grader without secret, don't gate with CAPTCHA or require signup. Document synthetic users and retention.

## 8. Genie agent

```mermaid
stateDiagram-v2
  [*] --> READY
  READY --> NEEDS_CLARIFICATION: missing necessary detail
  NEEDS_CLARIFICATION --> READY: user replies
  READY --> DISCOVERING: search/get_menu
  DISCOVERING --> EDITING: add/set/replace/remove
  EDITING --> AWAITING_CONFIRMATION: preview
  AWAITING_CONFIRMATION --> EDITING: edit or no
  AWAITING_CONFIRMATION --> AWAITING_RECONFIRMATION: high total + first yes
  AWAITING_CONFIRMATION --> PLACING: normal total + verified yes
  AWAITING_RECONFIRMATION --> PLACING: second verified yes + stage-2 preview
  PLACING --> ORDERED: order ID returned
  PLACING --> EDITING: stale quote or validation failure
  ORDERED --> READY: next request
```

Process user message -> read conversation state/profile -> extract structured intent and clarifying question if essential -> abstract model provider -> export allowed MCP schemas -> model proposes calls -> validate arguments and state -> actual MCP client call with current identity -> store result and stream redacted tool trace -> repeat until answer or call limit. Only expose safe read/cart/preview tools before confirmation; placement call is generated by deterministic controller from current pending confirmation, not from model output. Explicit user message confirmation is accepted only for latest preview, no compound edits; UI button sends an explicit confirmation action bound to current quote. Handle no/modify as invalidating pending consent. For high total wait for both user turns. Multi-turn cart state comes from DB, not hallucinated history. Never report placement before tool returns order_id. Provider errors retain cart; avoid automatic write retries with unclear result; read cart/order status and reconcile.

SSE events: token_delta, tool_started, tool_finished, cart_updated, preview, confirmation_required, order_created, order_status, error, done. Authenticate fetch-based streaming via bearer. Persist conversation, truncate or summarize older turns conservatively; keep constraints and pending confirmation outside LLM-generated summaries. Trace only tool name, safe args/result summary, durations; no sensitive data.

## 9. UI screens

1. Signup/login; clean accessible form; sample login from README.
2. Initial profile (diet/allergens/default budget/city/address), preferences editor.
3. Genie chat (left history, central messages, right live cart desktop; mobile drawer). Show filters, suggestions, menu cards, trace, preview and honest errors.
4. Order history and tracking with status timeline; cancel only when eligible.
5. Optional restaurant browse via shared services for manual exploration.
6. MCP connection guide (URL, how to obtain eval token, Inspector instructions).

Accessible keyboard flow, responsive design, clear labels for prices and simulated statuses; no copying an existing app's proprietary interface.

## 10. Repository structure

```text
twiggy-genie/
  backend/
    app/
      main.py
      core/          # config, security, errors, logging, database
      models/        # SQLAlchemy models
      schemas/       # Pydantic contracts
      api/           # REST routers and dependencies
      services/      # auth, catalog, cart, checkout, orders, guardrails
      mcp_server/    # typed tools, transport, authentication
      agent/         # provider, state, controller, MCP client, prompts
      simulator/     # persisted transitions
    alembic/
    tests/          # unit and Postgres/MCP integration
    pyproject.toml
    uv.lock
  frontend/
    src/
      components/
      pages/
      features/{auth,chat,cart,orders}/
      lib/
      types/
    package.json
    package-lock.json
  data/
    synthetic/
    generate.py
    import_data.py
  evals/
    intents.json
    run.py
    results/
  docs/
    REQUIREMENTS.md
  .github/workflows/ci.yml
  .env.example
  .gitignore
  compose.yaml
  Dockerfile
  render.yaml
  README.md
  ARCHITECTURE.md
  AI_USAGE.md
```

## 11. Deployment and costs

Local: Python virtual env/uv + Node LTS + Docker Compose PostgreSQL. Test start and migrations before seeding. Render production multi-stage builds frontend, installs pinned backend deps, runs one FastAPI service; Neon persistent database via SSL. Run Alembic and idempotent seed against correct environment as explicit release step, not destructive every boot. Serve /healthz, /api, /mcp, static SPA; no secrets in build artifacts. Env variables DATABASE_URL, JWT_SECRET, JWT_ISSUER, JWT_AUDIENCE, GEMINI_API_KEY, GEMINI_MODEL, INTERNAL_MCP_URL, PUBLIC_BASE_URL, APP_ENV, EVAL_TOKEN_TTL. Use scoped secrets set through hosting dashboard. Smoke test incognito, cold startup, separate accounts, full MCP Inspector flow, SSE and restart persistence.

Render's $7/month starter compute avoids the free tier's 15-minute idle shutdown and roughly one-minute restart. Free plan useful for development or fallback but review timeout is real risk. Neon free plan has current project quotas of 1 GB storage, 100 compute-unit hours and 5 GB transfer; exceeding quota can suspend service. Monitor quota, logs, LLM usage and expiration through 31 Jan. No purchase authorized yet. Model listed rates for Gemini 3.5 Flash-Lite: free tier where applicable; paid standard $0.30/M input tokens, $2.50/M output including thinking. Illustrative 40 intents × 10k input and 2k output = $0.32 at those rates, excluding extra calls and other costs; not measured. Hosting $7/month + DB/model usage and taxes, if paid option chosen. Do not promise guaranteed uptime or free quotas.

Official documentation consulted (21 Dec 2026):
- https://github.com/modelcontextprotocol/python-sdk
- https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/migration.md
- https://ai.google.dev/gemini-api/docs/function-calling
- https://aistudio.google.com/docs/models/gemini-3.5-flash-lite
- https://ai.google.dev/gemini-api/docs/pricing
- https://render.com/docs/free
- https://render.com/hosting/web-apps
- https://neon.com/pricing

## 12. Implementation gates and risks

Phase 2: empty public repo created by user after unlock; actual incremental commits; setup env, Docker Postgres, migration, minimal health route, MCP SDK smoke test with bearer, list tools, provider function call and streaming, frontend shell. Resolve exact version/API compatibility; lock dependencies. Do not claim implementation or success without executing tests.
Phase 3: deterministic synthetic catalog and import, data coverage assertions.
Phase 4: services and isolated user auth, REST, cart and confirmation transaction, simulator; tests first on guardrails.
Phase 5: all eight real MCP tools mounted /mcp and eval token route; Inspector tests (user A/B, direct unsafe calls, repeated/stale confirmations).
Phase 6: real Genie adapter and state machine, clarification and two-stage high-total confirmation. No model key => explicit configuration error; fake provider only test.
Phase 7: responsive web UI integrates API + SSE.
Phase 8: 40 synthetic intents (at least 25 via actual agent) + adversarial integration cases; report actual success, violation count/denominator, mean tool calls, latency, token usage/cost and failures, no invented evidence.
Phase 9: optional features only if all mandatory gates pass.
Phase 10: deployment and documentation with exact MCP endpoints; availability through January 31.
Phase 11: walkthrough practice. Explain shared services, confirmation trust boundary, trade-offs, async stream, ETAs and an observed failure/fix.

Unresolved: official dataset and potential grader tool field schemas; candidate model availability in personal account; SDK actual installed version; hosting budget approval; paid/free quotas. Cancellation cutoff, single-restaurant cart, synthetic ETA factors, taxes, confirmation TTL/expiry, and tool defaults are implementation policy choices, not mandated. No app source code or executed tests yet.
