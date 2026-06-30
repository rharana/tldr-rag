# Contributing

## Development setup

```sh
python -m venv .venv
. .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -e ".[dev,answer]"
docker compose up -d              # PostgreSQL + pgvector for integration runs
```

## Tests

The parser tests need neither a database nor the embedding model:

```sh
pytest
```

## Linting and formatting

The project uses `black` (line length 100) and `flake8`:

```sh
black .
flake8 .
```

Both run in CI on every push and pull request (see
`.github/workflows/ci.yml`).

## Commit and branch conventions

Work happens on topic branches named `<type>/<scope>` and merged into `main`.
Commits follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <imperative description>
```

Common types: `feat`, `fix`, `docs`, `test`, `build`, `ci`, `chore`. For
example:

```
feat(retrieval): add hybrid vector and lexical search
docs: document the schema and retrieval model
```
