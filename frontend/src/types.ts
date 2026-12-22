/** The shapes of every answer from the backend. They match data/api-examples/README.md. */

/** How sure we are. Shown as Good guide, Rough idea and Early hint. */
export type Confidence = "good" | "rough" | "hint";
export type PowerLevel = "low" | "medium" | "high";
export type SiteStatus = "calm" | "check" | "windy";
export type StormLevel = "gale" | "strong_gale" | "storm";
export type CalmKind = "calm" | "cold_calm";

/** Wind is always in m/s. Exact numbers are null on an Early hint day. */
export interface OverviewDay {
  date: string;
  weekday: string;
  confidence: Confidence;
  power: { headline: string; level: PowerLevel; gw: number | null; at_top: boolean };
  work: {
    headline: string;
    over: boolean;
    calm: number | null;
    check: number | null;
    windy: number | null;
  };
  storms: { headline: string; level: StormLevel | null; site_ids: string[] };
  calm: { headline: string; kind: CalmKind | null };
}

export interface Overview {
  run: string;
  built: string;
  stale: boolean;
  sentence: string;
  limit: number;
  work_note: string;
  days: OverviewDay[];
}

export interface PowerDay {
  date: string;
  weekday: string;
  level: PowerLevel;
  gw: number | null;
  at_top: boolean;
  steps_used: number;
  confidence: Confidence;
}

export interface Power {
  run: string;
  days: PowerDay[];
}

export interface SiteDay {
  date: string;
  weekday: string;
  status: SiteStatus;
  wind: number | null;
  confidence: Confidence;
}

export interface Site {
  id: string;
  name: string;
  kind: "offshore" | "onshore";
  lat: number;
  lon: number;
  days: SiteDay[];
}

export interface Sites {
  run: string;
  limit: number;
  note: string;
  sites: Site[];
}

export interface SiteDetail extends Omit<Site, "days"> {
  run: string;
  limit: number;
  note: string;
  days: (SiteDay & { steps: { time: string; wind: number | null }[] })[];
}

export interface Storm {
  site_id: string;
  site_name: string;
  level: StormLevel;
  start: string;
  end: string;
  peak_time: string;
  peak_wind: number | null;
  agree: number;
  runs: number;
  confidence: Confidence;
}

export interface Storms {
  run: string;
  note: string;
  storms: Storm[];
}

export interface CalmSpell {
  kind: CalmKind;
  start: string;
  end: string;
  hours: number | null;
  reaches_forecast_end: boolean;
  lowest_gw: number | null;
  avg_temp_c: number | null;
  confidence: Confidence;
}

export interface Calm {
  run: string;
  spells: CalmSpell[];
}

/** POST /api/ask. The limit is in m/s. */
export interface Question {
  question: string;
  limit: number;
  unit: "mph" | "kmh";
}

export interface Answer {
  understood: boolean;
  topic: "power" | "work" | "storms" | "calm" | null;
  /** Filled only for one listed site. */
  place: { id: string; name: string } | null;
  /** The day the answer is about, or the day a spell starts. */
  date: string | null;
  answer: string;
  reason: string;
  /** The numbers behind the sentence, with wind in m/s. The sentence already holds them in the right unit. */
  values: Record<string, number>;
  confidence: Confidence | null;
  note: string | null;
  suggestions: string[];
}

/** One place in data/power-sites.json. It is a place only and has no forecast. */
export type PowerSiteKind = "onshore" | "offshore" | "hydro" | "pumped";

export interface PowerSite {
  name: string;
  kind: PowerSiteKind;
  lat: number;
  lon: number;
}

export interface PowerSites {
  /** The month of the government list, for example "October 2026". */
  published: string;
  sites: PowerSite[];
}
