# Progress

Current phase: 5

| Phase | Status |
|---|---|
| 0 Setup | done |
| 1 Data and contract | done |
| 2 Rules and backend | done |
| 3 Main screen | done |
| 4 Ask | done |
| 5 Updates and launch | in progress |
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
- Known and left for polish. On a small phone the day bar covers southern England until you scroll. The coastline is rough when zoomed in. Not tested on a real phone, Safari or Firefox.
- For launch, `data/latest.json` must be part of the Vercel deploy, because it is the fallback when GitHub cannot be reached.
- Phase 4 finished on 22 December 2026. Ask works with no AI and no key. `backend/question.py` reads the question, `days.py`, `places.py` and `words.py` help it, and `ask.py` writes the answer with `rules.py`.
- The Ask rules and 33 example answers are in `data/api-examples/`. `tests/backend/ask_truth.py` works out every expected sentence again from the raw forecast. If the wording changes in the contract, change that file too.
- The ask-tester ran two rounds with 374 questions, and the reviewer checked the phase once. The fixes after that were checked by the main session, not by the reviewer again.
- Ask matches words and does not understand meaning. Some figures of speech still get a wind answer, and some fair questions are not understood. It has no Ollama option yet, which the plan lists as optional.
- Small difference left alone. For a wind just over the too windy line, the site list says "over 27 mph" and Ask says "about 27 mph".
- The first automatic update ran on 22 December 2026 at 03:26 UTC, about five hours after its 22:30 slot. It worked and had nothing new to save. By 13:45 UTC the 08:30 and 10:30 runs had not appeared, although a new forecast was out at 08:03. Look at this in phase 5.
- The site went live on 22 December 2026 at https://weather-rouge-mu.vercel.app from this repository. Every route and ten Ask questions gave the same answers there as on the local copy.
- `vercel.json` runs the frontend and the backend as two services. `backend/requirements.txt` is what the site installs, so keep it small. The data job packages are in the `pipeline` group in `pyproject.toml`.
- The live site reads each new forecast from the public GitHub address. If the repository becomes private, that stops working and needs another way.
- On wide screens the map used to slide over the site list when scrolling. Fixed on 22 December 2026.
- A second automatic update ran on 22 December 2026 at 16:01 UTC. It worked, but it was hours late again.
- Late updates. The last 59 forecasts came out about 8 hours after their start time, nearly always between 08:02 and 08:08 or 20:03 and 20:09 UTC. Only GitHub is late. `.github/update.sh` now runs every two hours, and a job that starts up to three hours early waits for the new forecast. Tested with a pretend clock, not yet seen working on GitHub.
- The Aurora file has wind, temperature, pressure and humidity. It has no rain, so it cannot forecast hydro power.
- The map can show working UK wind farms and hydro sites. They are places only, with no forecast. The list is `data/power-sites.json`, made by `scripts/power_sites.py` from the government's October 2026 file. A new file comes out every three months, and updating it is a manual job.
- That list puts some wind farms at sea up to about 30 km from their real place, and it misses older hydro stations such as Sloy. The app says so. Do not fill the gaps from memory.
- Known and left for polish. With that layer on, the Highlands look crowded until you zoom in. Where a forecast mark covers a small mark, a tap opens the forecast.
- Ask also answers questions about the app, such as what can I ask, and says plainly that rain, waves and other kinds of power are not covered. The fixed sentences are in `backend/about.py`. They are used only when the question was not understood as a wind question, so they never replace a forecast answer.
- Still not understood, and fine to add later. Who made this, how often it updates, and how many wind farms there are.
- The ask-tester asked 267 more questions after that change. The wrong answers it found were fixed and checked by the main session. "Where did the forecast come from" and "can I ask about wind" still get odd answers.
