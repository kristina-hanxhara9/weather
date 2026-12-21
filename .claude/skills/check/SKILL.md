---
name: check
description: Run every project check and explain the result in plain words. Use before merging, before launch, or when the user asks if everything works.
---

Run these from the main folder. Skip a part that does not exist yet and say so.

1. `uv run ruff check .`
2. `uv run pytest -q`
3. In `frontend/`, run `npm run typecheck` and `npm run build`
4. Check `data/latest.json`. It must be under 300 KB. UK power must be from 0 to 18. Say how old the forecast is.
5. Search tracked files for keys and for files over 1 MB.

Give a short list with pass or fail for each. For a failure, say what it means for a person using the app and how you would fix it. Do not hide a skipped check.
