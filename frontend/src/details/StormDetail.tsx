import { Confidence } from "../components/Confidence";
import { PartProblem } from "../components/Notice";
import { QuietSea, StormSky } from "../components/pictures";
import type { Resource } from "../hooks/useResource";
import { clockTime, londonDate, metres, moment, speed, type Unit } from "../lib/format";
import { STORM_LEVEL } from "../lib/words";
import type { Storm, Storms } from "../types";

function when({ start, end, confidence }: Storm): string {
  const hours = confidence !== "hint";
  if (start === end)
    return hours ? `Around ${clockTime(start)} on ${moment(start, false)}` : moment(start, false);
  if (!hours) {
    const [a, b] = [moment(start, false), moment(end, false)];
    return a === b ? a : `${a} to ${b}`;
  }
  return londonDate(start) === londonDate(end)
    ? `${moment(start, false)}, from ${clockTime(start)} to ${clockTime(end)}`
    : `${moment(start, true)} to ${moment(end, true)}`;
}

export function StormDetail({ storms, unit }: { storms: Resource<Storms>; unit: Unit }) {
  if (!storms.data)
    return <PartProblem problem={storms.problem} busy={storms.loading} onRetry={storms.retry} />;
  const list = storms.data.storms;

  if (list.length === 0)
    return (
      <>
        <div className="overflow-hidden rounded-[28px]">
          <QuietSea className="h-52 w-full sm:h-64" />
        </div>
        <p className="mt-5 text-2xl font-bold tracking-tight">No storms in sight</p>
        <p className="mt-1 text-lg">
          We see no gales near any site in this forecast. The later days are only an early hint, so look again
          soon.
        </p>
        <Confidence level="hint" className="mt-3 text-soft" />
        <p className="mt-5 text-base text-soft">{storms.data.note}</p>
      </>
    );

  return (
    <>
      <p className="text-lg text-soft">Strong wind is possible near these sites. {storms.data.note}</p>
      <ul className="mt-4 grid gap-3">
        {list.map((s) => (
          <li key={s.site_id + s.start} className="flex gap-4 rounded-[24px] bg-mist p-4">
            <StormSky level={s.level} className="size-14 shrink-0 text-dusk" />
            <div className="min-w-0">
              <h3 className="text-xl leading-tight font-bold">
                {STORM_LEVEL[s.level]} possible near {s.site_name}
              </h3>
              <p className="mt-1 text-lg leading-snug">{when(s)}</p>
              {s.peak_wind !== null && (
                <p className="text-lg leading-snug">
                  Strongest wind {speed(s.peak_wind, unit)}{" "}
                  <span className="text-base text-soft">({metres(s.peak_wind)})</span>
                </p>
              )}
              <p className="mt-1.5 flex flex-wrap gap-x-4 text-base text-soft">
                <span>
                  {s.agree} of {s.runs} recent forecasts agree
                </span>
                <Confidence level={s.confidence} />
              </p>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}
