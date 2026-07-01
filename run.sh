#!/usr/bin/env sh
set -e

python3 -m uvicorn src.parts_translator.api:app --reload
