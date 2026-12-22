import type { PowerSite, PowerSiteKind } from "../types";
import type { Point } from "./geo";

export const KIND_WORDS: Record<PowerSiteKind, string> = {
  onshore: "Wind farm on land",
  offshore: "Wind farm at sea",
  hydro: "Hydro",
  pumped: "Pumped hydro",
};

/** The order of the legend and the list. On the map the later ones are drawn on top. */
export const KINDS = Object.keys(KIND_WORDS) as PowerSiteKind[];

/**
 * One small mark for each kind, around the point 0,0. The map and the legend draw the same paths.
 * Every kind has its own shape, so colour is never the only signal. No kind is green, amber or red,
 * because those belong to the forecast. Each colour has more than 3:1 on the land and on every sky.
 */
export const KIND_MARKS: Record<PowerSiteKind, { path: string; color: string; hollow?: boolean }> = {
  onshore: { path: "M-3.3 0a3.3 3.3 0 1 0 6.6 0a3.3 3.3 0 1 0-6.6 0z", color: "#34505e" },
  offshore: { path: "M-3.7 0a3.7 3.7 0 1 0 7.4 0a3.7 3.7 0 1 0-7.4 0z", color: "#0b4fa0", hollow: true },
  hydro: { path: "M0-6C1.9-3.2 4.1-1 4.1 1.5a4.1 4.1 0 0 1-8.2 0C-4.1-1-1.9-3.2 0-6z", color: "#7a2fa0" },
  pumped: { path: "M0-5.8 5.8 4.4H-5.8z", color: "#a01360" },
};
export const HOLLOW_LINE = 2.2;

/** The closest point to a tap, or -1 when nothing is near enough. */
export function nearest(points: Point[], at: Point, reach: number, size: { width: number; height: number }) {
  let best = -1;
  let distance = reach;
  points.forEach((p, i) => {
    if (!within(p, size)) return;
    const d = Math.hypot(p.x - at.x, p.y - at.y);
    if (d > distance) return;
    best = i;
    distance = d;
  });
  return best;
}

export const within = (p: Point, { width, height }: { width: number; height: number }) =>
  p.x >= 0 && p.y >= 0 && p.x <= width && p.y <= height;

/** Lower case and no accents, so a search for "moray" or "gwynt y mor" finds its site. */
const plain = (text: string) =>
  text
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[\u2018\u2019]/g, "'")
    .toLowerCase();

/** Every word of the search has to be somewhere in the name. */
export function matcher(search: string): (site: PowerSite) => boolean {
  const words = plain(search).split(/\s+/).filter(Boolean);
  return (site) => {
    const name = plain(site.name);
    return words.every((word) => name.includes(word));
  };
}
