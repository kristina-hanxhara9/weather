import { Confidence } from "../components/Confidence";
import type { Day } from "../components/DaySlider";
import { DayStepper } from "../components/DayStepper";
import { GaleMark, StatusMark } from "../components/icons";
import { useResource } from "../hooks/useResource";
import { clockTime, longDay, metres, speed, windSpeed, type Unit } from "../lib/format";
import { AREA_NOTE, DAY_OVER, LIMIT_NOTE, NO_DAY, statusWords } from "../lib/words";
import type { Site, SiteDetail } from "../types";

interface Props {
  site: Site;
  note: string;
  days: Day[];
  index: number;
  onIndex: (index: number) => void;
  /** The limit these answers were made with, in m/s. */
  limit: number;
  unit: Unit;
  gale: boolean;
  /** True when the chosen day is today and its working hours have passed. */
  over: boolean;
  onChangeLimit: () => void;
}

export function SiteView({
  site,
  note,
  days,
  index,
  onIndex,
  limit,
  unit,
  gale,
  over,
  onChangeLimit,
}: Props) {
  const detail = useResource<SiteDetail>(`/api/sites/${encodeURIComponent(site.id)}?limit=${limit}`);
  const date = days[index]!.date;
  const day = site.days.find((d) => d.date === date);
  const steps = detail.data?.days.find((d) => d.date === date)?.steps ?? [];
  const known = steps.filter((s) => s.wind !== null);

  return (
    <>
      <p className="mb-3 text-lg text-soft">
        {site.kind === "offshore" ? "Wind farm at sea" : "Wind farm on land"}
      </p>
      <DayStepper days={days} index={index} onIndex={onIndex} />

      <div className="mt-5 flex items-center gap-4">
        <span className={day?.confidence === "hint" ? "opacity-60" : ""}>
          <StatusMark status={day?.status} size={64} />
        </span>
        <div aria-live="polite">
          <p className="text-[1.7rem] leading-tight font-bold tracking-tight">
            {day ? statusWords(day.status, day.confidence) : NO_DAY}
          </p>
          {day && (
            <p className="text-lg text-soft">
              {day.wind !== null
                ? `Wind ${windSpeed(day.wind, limit, unit)} (${metres(day.wind)}) in working hours`
                : "Too far ahead for a wind speed"}
            </p>
          )}
        </div>
      </div>
      {over && <p className="mt-3 text-lg font-semibold">{DAY_OVER}</p>}
      {gale && (
        <p className="mt-3 flex items-center gap-2 text-lg font-semibold">
          <GaleMark size={24} /> Gale or stronger possible near here
        </p>
      )}

      {known.length > 0 && (
        <dl className="mt-5 grid grid-cols-2 gap-2 sm:grid-cols-4">
          {known.map((s) => (
            <div key={s.time} className="rounded-2xl bg-mist px-4 py-3">
              <dt className="text-base text-soft first-letter:uppercase">{clockTime(s.time)}</dt>
              <dd className="text-xl leading-tight font-bold">
                {speed(s.wind!, unit)}
                <span className="block text-base font-medium text-soft">{metres(s.wind!)}</span>
              </dd>
            </div>
          ))}
        </dl>
      )}
      {!detail.data && detail.problem && (
        <p className="mt-4 text-base text-soft">
          We could not load the wind through the day.{" "}
          <button type="button" className="link min-h-11 font-semibold" onClick={detail.retry}>
            Try again
          </button>
        </p>
      )}

      <div className="mt-5 rounded-2xl border-2 border-mist px-4 py-3 text-base">
        <p>
          <span className="font-semibold">
            The limit is {speed(limit, unit)} ({limit} metres per second, or m/s).
          </span>{" "}
          {LIMIT_NOTE}
        </p>
        <button type="button" className="link min-h-11 font-semibold" onClick={onChangeLimit}>
          Change the limit
        </button>
        <p>{note}</p>
      </div>

      <h3 className="mt-7 mb-2 text-xl font-bold">All {site.days.length} days</h3>
      <ol className="grid gap-1">
        {site.days.map((d) => (
          <li
            key={d.date}
            aria-current={d.date === date ? "date" : undefined}
            className={`flex items-center gap-3 rounded-2xl px-3 py-2 ${d.date === date ? "bg-mist" : ""}`}
          >
            <span className={d.confidence === "hint" ? "opacity-60" : ""}>
              <StatusMark status={d.status} size={32} />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-lg leading-tight font-semibold">{longDay(d.date)}</p>
              <p className="flex flex-wrap gap-x-3 text-base text-soft">
                {statusWords(d.status, d.confidence)}
                <Confidence level={d.confidence} />
              </p>
            </div>
            {d.wind !== null && (
              <p className="shrink-0 text-right text-lg leading-tight font-semibold">
                {windSpeed(d.wind, limit, unit)}
                <span className="block text-base font-medium text-soft">{metres(d.wind)}</span>
              </p>
            )}
          </li>
        ))}
      </ol>
      <p className="mt-4 text-base text-soft">{AREA_NOTE}</p>
    </>
  );
}
