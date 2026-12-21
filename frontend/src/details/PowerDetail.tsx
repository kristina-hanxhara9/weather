import { Confidence } from "../components/Confidence";
import { PartProblem } from "../components/Notice";
import { PowerBar } from "../components/PowerBar";
import type { Resource } from "../hooks/useResource";
import { gigawatts, longDay, nearName } from "../lib/format";
import { POWER_LEVEL } from "../lib/words";
import type { Power } from "../types";

export function PowerDetail({ power, date }: { power: Resource<Power>; date: string }) {
  if (!power.data) return <PartProblem problem={power.problem} busy={power.loading} onRetry={power.retry} />;
  return (
    <>
      <p className="text-lg text-soft">
        How much wind power the UK may make each day. GW is short for gigawatts, a measure of power.
      </p>
      <ol className="mt-4 grid gap-1">
        {power.data.days.map((d) => {
          const near = nearName(d.date);
          return (
            <li
              key={d.date}
              aria-current={d.date === date ? "date" : undefined}
              className={`rounded-2xl px-3.5 py-3 ${d.date === date ? "bg-mist" : ""}`}
            >
              <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                <p className="text-lg font-semibold">
                  {longDay(d.date)}
                  {near && <span className="ml-1.5 text-base font-medium text-soft">{near}</span>}
                </p>
                <p className="text-lg font-semibold">
                  {POWER_LEVEL[d.level]}
                  {d.gw !== null && <span className="ml-2 font-medium">{gigawatts(d.gw, d.at_top)}</span>}
                </p>
              </div>
              <div className="my-1.5">
                <PowerBar level={d.level} gw={d.gw} confidence={d.confidence} />
              </div>
              <Confidence level={d.confidence} className="text-base text-soft" />
            </li>
          );
        })}
      </ol>
      <div className="mt-4 grid gap-2 text-base text-soft">
        <p>Each day is an average. The first day may only cover part of the day.</p>
        <p>
          On an Early hint day we only say low, medium or high. The striped part of the bar shows where that
          sits.
        </p>
      </div>
    </>
  );
}
