# Contributing

Thanks for your interest in Nexus. Bug reports, fixes and improvements are welcome.

## Getting set up

Follow [Local development](README.md#local-development) in the README. The offline planner is the
default, so you do not need an OpenAI key to work on the code or run the tests.

## Making a change

1. Open an issue first for anything larger than a small fix, so we can agree on the approach.
2. Create a branch from `main`.
3. Keep the change focused. Add or update tests for any behaviour you change.
4. Run the checks before you push:

   ```bash
   cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
   cd frontend && npm run lint && npm run format:check && npm run typecheck && npm test
   ```

   For changes to user flows, also run the Playwright tests against the Docker stack (see
   [Testing](README.md#testing)).

5. Open a pull request that explains what changed and why, and how you tested it. CI must pass
   before review.

## Code guidelines

- **Backend.** Routes stay thin. Business rules belong in `app/services`, database queries in
  `app/repositories`, and every query on workspace data filters by workspace. Schema changes need
  an Alembic migration (`uv run alembic revision --autogenerate -m "..."`), checked by hand.
- **Tools.** A new tool subclasses `Tool` in `app/agents/tools`, validates its arguments with a
  Pydantic model, performs a real operation and is registered in `registry.py`. Set
  `requires_approval = True` for anything that leaves the workspace.
- **Frontend.** Code lives in `src/features/<feature>` (components, services, schemas, types).
  API calls go through `src/lib/api/client.ts`; the browser never handles the token. Forms are
  validated with zod schemas, and every page has loading, empty and error states.
- **Errors.** Raise the `AppError` subclasses in `app/core/exceptions.py` so every error keeps the
  same response shape.
- **Secrets and data.** Never commit `.env` files, API keys or real customer data. Example content
  must be fictional.

## Commit messages

Write short, imperative subjects ("Add retry for webhook delivery"), with a body when the reason
for the change is not obvious from the diff.

## Reporting security issues

Please do not open a public issue for security problems. Contact the maintainer through their
GitHub profile instead.
