# AGENTS.md

## Cursor Cloud specific instructions

### Overview

This is a Japanese restaurant operations management tool (飲食店経営管理ツール) — a single-process Python FastAPI monolith serving both API endpoints and server-rendered HTML templates with Jinja2. SQLite is used as the embedded database (auto-created at `./restaurant.db`).

### Running the dev server

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The server will auto-create the SQLite database on first start. No migrations or external services needed.

### Key gotchas

- **Starlette/Jinja2 compatibility**: The code uses the old-style `TemplateResponse(name, {"request": request})` API. The latest Starlette (>=1.0) and FastAPI (>=0.136) are incompatible — they require `TemplateResponse(request, name)`. Use `fastapi==0.110.3` (which pins `starlette==0.37.2`) to avoid this issue. The `requirements.txt` specifies `>=` constraints, so a bare `pip install -r requirements.txt` may pull incompatible versions. If the homepage returns "Internal Server Error" with `TypeError: unhashable type: 'dict'`, downgrade: `pip install 'fastapi==0.110.3'`.
- **No test suite**: The repository does not include automated tests. Use `pytest` for any tests you add.
- **Linting**: Run `ruff check app/` — existing code has ~15 lint warnings (unused imports, `== True` comparisons) which are pre-existing.

### API endpoints

- `GET /` — HTML dashboard
- `GET /health` — health check
- `GET /docs` — Swagger UI
- `POST/GET/PUT/DELETE /api/sales` — sales CRUD
- `POST/GET/PUT/DELETE /api/menu` — menu CRUD
- `POST/GET /api/inventory` — inventory management
- `POST/GET /api/staff` — staff management
- `GET /api/dashboard/summary` — dashboard KPIs
