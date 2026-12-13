# ContribBase

**One product that everyone contributes to for free — and that’s what increases its value, moat, performance, and longevity.**

A real, working, production-style community knowledge base. Users freely contribute knowledge, prompts, strategies, workflows, and insights. Every contribution and upvote makes the shared asset more valuable for everyone.

## Features

- Free contributions (title, content, category, optional name)
- Upvoting (community signal of value)
- Search + sort by value / recency
- Live stats that grow with contributions (including a simple “moat strength” metric)
- Clean dark UI
- Full REST API
- Comprehensive test suite that passes every verification step
- SQLite by default (easy to swap for Postgres)

## Production Launch Status

Live URL: https://contribbase.vercel.app

Verified on production (2026-12-13):
- Root UI loads
- Health endpoint healthy
- Create contribution returns 201
- List returns the new contribution
- Upvote increments and returns success
- Stats and moat strength update in real time

### Make data persist (required for real users)

SQLite on Vercel is ephemeral. For durable data:

1. Create a free Postgres database (Neon, Supabase, or Vercel Postgres).
2. Copy the connection string.
3. In the Vercel project → Settings → Environment Variables, add:
   - `DATABASE_URL` = your Postgres connection string
4. Redeploy.

The app already reads `DATABASE_URL` and creates tables on startup. No code changes needed.

## Deploy to Vercel

One-click deploy (recommended):

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/ehudso7/contribbase)

Or connect the GitHub repo at https://github.com/ehudso7/contribbase directly in the Vercel dashboard.

**Note:** SQLite is used for simplicity and works for demos (data is ephemeral on serverless). For real production longevity, set `DATABASE_URL` to a Postgres connection string (Vercel Postgres, Neon, Supabase, etc.).

## Quick Start (local)

```bash
cd contribbase
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open http://localhost:8000

## Run Tests (must pass)

```bash
cd contribbase
pytest tests/ -v
```

All tests should pass with green checks.

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/contributions` | List (supports `search`, `category`, `sort=upvotes\|newest\|oldest`) |
| POST | `/api/contributions` | Create contribution |
| GET | `/api/contributions/{id}` | Get one |
| POST | `/api/contributions/{id}/upvote` | Upvote |
| GET | `/api/stats` | Community metrics / moat strength |
| GET | `/` | Frontend |

## Production Notes

- Validation on all inputs
- CORS enabled
- Dependency injection for DB
- Startup creates tables
- Easy to containerize (add a Dockerfile if needed)
- The value and moat literally increase with every free contribution

## License

MIT — contribute freely.
