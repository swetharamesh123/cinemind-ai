# CineMind — Agentic Movie Companion

**Not another "pick a genre" recommender:** describe your mood in plain English and a
**6-agent pipeline** understands the ask, searches **semantically**, ranks against a
**learned taste profile**, explains every pick, and a **Critic agent** enforces your
constraints — measured by a **35-case eval harness** and traced end to end.

Built by a React/TypeScript full-stack developer moving into Agentic AI / GenAI roles.
Companion projects: AgentDesk (MCP + RAG copilot) and InsightAgent (multi-agent data analyst).

> **Zero-key demo:** with no API key, agents run deterministically over a built-in demo
> catalogue (126 movies, original one-line synopses, labelled demo data) so everything
> works offline at zero cost. Set `OPENAI_API_KEY` for the OpenAI-compatible provider path
> and `TMDB_API_KEY` (on the API) for real TMDB posters, overviews, ratings,
India where-to-watch providers and live TMDB search.

## Live demo

| Surface | URL |
| --- | --- |
| Web app (Vercel) | https://cinemind-ai-eta.vercel.app |
| Cine API (Vercel) | https://cinemind-api.vercel.app |
| API docs (OpenAPI) | `<api-url>/docs` |

Demo admin login: `admin@cinemind.ai` / `demo1234` (change `DEMO_ADMIN_PASSWORD` in production).
Guest discovery needs no login; your taste profile is keyed by a browser guest id.

## What it does

- **Natural-language asks** — "like Interstellar but shorter, not too sad, Friday night
  with friends" → Intent agent parses mood, occasion, runtime/language/era/rating
  constraints, avoided genres and reference movies.
- **6-agent pipeline, streamed live** — Intent → Taste → Retrieval → Ranking → Explainer →
  Critic, with a visible step timeline (SSE over fetch) and stored traces.
- **Semantic retrieval** — pure-Python TF-IDF embeddings over synopsis/themes/moods
  (serverless-safe, no numpy), hybridised with structured filters and reference similarity.
- **Taste learning** — onboarding picks + like/dislike/watched/watchlist feedback update
  weighted genre/mood/theme/language/era vectors; the profile page visualises them and
  recommendations visibly shift.
- **Explainable ranking** — match %, per-movie score breakdown (semantic / taste / quality /
  diversity penalty), MMR diversity so the list isn't ten clones, and grounded
  why-this-fits reasons citing only catalogue fields.
- **Critic agent** — swaps out anything violating hard constraints (too long, wrong
  language, already watched/disliked, not family-safe) and logs its interventions.
- **Group movie night** — merge your profile with preset personas; consensus ranking where
  the least-happy person matters most, with per-person fit scores.
- **Indian + world cinema** — Hindi, Tamil, Telugu, Malayalam, Kannada, Marathi, Korean,
  Japanese, French, Spanish and Hollywood in one catalogue; generated CSS poster
  cards by default, real TMDB posters in the movie view when `TMDB_API_KEY` is set.
- **Evals + observability** — 35 golden cases via CLI/API/dashboard with a CI pass-rate
  gate; per-run traces with agent latencies, candidates and critic swaps.

## Architecture

```mermaid
flowchart LR
    subgraph Web["apps/web — Next.js + React + TypeScript"]
        UI["Landing · Discover · Taste profile · Group night · Watchlist · Evals · Traces"]
    end
    subgraph API["services/cine-api — FastAPI"]
        INTENT["Intent agent"]
        TASTE["Taste agent"]
        RET["Retrieval agent<br/>TF-IDF semantic search"]
        RANK["Ranking agent<br/>MMR diversity"]
        EXP["Explainer agent"]
        CRITIC["Critic agent<br/>constraint enforcement"]
        EVALS["Eval harness"]
    end
    DB[("SQLite default<br/>Postgres via DATABASE_URL")]
    TMDB["TMDB (optional)"]
    LLM["OpenAI-compatible LLM (optional)"]
    UI -->|"REST + SSE"| API
    INTENT --> TASTE --> RET --> RANK --> EXP --> CRITIC
    API --> DB
    API -.-> TMDB
    API -.-> LLM
    EVALS --> INTENT
```

Design notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) ·
Two-minute walkthrough: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)

## Tech stack

| Layer | Tech |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, hand-rolled SVG charts, Vitest |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2, JWT (PyJWT), PBKDF2 hashing |
| AI / agents | 6-agent pipeline, TF-IDF embeddings + cosine, MMR ranking, taste vectors, guardrails, eval harness |
| Data | SQLite by default, Postgres via `DATABASE_URL`; 126-movie demo catalogue in code |
| DevOps | Dockerfiles, docker-compose (web+api+postgres), GitHub Actions CI, Vercel-ready (web + serverless API) |

## Quickstart

