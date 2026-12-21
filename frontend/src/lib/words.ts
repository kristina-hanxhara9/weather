import type { Confidence, PowerLevel, SiteStatus, StormLevel } from "../types";

export const CONFIDENCE: Record<Confidence, string> = {
  good: "Good guide",
  rough: "Rough idea",
  hint: "Early hint",
};

export const POWER_LEVEL: Record<PowerLevel, string> = { low: "Low", medium: "Medium", high: "High" };

export const STORM_LEVEL: Record<StormLevel, string> = {
  gale: "Gale",
  strong_gale: "Strong gale",
  storm: "Storm",
};

export const STATUS: Record<SiteStatus, string> = {
  calm: "Looks calm",
  check: "Check first",
  windy: "Too windy",
};

const STATUS_HINT: Record<SiteStatus, string> = {
  calm: "May be calm",
  check: "Check first",
  windy: "May be too windy",
};

export const statusWords = (status: SiteStatus, confidence: Confidence) =>
  confidence === "hint" ? STATUS_HINT[status] : STATUS[status];

export const NO_DAY = "We have no forecast for that day yet";
export const TOO_FAR = "Too far ahead for a number";
export const DAY_OVER = "Working hours are over for today. This is what the forecast showed.";
export const LIMIT_NOTE = "These limits are example values. They are not an industry rule.";
export const AREA_NOTE = "Each reading covers a wide area, not one turbine.";
