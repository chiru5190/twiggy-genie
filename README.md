# Twiggy Genie

Competition project: AI-powered simulated food ordering through an authenticated MCP server and a web agent.

**Current status: Phase 2 foundation.** This is not a submission-ready ordering app. The temporary tool `connection_probe` only proves remote transport and authentication, and will be replaced with the eight required commerce tools. The database migration is an empty baseline. User accounts, evaluation tokens, food catalog, orders, cart, safety guardrails and real Genie integration are not built yet.

## Requirements on your laptop

- Python 3.12, Node.js 24 LTS, Git, uv, Docker Desktop (running), and a Gemini API key when testing the provider.
- Internet access to package registries. No real service credentials are needed for the local MCP probe.

### Windows PowerShell (from this project directory)

```powershell
python scripts/setup_env.py
docker compose up -d postgres
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

If uv is not installed: `python -m pip install uv` (then reopen terminal if necessary). The setup command generates a random JWT secret in the root ignored .env, without overwriting an existing file. Do not share .env. Docker's example password is intentionally local only; change it and DATABASE_URL together for any non-local environment. Alembic's initial migration merely establishes baseline; business tables will be added later.

Open a second PowerShell terminal in project root:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and check backend status. Backend docs: http://127.0.0.1:8000/docs. Health: http://127.0.0.1:8000/healthz. DB readiness: http://127.0.0.1:8000/readyz (503 if unavailable).

### Smoke tests

```powershell
cd backend
uv run python -m unittest discover -s tests -v
```

Tests start a fresh local Uvicorn instance on an ephemeral port; they do not use the public Gemini API or a database. Six actual tests passed on the development workspace. The full clean dependency install, PostgreSQL baseline migration and frontend build still require running locally.

### MCP Inspector (optional local interactive test)

Keep backend running. In a new terminal:
```powershell
cd backend
uv run python -m app.mcp_server.probe_token
```
This short-lived dev-only token prints to your terminal; never post it in chat or commit it. Start MCP Inspector in a separate terminal: `npx @modelcontextprotocol/inspector`. Choose Streamable HTTP, enter `http://127.0.0.1:8000/mcp`, and set Authorization header to `Bearer <token>`. Connect, list tools, call connection_probe. This scaffold does not implement OAuth login/discovery; use bearer authentication manually. The token and probe tool are disabled in production. The programmatic official SDK client was already tested on a real local HTTP connection; the graphical Inspector has not been tested here.

### Gemini provider smoke test

Add your own GEMINI_API_KEY to the ignored .env. The model is configurable with GEMINI_MODEL. When you're ready, run:
```powershell
cd backend
uv run python -m app.agent.provider_probe
```
This opt-in script sends a small real tool-call request and streaming request. It may cost money depending on API plan and access. It has not been executed in the development workspace; SDK method/model availability must be confirmed with your own key. Never paste the key into chat.

### Dependency locks

The preinstalled MCP SDK is 1.29.0 (v1 API), successfully tested; Phase 1 preferred v2 but allowed compatibility validation. The scaffold deliberately uses v1 for now. The base Python packages already present in the workspace are pinned; missing dependencies have bounded ranges. Run `uv lock` / `uv sync` and `npm install` locally; commit backend/uv.lock and frontend/package-lock.json. Registry connectivity was unavailable in the workspace, so we do not claim lockfiles exist.

### GitHub

Create a new empty public repo named twiggy-genie after brief unlock; use the source archive or import the included local history bundle if provided. If using an extracted source ZIP without .git, run git init -b main, git add . and git commit -m "chore: initialize Twiggy Genie foundation". Make sure `git status --ignored` shows .env ignored. Set remote to your own new repository (example URL; replace owner if needed):
```powershell
git remote add origin https://github.com/chiru5190/twiggy-genie.git
git push -u origin main
```
No GitHub account was authenticated in the execution workspace; publishing is pending. Preserve genuine future commit history. Do not claim development was done without AI: see AI_USAGE.md.

## Documentation

- ARCHITECTURE.md: Phase 1 implementation blueprint. Actual implementation status and SDK choice above take precedence.
- docs/REQUIREMENTS.md: Phase 0 competition requirements.
- docs/PHASE2_VERIFICATION.md: observed foundation verification and blockers.
- AI_USAGE.md: start of the competition AI usage log.
