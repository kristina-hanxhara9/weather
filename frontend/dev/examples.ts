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
 *   /?fail=ask           the ask box fails and the rest works
 *
 * The ask box knows the questions in ask-questions.json and the ones we suggest on screen.
 * Any other question is not understood.
 */
import { readFile } from "node:fs/promises";
import type { IncomingMessage, ServerResponse } from "node:http";
import type { Plugin } from "vite";
import { speed, type Unit } from "../src/lib/format.ts";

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

const WORK_WORDS: Json = {
  calm: ["It looks calm at", ""],
  check: ["It looks breezy at", " Check first."],
  windy: ["It looks too windy at", ""],
};

/** The two sentences for one site on a day with a number, in the words of the contract. */
function workWords(name: string, wind: number, when: string, limit: number, unit: Unit) {
  const [start, end] = WORK_WORDS[statusFor(wind, limit)];
  const reach = speed(wind, unit);
  const about = wind > limit && reach === speed(limit, unit) ? "just over" : "about";
  return {
    answer: `${start} ${name} ${when}.${end}`,
    reason: `Wind is expected to reach ${about} ${reach}. Your limit is ${speed(limit, unit)}.`,
    values: { wind, limit },
  };
}

/** The answer files are made for 8 m/s and mph. This puts the same data into another limit and unit. */
function answerWith(answer: Json, sites: Json[], limit: number, unit: Unit) {
  const { place, date, values } = answer;
  const [, promise, when] =
    answer.answer.match(/^(We cannot promise that\. )?It looks .* (tomorrow|on \w+)\./) ?? [];
  if (place && when && values.wind !== undefined) {
    Object.assign(answer, workWords(place.name, values.wind, when, limit, unit));
    answer.answer = (promise ?? "") + answer.answer;
  } else if (values.wind !== undefined) {
    answer.reason = answer.reason
      .replace(/about \d+ mph/, `about ${speed(values.wind, unit)}`)
      .replace(/limit is \d+ mph/, `limit is ${speed(limit, unit)}`);
    if (values.limit !== undefined) answer.values = { ...values, limit };
  }
  if (values.calm !== undefined) {
    const calm = sites.filter((s) => s.days.find((d: Json) => d.date === date).status === "calm").length;
    const count = calm ? `${calm} of ${sites.length} sites` : "No site";
    answer.answer = `${count} ${calm > 1 ? "look" : "looks"} calm tomorrow.`;
    answer.values = { ...answer.values, calm };
  }
  // The screens keep a number and its unit together with a special space. The contract uses a plain one.
  answer.reason = answer.reason.replaceAll("\u00a0", " ");
  return answer;
}

/** A suggestion in one answer that asks the same as a question in the list. */
const SAME_QUESTION: Record<string, string> = {
  "which sites are calm tomorrow?": "where can we work tomorrow?",
};

const SITE_QUESTIONS = [
  "can we work at hornsea tomorrow?",
  "when can we work at hornsea?",
  "where can we work tomorrow?",
];

async function askExample(
  asked: string,
  limit: number,
  unit: Unit,
  stormy: boolean,
  sites: Json,
): Promise<Json> {
  const text = SAME_QUESTION[asked.toLowerCase()] ?? asked.toLowerCase();
  const list = (await load("ask-questions")) as Json[];
  const sample = stormy ? "sample-storm.json" : "sample.json";
  const same = list.filter((q) => q.question.toLowerCase() === text);
  const found = same.find((q) => q.sample === sample);
  if (found) return answerWith(await load(found.example), sites.sites, limit, unit);
  // An answer about the app itself has no topic. It is the same for every forecast.
  if (same[0]) {
    const answer = await load(same[0].example);
    if (answer.topic === null) return answer;
  }

  // Some of the questions to tap have no file of their own, so they come from the other examples.
  // The site examples do not cover the stormy days.
  if (stormy && SITE_QUESTIONS.includes(text))
    return {
      ...(await load("ask-too-far")),
      topic: "work",
      reason: "The stormy examples have no wind for the sites.",
      suggestions: ["Is a storm coming?"],
    };
  if (text === "can we work at hornsea tomorrow?") {
    const site = sites.sites.find((s: Json) => s.id === "hornsea");
    const { date, wind, confidence } = site.days[1];
    return {
      ...(await load("ask-work")),
      date,
      ...workWords(site.name, wind, "tomorrow", limit, unit),
      confidence,
      note: sites.note,
    };
  }
  if (stormy && text === "how much wind power will the uk make tomorrow?") {
    const { date, power, confidence } = (await load("overview-stormy")).days[1];
    return {
      ...(await load("ask-power")),
      date,
      answer: `Wind power looks ${power.level} tomorrow.`,
      reason: `The UK could make about ${power.gw} GW on average.`,
      values: { gw: power.gw },
      confidence,
    };
  }
  return load("ask-not-understood");
}

async function readBody(req: IncomingMessage): Promise<Json> {
  let text = "";
  for await (const chunk of req) text += chunk;
  try {
    return JSON.parse(text) ?? {};
  } catch {
    return {};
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
          console.log("    ?fail=overview,power,sites,storms,calm,ask  (any of them)\n");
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

        const body = route === "ask" ? await readBody(req) : {};
        const limit = Number(body.limit ?? url.searchParams.get("limit") ?? 8);
        if (!(limit >= 3 && limit <= 15))
          return send(res, 422, { detail: "Please choose a wind limit from 3 to 15 m/s." });

        const sites = await load("sites");
        for (const site of sites.sites) useLimit(site, limit);
        sites.limit = limit;

        if (route === "ask") {
          const question = String(body.question ?? "").trim();
          if (!question || question.length > 300)
            return send(res, 422, { detail: "Please ask a question of 1 to 300 characters." });
          const unit = body.unit === "kmh" ? "kmh" : "mph";
          return send(res, 200, await askExample(question, limit, unit, stormy !== "", sites));
        }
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
