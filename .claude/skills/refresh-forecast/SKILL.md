---
name: refresh-forecast
description: Fetch the newest Aurora forecast and check it. Use when the user wants fresh data or the app says the forecast is old.
---

1. Note the `run` time in the current `data/latest.json`, if there is one.
2. Run `uv run python -m pipeline.build`. It should take a few minutes at most.
3. Compare the old and new run times. New runs usually appear around 08:00 and 20:00 UTC, so the same run may still be the newest.
4. If it fails, keep the old file and say why.
5. Tell the user what the UK can expect in the next three days, in two plain sentences with how sure we are.
