# Windwise

A friendly UK wind app built on public Microsoft Aurora forecasts. The full plan is in PROJECT_PLAN.md. Read the section you need, not the whole file each time.

## Rules that never change
- Aurora files from the NOAA public bucket are the only live data. No private, company or personal data.
- Free and open source only. The app must run with no key and no paid service.
- Never invent a number. Every number on screen comes from data/latest.json.
- Never say work is safe. Always show how sure we are.
- Never download a whole .nc file. Each one is about 4.7 GB. Read only the UK part.
- Never edit data/latest.json by hand. Only pipeline/build.py writes it.

## Commands
- Python tests: `uv run pytest -q`
- Build the forecast: `uv run python -m pipeline.build`
- Backend: `uv run uvicorn backend.main:app --reload`
- Frontend, from frontend/: `npm run dev`, `npm run typecheck`, `npm run build`

## How we work
- One phase at a time. PROGRESS.md says which. Stop after each phase and show the result.
- The shapes in data/sample.json and data/api-examples/ are the contract between backend and frontend. Change them only in the main session, never inside a worktree.
- Each folder has one owner agent. Do not edit another agent's folder.
- Small commits with a plain message. Never push or deploy without a clear yes from the user.
- The user reads plain English. Explain results simply and show what to click or run.
