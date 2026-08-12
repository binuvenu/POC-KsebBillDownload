# KSEB Bulk Bill Downloader

Bulk-download KSEB bills from a CSV input, then export one ZIP of successful bills plus a processing report.

## Current status
Core workflow is implemented with mock KSEB mode:
- Upload and validate CSV
- Start background batch processing
- Track progress
- Download one ZIP of successful bills
- Download processing report CSV

Live KSEB request integration is still pending and will replace mock mode in app/services/kseb_client.py.
The client now includes live-mode retry/backoff and response classification scaffolding, but field names/endpoints still need final verification from KSEB network capture.

## Local setup
1. Create and activate a virtual environment.
2. Install dependencies from requirements.txt.
3. Start server: `uvicorn app.main:app --reload`
4. Open: `http://127.0.0.1:8000`

## Run tests
`pytest -q`

## VS Code task
- Task name: `Run FastAPI Dev Server`
- Starts the app with auto-reload on `http://127.0.0.1:8000`

## Environment
- Copy `.env.example` to `.env`
- Default mode is `KSEB_MODE=mock`

Mock behavior:
- Consumer numbers ending with `9` return "Consumer not found"
- Other rows return a synthetic PDF for end-to-end testing

Live mode settings (needs verification before use):
- `KSEB_MODE=live`
- `KSEB_BILLVIEW_URL` (required)
- `KSEB_REFERER_URL` (optional)
- `KSEB_USER_AGENT` (optional)
- `KSEB_TLS_VERIFY` (default `true`; if SSL chain issues occur with `old.kseb.in`, temporarily set `false` in trusted environments)

Automatic cleanup:
- Background cleanup task runs periodically.
- Expired job folders under `temp/` are removed based on `JOB_TTL_HOURS`.

## Deployment
Deployment-ready files included:
- `render.yaml`
- `Procfile`
- `Dockerfile`

### Render (recommended for this backend)
1. Create a new Render Web Service from this project.
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Set env vars:
	- `KSEB_MODE=live`
	- `KSEB_BILLVIEW_URL=https://old.kseb.in/billview/index.php`
	- `KSEB_REFERER_URL=https://old.kseb.in/billview/index.php`
	- `KSEB_TLS_VERIFY=false`
	- `REQUEST_DELAY_SECONDS=1.5`
	- `RETRY_COUNT=2`
	- `RETRY_BASE_DELAY_SECONDS=2.0`
	- `MAX_ROWS=120`
5. Deploy and open the generated public URL.

### Important note
This environment cannot publish a public deployment URL directly because no deployment CLI/account session is available here. Once deployed in your provider account, share the URL and I will validate it end-to-end.

## Sample CSV format
Name,MobileNumber,ConsumerNumber
John Doe,9876543210,0123456789
