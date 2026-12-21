# Progress

Current phase: 4

| Phase | Status |
|---|---|
| 0 Setup | done |
| 1 Data and contract | done |
| 2 Rules and backend | done |
| 3 Main screen | done |
| 4 Ask | not started |
| 5 Updates and launch | not started |
| 6 Polish | not started |

## Notes for the next session

- Phase 0 finished on 21 December 2026. The starter code read the 12:00 UTC run in about 27 seconds and printed UK wind power.
- The reviewer agent was not run for phase 0. The main session checked the setup itself.
- Phase 1 finished on 21 December 2026. The job takes about 25 seconds and the file is 63 KB.
- The rules for every answer are in `data/api-examples/README.md`. Read it before building phase 2 or 3.
- `data/sample-storm.json` is a real stormy run from 25 October 2026. Use it to test storms and calm spells.
- The onshore formula drops a site to zero once its 10 metre wind reaches 11.25 m/s, because of the fitted factor of 2.4. Up to 4 GW could vanish in a widespread storm. It comes from the tested formula, so it was left alone. Decide with the user before changing it.
- Phases 2 and 3 finished on 21 December 2026 and were built at the same time. The reviewer said Ready, and most of what it found was fixed after that.
- To run it, start the backend and the frontend in two terminals. The commands are in `CLAUDE.md`. To see the stormy forecast, look at `.env.example`.
- `npm run dev:examples` in `frontend/` shows the screens with no backend. Add `?example=stormy`, `stale`, `none`, `offline` or `slow` to the address.
- `/api/ask` checks the question but always says it did not understand. Phase 4 builds the real answers. The place for the ask box is marked in `frontend/src/components/Hero.tsx`.
- Known and left for polish. On a small phone the day bar covers England until you scroll. Town names can sit under a dot. The coastline is rough when zoomed in. Not tested on a real phone, Safari or Firefox.
- For launch, `data/latest.json` must be part of the Vercel deploy, because it is the fallback when GitHub cannot be reached.
