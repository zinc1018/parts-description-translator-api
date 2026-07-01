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

Copy `.env.example` to `.env` and set:
- `PARTS_TRANSLATOR_PROVIDER=mock` for local development
- `PARTS_TRANSLATOR_PROVIDER=huggingface` for the Hugging Face-backed client
- `PARTS_TRANSLATOR_HF_ENDPOINT` and `PARTS_TRANSLATOR_HF_TOKEN` for the live translation API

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
- unit tests.

Not implemented yet:
- real Hugging Face auth and deployment config,
- async job queue,
- retry policy and rate limiting,
- production database adapters beyond SQLite,
- audit trail and operator approval flow.
