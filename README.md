# Parts Description Translator API

FastAPI project for translating English parts descriptions to French using a Hugging Face-backed translation service and writing the results back to SQL.

## Purpose

- Demonstrate API and automation development using Python and FastAPI.
- Show a realistic workflow that reads operational product data, translates it, and updates structured storage.
- Provide a stronger application-building example for a portfolio moving toward AI-assisted development.

## What It Does

The service:
- reads part descriptions from SQL,
- filters rows that need translation,
- sends text to a translation provider,
- writes translated descriptions back to SQL,
- exposes API endpoints to preview and run the translation workflow.

## Repository Layout

- `src/parts_translator/`
  API, services, repository, models, and config.
- `sql/`
  SQLite schema and sample seed data.
- `tests/`
  Unit tests for translation workflow and repository behavior.
- `docs/`
  Architecture and design notes.

## Environment

Copy `.env.example` to `.env` and set (see [security and migration checklist](docs/security-hardening.md)):
- `PARTS_TRANSLATOR_PROVIDER=mock` for local development
- `PARTS_TRANSLATOR_PROVIDER=huggingface` for the Hugging Face-backed client
- `PARTS_TRANSLATOR_READER_TOKEN` and `PARTS_TRANSLATOR_WRITER_TOKEN` to separate read and write credentials
- `PARTS_TRANSLATOR_HF_ENDPOINT`, `PARTS_TRANSLATOR_HF_TOKEN`, and `PARTS_TRANSLATOR_MODEL_REVISION` for the approved dedicated inference endpoint
- `PARTS_TRANSLATOR_ENV=production` for live operation; mock write-back defaults to disabled and requires explicit development opt-in

Install the tested Python 3.12 Linux runtime dependencies first:

```sh
python -m pip install --require-hashes -r requirements.lock
```

All catalogue/translation routes require `Authorization: Bearer <role-token>`.
Only the writer may call `POST /translate/run`. `GET /health` is public liveness.

## Run The API

```sh
uvicorn src.parts_translator.api:app --reload
```

Or:

```sh
./run.sh
```

## Example Endpoints

- `GET /health`
- `GET /parts/pending`
- `POST /translate/preview`
- `POST /translate/run`

## Run Tests

```sh
python3 -m unittest discover -s tests -p "test_*.py"
```

## Current Scope

Implemented now:
- FastAPI service structure,
- SQLite-backed repository,
- translation client interface,
- mock translation provider for development and tests,
- batch translation workflow,
- API endpoints,
- unit tests, security checks and atomic translation provenance.

Not implemented yet:
- verified live Hugging Face deployment and model attestation,
- async job queue,
- ingress rate limiting,
- production database adapters beyond SQLite,
- individual operator identity and separate approval flow.
