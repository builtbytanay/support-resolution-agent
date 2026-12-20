# Support Resolution Agent

A ticket workspace with local retrieval-augmented drafts, source IDs, approved team memory and a human-reviewed local reply outbox.

**React + Vite frontend · FastAPI · LangGraph · real MCP stdio tools · SQLite persistence**

## Run

Requires Python 3.11+, Node.js 22.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --locked
cp .env.example .env
cd frontend
npm ci
npm run build
cd ..
uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Offline mode needs no external accounts or model calls.
For development, run the backend and `npm run dev` inside `frontend` in separate terminals;
Vite proxies `/api` to the backend. API documentation: http://127.0.0.1:8000/docs.

Live AI is optional: set `OPENAI_API_KEY` in the backend `.env`, optionally `OPENAI_MODEL`
(default `gpt-4.1-mini`), and enable Live AI in the UI. Provider charges apply. Inputs and tool
evidence are sent to OpenAI in this mode. No key belongs in the React bundle.

## Workflow and review

A run validates input, starts a real local MCP subprocess, discovers its domain tools,
and invokes them through the MCP protocol. An explicit LangGraph workflow collects evidence,
drafts a report and appends a deterministic review checklist. Offline drafting is rule-based;
it is not an LLM simulation. Live mode rewrites the draft from the retrieved evidence.
The fixed tool plan is deliberate: the model cannot execute arbitrary code or select new tools.

The result is persisted as `pending_review`. Edit the draft and approve or reject it.
Approval creates the local action artifact in the same SQLite transaction; repeated decisions
return HTTP 409, preventing duplicate actions. Rejection creates no action. Review is a human
gate after the graph completes, not a claim of automatic correctness or a LangGraph interrupt.
History, approved artifacts and memory survive restarts in `.state/workspace.db`.

Retrieval uses local 256-dimensional feature-hashed word vectors stored in SQLite, with cosine ranking. These are lexical embeddings, not neural semantic embeddings; collisions and irrelevant matches are possible. Bundled sample product docs are fictional. Approval saves the exact edited reply to a local outbox with `delivered: false`; it never emails a customer. Approved replies are team resolution memory, not policy authority. The knowledge library displays all citation sources.

## Checks

```bash
uv run ruff check .
uv run pytest -q
cd frontend
npm test
npm run build
```

Backend tests exercise real MCP subprocess runs, persistence, approval, rejection, invalid inputs
and duplicate decisions, plus domain-specific checks. React tests cover editing, approval and
backend errors. Production bundling is checked separately. GitHub Actions repeats these checks.
No live provider account or real external delivery is covered by these tests.

## Local application boundaries

This is a runnable single-user local app, not a hosted multi-tenant service. Bind to localhost.
It has no authentication or authorization system; add these before any remote deployment.
There is no customer messaging integration. Approval artifacts are local unless an explicit
integration is implemented. Database files, credentials, environments and dependencies are ignored.

Tool output and user input are treated as untrusted evidence; model instructions cannot guarantee
resistance to prompt injection. Human review remains necessary. A run has a 180-second budget.
The UI renders draft text as plain text, not executable HTML. User input is capped at 100 KB JSON.
Live provider output is not guaranteed to be factually correct. Avoid private data in public demos.

## Files

- `frontend/src/App.jsx` — React input, evidence, history, editing and review controls.
- `backend/main.py` — FastAPI endpoints and transactional approval.
- `backend/agent.py` — MCP connection and LangGraph stages.
- `backend/domain.py` — domain-specific tools, fixtures, reports and approval actions.
- `backend/store.py` — persistent SQLite state.
- `tests/` — backend integration and domain tests.

## References

[React](https://react.dev/) · [Vite](https://vite.dev/guide/) ·
[FastAPI](https://fastapi.tiangolo.com/) · [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) ·
[Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk)

MIT — see [LICENSE](LICENSE). Publishing the repository does not deploy a hosted application.
