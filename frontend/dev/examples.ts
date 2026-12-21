/**
 * Answers /api from the files in data/api-examples, so the screens can be built with no backend.
 * This runs only inside `npm run dev:examples`. Nothing here reaches the built app.
 *
 * Pick what to see in the page address.
 *   /?example=stormy     the stormy set
 *   /?example=stale      a forecast from yesterday
 *   /?example=none       no forecast at all, 503
 *   /?example=offline    the app cannot be reached
 *   /?example=slow       every answer takes 3 seconds
 *   /?fail=storms,calm   those routes fail and the rest work
 */
import { readFile } from "node:fs/promises";
import type { ServerResponse } from "node:http";
import type { Plugin } from "vite";

const folder = new URL("../../data/api-examples/", import.meta.url);

type Json = Record<string, any>;
const load = async (name: string): Promise<Json> =>
  JSON.parse(await readFile(new URL(`${name}.json`, folder), "utf8"));

function send(res: ServerResponse, status: number, body: Json) {
  res.statusCode = status;
  res.setHeader("content-type", "application/json");
  res.end(JSON.stringify(body));
}

const statusFor = (wind: number, limit: number) =>
  wind <= limit ? "calm" : wind <= limit + 4 ? "check" : "windy";

/** The files are made for a limit of 8. For another limit we redo the days that still have a number. */
function useLimit(site: Json, limit: number) {
  if (limit === 8) return;
  for (const day of site.days) if (day.wind !== null) day.status = statusFor(day.wind, limit);
}

function countAgain(overview: Json, sites: Json[], limit: number) {
  overview.limit = limit;
  if (limit === 8) return;
  for (const day of overview.days) {
    const states = sites.map((s) => s.days.find((d: Json) => d.date === day.date)?.status);
    if (day.confidence === "hint" || states.includes(undefined)) continue;
    const count = (word: string) => states.filter((s) => s === word).length;
    Object.assign(day.work, { calm: count("calm"), check: count("check"), windy: count("windy") });
    const calm = day.work.calm;
    if (day.work.over) continue;
    day.work.headline =
      calm === 0
        ? "No site looks calm"
        : calm === 1
          ? `1 of ${states.length} sites looks calm`
          : `${calm} of ${states.length} sites look calm`;
  }
}

export function examples(): Plugin {
  return {
    name: "api-examples",
    configureServer(server) {
      server.httpServer?.once("listening", () => {
        setTimeout(() => {
          console.log("\n  Example answers are on. No backend is needed.");
          console.log("  Add one of these to the address");
          for (const s of ["stormy", "stale", "none", "offline", "slow"]) console.log(`    ?example=${s}`);
          console.log("    ?fail=overview,power,sites,storms,calm  (any of them)\n");
        }, 200);
      });

      server.middlewares.use(async (req, res, next) => {
        const url = new URL(req.url ?? "/", "http://localhost");
        if (!url.pathname.startsWith("/api/")) return next();

        const page = new URL(req.headers.referer ?? "/", "http://localhost").searchParams;
        const example = page.get("example");
        const [route = "", id] = url.pathname.slice("/api/".length).split("/");
        const stormy = example === "stormy" ? "-stormy" : "";

        if (example === "slow") await new Promise((done) => setTimeout(done, 3000));
        if (example === "offline" || page.get("fail")?.split(",").includes(route)) return res.destroy();
        if (example === "none") return send(res, 503, { detail: "We have no forecast right now." });

        const limit = Number(url.searchParams.get("limit") ?? 8);
        if (!(limit >= 3 && limit <= 15))
          return send(res, 422, { detail: "The limit must be from 3 to 15." });

        const sites = await load("sites");
        for (const site of sites.sites) useLimit(site, limit);
        sites.limit = limit;

        if (route === "overview") {
          const overview = await load(`overview${stormy}`);
          countAgain(overview, sites.sites, limit);
          if (example === "stale") {
            overview.stale = true;
            overview.built = new Date(Date.now() - 24 * 3600 * 1000).toISOString().slice(0, 19) + "Z";
          }
          return send(res, 200, overview);
        }
        if (route === "sites" && id) {
          if (id === "hornsea") {
            const hornsea = await load("site-hornsea");
            useLimit(hornsea, limit);
            return send(res, 200, { ...hornsea, limit });
          }
          const site = sites.sites.find((s: Json) => s.id === id);
          if (!site) return send(res, 404, { detail: "We do not know that site." });
          // Only Hornsea has an example with the steps in it. The others come without them.
          const days = site.days.map((d: Json) => ({ ...d, steps: [] }));
          return send(res, 200, { run: sites.run, limit, note: sites.note, ...site, days });
        }
        if (route === "sites") return send(res, 200, sites);
        if (route === "storms" || route === "calm") return send(res, 200, await load(route + stormy));
        if (route === "power" && stormy) {
          // There is no stormy power file. The overview holds the same daily numbers.
          const { run, days } = await load("overview-stormy");
          return send(res, 200, {
            run,
            days: days.map(({ date, weekday, confidence, power }: Json) => ({
              date,
              weekday,
              level: power.level,
              gw: power.gw,
              at_top: power.at_top,
              steps_used: 4,
              confidence,
            })),
          });
        }
        if (route === "power" || route === "health") return send(res, 200, await load(route));
        return send(res, 404, { detail: "Not found" });
      });
    },
  };
}
