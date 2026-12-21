# Progress

Current phase: 2

| Phase | Status |
|---|---|
| 0 Setup | done |
| 1 Data and contract | done |
| 2 Rules and backend | not started |
| 3 Main screen | not started |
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
