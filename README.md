# ContractPilot — API contract testing lab

A standalone full-stack developer tool for validating HTTP response contracts against a fictional catalog service. The browser provides an editable JSON test suite, live execution report, status/type/value assertions, negative test coverage, per-request timing and JSON export.

## Quick start
```sh
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
uvicorn app:app --reload --port 8001
```
Open http://localhost:8001 and select **Run suite**. Change one expected HTTP status to see a failing assertion. API docs: /docs.

## Architecture
Browser (HTML/CSS/JavaScript) → FastAPI/Pydantic suite validation → HTTPX ASGI transport → separate fictional fixture API → assertion engine → execution report. No external network targets are allowed; tests execute actual ASGI HTTP request/response semantics in-process, not internet latency measurements.

A test definition looks like:
```json
{"name":"Health contract","method":"GET","path":"/health","status":200,"equals":{"status":"ok"}}
```
Optional fields maps response keys to expected JSON types. Optional body supplies a JSON payload. The six built-in cases cover health, product contract, missing product, successful order, invalid quantity and unknown product. Assertion failures provide deterministic review suggestions, not LLM analysis. No AI model is integrated in this project version.

## Testing and deployment
Run python -m pytest -q. GitHub Actions runs the same command. Docker: docker build -t contract-pilot . then docker run --rm -p 127.0.0.1:8001:8000 contract-pilot.

Limitations: only the bundled fixture API, no external URLs, no server-side persistent run history, no authentication; do not expose an unrestricted service publicly without resource limits and review. This is a portfolio prototype with fictional data, no employer code or specifications. MIT license.

## Version 0.2 dashboard
Visual case creation/edit/removal, JSON editor, intentional failing suite, export, last 15 browser-local reports, and OpenAPI 3 JSON starter-case import restricted to the bundled fixture routes. Only explicit successful response status codes are imported; sample path/body values are placeholders for review. Diagnostics are deterministic HTTP/schema hints, not LLM output. History is browser-local, not an authenticated or durable server database. No external API calls.

## Source layout
- `app.py`: FastAPI routes, request models, fixture API and assertion engine.
- `index.html`: dashboard markup.
- `frontend/styles.css` and `frontend/app.js`: dashboard styling and behavior, served by FastAPI.
- `test_app.py`: API and asset regression tests.

Live demo: https://contract-pilot-purvaparekh111-1360.vercel.app
