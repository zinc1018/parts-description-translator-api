# Architecture

## Purpose

This project models a practical application workflow:
- query source data,
- translate selected descriptions,
- update the database,
- expose the process through an API.

## Flow

1. Repository loads parts that need translation.
2. Translation service calls a provider interface.
3. Workflow stores translated descriptions back into SQL.
4. API provides preview and execution endpoints.

## Components

### `repository.py`

Handles SQL access for:
- reading pending parts,
- updating translated descriptions,
- creating or connecting to the database.

### `translator.py`

Defines:
- a generic translator interface,
- a development mock translator,
- a Hugging Face HTTP client implementation.

### `workflow.py`

Coordinates:
- selecting records,
- translation,
- update operations,
- summary output.

### `api.py`

Exposes FastAPI endpoints so the project looks like a real service rather than only a script.

## Design Intent

The project keeps:
- translation logic separate from storage,
- storage separate from API,
- API thin and workflow-driven.

That structure makes it easy to extend toward production adapters later.
