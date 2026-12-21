import { windSpeed, type Unit } from "../lib/format";
import { CONFIDENCE, NO_DAY, statusWords } from "../lib/words";
import type { Site } from "../types";
import { GaleMark, StatusMark } from "./icons";

interface Props {
  sites: Site[];
  date: string;
  unit: Unit;
  /** The limit these answers were made with, in m/s. */
  limit: number;
  galeIds: string[];
  onSite: (id: string) => void;
  columns?: string;
}

/** Everything on the map, as plain rows. */
export function SiteList({ sites, date, unit, limit, galeIds, onSite, columns = "" }: Props) {
  return (
    <ul className={`grid gap-2 ${columns}`}>
      {sites.map((site) => {
        const day = site.days.find((d) => d.date === date);
        return (
          <li key={site.id}>
            <button
              type="button"
              aria-haspopup="dialog"
              onClick={() => onSite(site.id)}
              className="flex h-full min-h-16 w-full items-center gap-3 rounded-2xl bg-white/75 px-3.5 py-2 text-left hover:bg-white"
            >
              <span className={day?.confidence === "hint" ? "opacity-60" : ""}>
                <StatusMark status={day?.status} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex items-center gap-1.5 text-lg leading-tight font-semibold">
                  {site.name}
                  {galeIds.includes(site.id) && (
                    <>
                      <GaleMark size={18} />
                      <span className="sr-only">Gale or stronger possible</span>
                    </>
                  )}
                </span>
                <span className="block text-base leading-snug text-soft">
                  {day ? statusWords(day.status, day.confidence) : NO_DAY}
                </span>
              </span>
              <span className="shrink-0 text-right">
                {day &&
                  (day.wind !== null ? (
                    <span className="text-lg font-semibold">{windSpeed(day.wind, limit, unit)}</span>
                  ) : (
                    <span className="text-base text-soft">{CONFIDENCE.hint}</span>
                  ))}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