```bash
make setup   # venv + backend deps + npm install
make api     # terminal 1: FastAPI on http://localhost:8000 (/docs)
make web     # terminal 2: Next.js on http://localhost:3000
make test    # backend pytest + frontend lint/typecheck/unit tests
make evals   # 35-case suite with an 85% gate
make build   # Next.js production build
```

Or `docker compose up --build` (web :3000, api :8000, postgres :5432).

## Environment variables

All optional — empty means deterministic demo mode + SQLite. See `.env.example`.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Postgres URL in production (`postgresql://…`) |
| `JWT_SECRET` | Long random secret in production |
| `CORS_ORIGINS` | Comma-separated web origins |
| `DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD` | Seeded admin |
| `OPENAI_API_KEY` | Enables the OpenAI-compatible provider path |
| `TMDB_API_KEY` | API only. Real TMDB posters/overview/rating + India where-to-watch in the movie view, and live TMDB search on Discover (v3 key or v4 read token) |
| `NEXT_PUBLIC_API_URL` | Web → API base URL (build-time) |

## Evals: methodology and real results

35 golden cases: intent parsing (11), constraint satisfaction (8), similarity relevance
(6), diversity (3), explanation groundedness (3), feedback learning (4). Latest local run
(deterministic demo mode, verified by running `make evals`): **35/35 passed (100%)**.

**Honest caveat:** in demo mode the agents are deterministic and the golden set was
authored alongside them, so treat this as a regression gate, not a generalisation claim.

## API overview

Interactive OpenAPI docs at `/docs`. Highlights: `POST /api/recommend`,
`POST /api/recommend/stream` (SSE), `POST /api/group`, `GET /api/movies`,
`GET /api/movies/{id}` (+ similar), `POST /api/profile/onboarding`, `POST /api/feedback`,
`GET /api/watchlist`, `GET /api/history`, `GET /api/traces` (JWT),
`POST /api/evals/run` (JWT), `GET /api/tmdb/search?q=`,
`GET /api/tmdb/enrich?title=&year=`, `GET /api/movies/{id}/enrich` (TMDB poster +
India providers; `connected:false` without a key, graceful degradation on TMDB errors).

## Deployment (Vercel)

1. **API project** — deploy `services/cine-api` files plus `main.py` (imports `app.main`)
   as a Vercel Python serverless project. Env: `DATABASE_URL=sqlite:////tmp/cinemind.db`
   (ephemeral demo DB; use Neon Postgres for durability), `CORS_ORIGINS=<web URL>`,
   strong `JWT_SECRET` / `DEMO_ADMIN_PASSWORD`, optional `OPENAI_API_KEY` / `TMDB_API_KEY`.
2. **Web project** — import the repo, Root Directory `apps/web`
   (`vercel.json` already uses `npm install`), set `NEXT_PUBLIC_API_URL=<api URL>`, deploy.
3. Update `CORS_ORIGINS` if the web alias differs, run evals once from the dashboard,
   and paste live URLs into the table above.

## Security & guardrails

- Prompt-injection requests are refused by the Intent agent.
- Explanations cite only catalogue fields — no invented facts about a movie.
- Family mode excludes adult-rated titles via the Critic agent.
- Demo data is labelled everywhere; without `TMDB_API_KEY` poster cards are generated
  and where-to-watch is a labelled placeholder. The TMDB key stays server-side, is
  never logged or returned, and TMDB failures degrade to the demo presentation.

## Roadmap

- Neural embeddings + pgvector when a hosted DB is attached; TMDB-backed catalogue
  expansion beyond the 126 demo titles; collaborative filtering across users;
  watch-party voting links.

## Resume bullets

- Built and deployed CineMind, an agentic movie companion (Next.js, React, TypeScript,
  FastAPI): a 6-agent Intent→Taste→Retrieval→Ranking→Explainer→Critic pipeline, streamed
  over SSE, turning plain-English mood/constraint asks into explained recommendations.
- Implemented semantic retrieval with pure-Python TF-IDF embeddings, MMR-diversified
  ranking with exposed score breakdowns, and a Critic agent enforcing hard constraints
  (runtime, language, family-safety, watched/disliked) with logged swaps.
- Shipped a learning taste profile (onboarding picks + like/dislike/watched/watchlist
  feedback updating weighted genre/mood/theme/language/era vectors), group movie-night
  consensus ranking with per-person fit, and a 126-title Indian + world cinema catalogue.
- Verified with 27 backend tests (incl. mocked-transport TMDB search/enrichment),
  frontend lint/typecheck/unit tests and production build,
  plus a 35-case golden eval harness (intent, constraints, similarity, diversity,
  groundedness, learning) gated in CI; zero-key deterministic demo mode with optional
  OpenAI-compatible and TMDB integrations.

## Licence

MIT
