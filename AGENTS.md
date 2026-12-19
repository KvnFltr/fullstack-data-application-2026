# GearShare project instructions

## Project layout

- The application lives in `seances/seance-4-webapp/tp/projet-demo/`.
- Backend: FastAPI, SQLAlchemy 2, PostgreSQL 16, and Alembic.
- Frontend: a separate FastAPI app rendering Jinja templates.
- Backend layers: `app/models/`, `app/repositories/`, `app/services/`, `app/routers/`.
- Session course handouts under `seances/` are reference material, not app source.

## Commands

Run these from `seances/seance-4-webapp/tp/projet-demo/`:

- Start the stack: `docker compose up --build -d`
- Run backend tests: `docker compose run --rm backend pytest`
- Create a migration while the stack is running:
  `docker compose exec backend alembic revision --autogenerate -m "description"`
- Apply migrations: `docker compose exec backend alembic upgrade head`
- Roll back one migration: `docker compose exec backend alembic downgrade -1`

## Conventions

- Keep business rules in services; repositories own database queries and persistence.
- Validate request data with Pydantic schemas, not ad hoc router checks.
- Use the existing domain exceptions and HTTP mapping: 401 unauthenticated, 403 forbidden,
  404 missing resource, and 409 business conflict.
- Derive owner and borrower identity from `CurrentUser`, never from request bodies.
- Name acceptance-criterion tests `test_ac_<story>_<criterion>_<behavior>`.
- Make new migrations reversible; never edit a migration that has already been applied.
- Keep changes within the validated feature plan.

## Security and course materials

- Never put real secrets in source files or commit `.env`.
- Do not rewrite or modify course handouts copied from the instructor's repository.
- Do not return password hashes or authentication tokens in API response schemas.
