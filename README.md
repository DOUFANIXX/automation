# Network Operations Console

This repository now runs as a unified internal Flask application for network operations workflows:

- Cambium subscriber inventory
- Ubiquiti subscriber inventory
- Huawei switch port inspection
- Huawei switch description/enabling workflows
- Switch inventory administration
- Background scan jobs
- Operational visibility and audit logging

## What changed

The original repository was a collection of disconnected Flask utilities and local launch scripts. It has been refactored into:

- one app entrypoint
- modular routes and services
- SQLite-backed operational state
- auth-protected access
- role-aware protection for operator and admin actions
- CSRF protection on forms
- audit logs
- background job execution for scans
- shared NOC-style UI

## Quick start

1. Create a virtual environment and install dependencies:

   ```powershell
   C:\Users\Mohamed\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and set real credentials:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Start the app:

   ```powershell
   C:\Users\Mohamed\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe run.py
   ```

4. Open `http://127.0.0.1:8080` unless you changed `HOST`/`PORT`.

## Authentication

- The app requires sign-in.
- If `BOOTSTRAP_ADMIN_PASSWORD` is not set, the app generates a bootstrap password in `instance/bootstrap_admin.txt`.
- Rotate that password immediately.

## Configuration

Primary runtime values live in `.env`.

Tracked config files:

- `config/scan_targets.json`
- `config/switch_inventory.seed.json`
- `config/ht_switch_inventory.seed.json`

Secrets must never be committed.

## Key paths

- `app/` - unified application code
- `config/` - tracked seed/config files
- `docs/` - architecture and decision notes
- `instance/` - runtime database, logs, secrets, and generated bootstrap files
- `tests/` - basic automated coverage

## Tests

```powershell
C:\Users\Mohamed\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe -m unittest discover -s tests
```

## Production notes

- Runs with `waitress` from `run.py`
- Flask debug mode is not used
- Reverse proxy and TLS termination should be handled upstream
- See `SECURITY_NOTES.md` and `docs/ARCHITECTURE.md`
