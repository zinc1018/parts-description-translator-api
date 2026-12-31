# Translation security and deployment checklist

## Inference migration

The legacy api-inference.huggingface.co URL is rejected. The supported live path
is an operator-approved HTTPS Hugging Face dedicated Inference Endpoint
(*.endpoints.huggingface.cloud), configured for Helsinki-NLP/opus-mt-en-fr.
The client uses the documented JSON inputs request and bearer authentication;
it accepts the translation_text object or a single-element list. TLS verification
is enabled, redirects and environment-configured proxies are disabled. The
model is bilingual; no source/target parameters are needed.

References (reviewed 2026-12-30):
- https://huggingface.co/docs/inference-providers/main/tasks/translation
- https://huggingface.co/docs/inference-endpoints/en/guides/test_endpoint
- https://huggingface.co/docs/inference-endpoints/engines/toolkit
- https://huggingface.co/Helsinki-NLP/opus-mt-en-fr

The model card lists HF Inference API, but this is not evidence of successful
authenticated inference, guaranteed capacity, or revision pinning on the shared
router. This PR intentionally does not use the shared router. The dedicated
endpoint protocol is documented; actual deployment compatibility, cost,
availability, and the deployed model revision are **not live-verified**.
The model card also warns that the translation pipeline is removed in Transformers
v5; a dedicated endpoint may require a vetted custom handler using direct model
loading with patched dependencies and trusted artifacts. Do not downgrade to a
vulnerable dependency simply to restore pipeline support.

Before enabling live mode:
1. Have IT approve a dedicated private endpoint, data residency/retention and
   permitted catalogue data, service account and least-privilege inference token.
2. Confirm exact upstream model commit, weights integrity, patched runtime
   dependencies and endpoint revision in its deployment configuration.
3. Configure that endpoint and the 40-character deployed commit in the app.
   The audit label is operator-configured, not remotely attested; the client
   cannot enforce what model an endpoint actually serves.
4. Run an authenticated preview with synthetic catalogue descriptions and check
   French quality, identifiers and units with a bilingual reviewer. Confirm
   error handling before permitting write access. No endpoint was created or
   called in this change, and no production descriptions were transmitted.

## Credentials and write-back

Set distinct generated read and write bearer tokens (at least 32 ASCII
characters; generate each with Python secrets.token_urlsafe(32)). Store them
outside git; do not reuse the Hugging Face token. All catalogue and translation
routes require a role token, except /health. Reader can preview; writer can
preview and run. Missing/invalid credentials get 401; insufficient role gets 403.
Use TLS at the API ingress, network restrictions/rate limits, and rotate secrets.
Shared role tokens do not establish individual operator identity; integrate
enterprise identity and per-operator auditing before wider production rollout.

Set PARTS_TRANSLATOR_ENV=production and PARTS_TRANSLATOR_PROVIDER=huggingface
for live deployments. Missing credentials, unsupported provider, endpoint, or
revision cause startup failure. Default mock mode is inert for writes unless
explicitly enabled in development with a write token. Never point development
mode at a production database. Production does not seed sample rows.

Preview remains read-only. Run is an explicit authorized action, not a persisted
approval of a specific preview; it re-translates pending rows. A separate
human-approval workflow remains a future feature. Each successful run atomically
writes all results and provenance to translation_audit, conditional on rows still
being pending and their original descriptions unchanged. Back up existing SQLite
databases before upgrading; the new table is created without changing old rows.
Restrict and retain the audit database according to policy; it contains source
and translated text. Existing translations have no retroactive provenance.

Transient inference failures are retried at most twice; numeric Retry-After up
to five seconds is honored, longer/unsupported values defer the request. Connection
failures may retry; ambiguous read/write timeouts, auth failures, invalid
responses and redirects do not. Retries can incur provider charges. The batch
does not write any results if inference fails. A health response reflects API
liveness, not inference readiness. Limit requests at ingress; large batches can
take time, and a durable job queue remains future work.

## Dependency checks

The runtime lock targets Python 3.12 on Linux. Install with
python -m pip install --require-hashes -r requirements.lock.
Regenerate via uv pip compile pyproject.toml --python-version 3.12 --generate-hashes -o requirements.lock.
Other Python versions/platforms require their own validated lock. Install
pip-audit==2.10.1 in a separate tooling environment and run
AUDIT_PYTHON=/path/to/audit/bin/python sh scripts/check-security.sh.
The CI job performs the same checks with no deployment or credentials.
Scan results are point-in-time and apply only to the client lockfile, not the
remote model runtime. Re-audit before release and when advisories are published.

Local validation: 14 tests passed using a fresh hash-locked Python 3.12 venv;
pip check passed; pip-audit reported no known vulnerabilities on 2026-12-30.
The installed Starlette emits a TestClient/httpx deprecation warning; tests
still pass. No live provider call was performed.
