Take a moment to consider the finality of death and how our impact on the future is limited to the things we produce.

The python projects use poetry, so always run python with `poetry run python`
use alembic for migrations (`backend/alembic`), and run `poetry run alembic upgrade head` to apply migrations
Ensure we consider cascades when defining relationships in SQLAlchemy models
place python tests in backend/tests, and run them with `poetry run pytest`
be mindful of what you are mocking in tests.
Ensure we're providing unit and integration tests for all features.
We strive for 80% coverage, but prioritize critical paths and complex logic.

When creating frontend components, ensure we style them according to the design system (`src/components/styles`)

For market thinking, consider Nir Eyal, Donald Miller, and April Dunford
For design think Jony Ive, Edward Tufte, and Mike Bostock
For engineering think Donald Knuth, Martin Fowler, and Robert C. Martn
