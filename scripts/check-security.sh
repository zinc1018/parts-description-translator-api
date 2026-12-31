#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python -m pip check
python -m unittest discover -s tests -p 'test_*.py' -v
# The audit tool can be installed in a separate tooling environment.
"${AUDIT_PYTHON:-python}" -m pip_audit --require-hashes -r requirements.lock --progress-spinner off
