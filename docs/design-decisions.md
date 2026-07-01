# Design Decisions

## 1. FastAPI Instead Of Script-Only Execution

The project uses FastAPI because the goal is to show application-level development, not only scripting.

Why:
- stronger portfolio signal,
- easier to demonstrate request/response design,
- closer to real internal tools or service workflows.

## 2. Translator Interface Before Provider Lock-In

The translation provider is abstracted behind an interface.

Why:
- makes the project testable without external calls,
- allows a Hugging Face-backed implementation without hardwiring it into the workflow,
- keeps room for future provider changes.

## 3. SQLite First

SQLite is used as the first SQL target.

Why:
- good enough to prove query/update behavior,
- portable for demonstration,
- easy to seed and test.

## 4. Preview And Run Separation

The API supports preview and execution as different operations.

Why:
- translation updates should be inspectable before write-back,
- this mirrors real operational safety patterns,
- it gives a better controls story than a one-step destructive update.

## 5. Mock Translation Provider Included

The project includes a development translator that returns deterministic results.

Why:
- tests should not depend on external APIs,
- local demonstration should still work without secrets,
- it shows engineering discipline around external integrations.
