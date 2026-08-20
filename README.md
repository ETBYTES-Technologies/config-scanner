# config-scanner

Scans a directory of microservice repositories for config drift across
`.env` files, `docker-compose.yml`, Helm `values.yaml`, and JSON configs.
Flags orphaned variables, variables missing from services that otherwise
share them, and type mismatches (e.g. `TIMEOUT=30` vs `TIMEOUT=30s`).

## Install

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Usage

```bash
config-scanner /path/to/repos-root
```

`repos-root` should contain one subdirectory per service/repository. Each
subdirectory is walked recursively for `.env*` files, `*compose*.yml`,
Helm-style `values.yaml`, and `*config*.json` / `*env*.json` files. Nested
YAML/JSON keys are flattened with dot notation (e.g. `redis.url`).

```
Scanned 5 service(s): auth, billing, inventory, notifications, payments

❌ CRITICAL: Service 'auth' missing `REDIS_URL` (present in 4 other services)
⚠️ WARNING: 'billing' has `TIMEOUT=30` (int), 'payments' has `TIMEOUT=30s` (duration)
ℹ️ INFO: `DB_URL` only defined in 'auth' (orphaned)
✅ OK : 1 variable consistent across all 5 services.
```

`--required-threshold N` (default `2`) sets how many services a variable
must appear in before its absence elsewhere counts as CRITICAL rather than
an orphaned one-off.

## Tests

```bash
.venv/bin/pytest
```
