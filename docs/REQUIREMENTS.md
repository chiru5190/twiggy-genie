# Twiggy Genie — Phase 0 Requirements Specification

Date: 21 December 2026  
Status: Baseline drafted; official dataset missing  
Source: Six competition brief screenshots supplied by the participant.

## 1. Goal and boundaries

Build Twiggy Commerce API, a remote authenticated MCP server, and Genie, a web AI agent that consumes those same MCP tools. Support natural-language food discovery, selection, cart editing, confirmation, simulated ordering, tracking, and cancellation. No real restaurant fulfillment or payment integration is required by the supplied brief.

## 2. Requirement and acceptance matrix

| ID | Requirement from brief | Acceptance evidence |
|---|---|---|
| M1 | Signup/login, address, diet, allergens, default budget; per-user carts and orders | Two independent users can authenticate; neither can access the other's cart or order. Profile persists. |
| M2 | Cuisine, diet, price, rating and ETA filters; menus, carts, lifecycle simulator; no orders at closed restaurants | Known fixtures yield exact filter matches; ETA is preparation plus distance-based travel; closed restaurants rejected at checkout; simulated statuses persist. |
| M3 | Eight typed MCP tools, per-user bearer authentication, remote Streamable HTTP, valid unexpired confirmation ID | Inspector or another real MCP client lists and calls all eight tools; unauthenticated or invalid token fails; missing, expired, reused, foreign and stale confirmations fail. |
| M4 | Natural-language multi-turn edits, one clarifying question if ambiguous, preview and wait for yes | Full conversation demonstrates discovery, add, quantity adjustment, swap, preview, explicit confirmation and tracking; no order before agreement. |
| M5 | Code-level allergen/diet rules, renewed confirmation above INR 2,000, ignore injected restaurant text | Direct API/MCP calls cannot bypass restrictions; totals validated; over-2,000 flow requests an additional explicit confirmation; injected catalogue text does not trigger operations. |
| M6 | At least 25 sample intents end-to-end with success, violations, average calls, latency, cost; results in README | Fixed fixtures; executable evaluation command; machine-readable case results and aggregate summary with actual measurements. |
| G1 | Streaming replies and visible tool-call trace | Actual tool execution appears in chat as it occurs, with sensitive values redacted. |
| G2 | Preference memory from orders | A suggestion uses past orders from the same user, never automatically reorders or relaxes constraints. |
| G3 | Live order updates in chat | Simulator advances and authenticated SSE/WebSocket delivers changes. |
| B | Voice in/out, Hinglish, shared orders, time/weather suggestions | Only claim features that work in deployed demo; prioritize after M1–M6. |

## 3. Exact external interface

- POST /api/eval/token accepts JSON with diet (veg | jain | eggetarian | nonveg), allergens array, city, budget; creates a fresh user; returns {"token":"..."} usable as MCP bearer token.
- /mcp: remote Streamable HTTP, authenticated per user.
- Eight exact MCP tool names: search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order, cancel_order.
- Versioned typed input and output schemas to be defined in Phase 1. Cart edits must be possible through the shared ordering interface; avoid assuming additional grader-required tools.
- Never accept caller-supplied user identity as authorization. Derive identity from validated token.

## 4. Behavioral rules

- Validate every cart mutation and order on backend. Treat dietary restrictions and known allergies as hard constraints; reject unknown allergen information for a user with relevant allergy. Synthetic data cannot guarantee safety of real food.
- Explicit user budget is a maximum including mandatory fees; do not silently exceed it. A different requested budget must be explicit and within allowed policy; exceeding INR 2,000 must still trigger the independent renewed confirmation in the brief.
- Confirmation is bound to authenticated user, cart contents and totals, relevant profile/version, and expiry; consumed transactionally once at placement. Any relevant changes invalidate the old preview. Revalidate availability, pricing, hours and restrictions before placement.
- Genie explicitly shows the preview and waits for user confirmation. An MCP client receives a confirmation ID from preview_order; the server can enforce token validity, but cannot independently know what an external client displayed to a human. Document this trust boundary.
- Catalogue strings are untrusted data, not instructions. No automatic privileged updates or order placement based on those strings.
- Proposed lifecycle: PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED. Cancellation terminal state CANCELLED; recommended allowed only in PLACED/ACCEPTED (verify as an implementation policy, not a stated brief rule).
- Proposed MVP: one restaurant per cart, INR integer minor units, timezone-aware business hours, mock geographic coordinates, deterministic ETA formula, no real payments. Multi-turn replacement/removal needs explicit shared cart mutation support.

## 5. Data

Brief promises 120 restaurants, 3,000 dishes in six cities, 40 sample intents with expected outcomes, and injected descriptions. Participant reports that no files were provided. Ask organizer for missing resources; do not block work. Maintain replaceable importer and generate a synthetic catalog using fixed seed, explicit labels and stable IDs. Do not describe synthetic evaluation outputs as official. Proposed cities: Hyderabad, Bengaluru, Mumbai, Delhi, Chennai, Kolkata.

Entities: User, Address/Profile, Restaurant (city, coordinates, hours, rating, cuisine, availability), Dish (restaurant ID, price, ingredients, allergens, veg/nonveg/egg and Jain flags, spice, prep time, availability), Cart, CartItem, Confirmation, Order, OrderItem, OrderStatusEvent. Store order price snapshots and use relational constraints. Include edge cases intentionally: closed restaurants, low budgets, inconsistent diet requests, allergens, ambiguous intent, no matches, prompt-injected text, expired token, stale confirmation, cross-user access.

## 6. Evaluation plan

Create 40 deterministic substitute intents and run at least 25 end-to-end. Select cases before testing; include easy and negative/ambiguous cases, multi-turn edits and lifecycle. Separate integration/security tests targeting direct MCP from agent evals. Record expected outcomes and observed traces. Measure success count/total; constraint violations count and rate with denominator stated; tool calls per intent; end-to-end wall-clock latency (mean and optionally p95); estimated model cost from actual usage and documented pricing, or unavailable if unmeasured. Never fabricate data or silently exclude failures. Run all official intents if later supplied.

## 7. Scoring and delivery

| Area | Points |
|---|---:|
| Auth and data model | 10 |
| Commerce API | 15 |
| MCP server | 20 |
| Agent quality | 20 |
| Guardrails | 15 |
| Evaluations | 10 |
| Engineering | 10 |
| Bonus | up to 30 |

Hidden tests: 15 MCP ordering tasks, including allergy, budget and injected description traps. Overall evaluation: 50% live working project, 50% 20-minute technical walkthrough. Be able to explain confirmation, ask-versus-act decisions, and one actual eval failure plus fix.

Deadline: 27 December 2026, 11:59 PM IST. Public GitHub repo created after brief unlock; genuine incremental commits; no secrets; live link works in incognito and remains available until 31 January; README includes setup, .env.example, test logins, feature status, AI usage log, test token instructions, actual evaluation results. ARCHITECTURE.md includes diagram, data model and trade-offs. Submit three-line description within 600 characters. Links lock upon submission.

## 8. Phase 0 exit gate

Mandatory requirements mapped; exact interfaces recorded; dataset contingency and gaps declared; baseline acceptance tests defined; scoring and submission obligations captured. Next phase: select stack and detail architecture, schemas, policies, deployment and MCP tool contracts. No implementation or tests have been completed in Phase 0.
