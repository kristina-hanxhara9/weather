import { Confidence } from "../components/Confidence";
import { PartProblem } from "../components/Notice";
import { StillWater } from "../components/pictures";
import type { Resource } from "../hooks/useResource";
import { gigawatts, moment } from "../lib/format";
import type { Calm, CalmSpell } from "../types";

function when({ start, end, reaches_forecast_end, confidence }: CalmSpell): string {
  const hours = confidence !== "hint";
  if (reaches_forecast_end) return `From ${moment(start, hours)}`;
  // A spell that ends at 00:00 does not reach into that date.
  const lastMoment = hours ? end : new Date(new Date(end).getTime() - 1).toISOString();
  const [a, b] = [moment(start, hours), moment(lastMoment, hours)];
  return a === b ? a : `From ${a} to ${b}`;
}

export function CalmDetail({ calm }: { calm: Resource<Calm> }) {
  if (!calm.data) return <PartProblem problem={calm.problem} busy={calm.loading} onRetry={calm.retry} />;
  const { spells } = calm.data;
  return (
    <>
      <p className="text-lg text-soft">
        A calm spell is a day or more with low wind power across the UK. When it is cold too, homes need more
        heat just as the wind drops.
      </p>
      {spells.length === 0 ? (
        <div className="mt-5 flex items-center gap-5 rounded-[28px] bg-mist p-6">
          <StillWater kind={null} className="size-24 shrink-0" />
          <div>
            <p className="text-2xl font-bold tracking-tight">No calm spell in sight</p>
            <p className="mt-1 text-lg">The wind looks set to keep blowing.</p>
            <Confidence level="hint" className="mt-2 text-soft" />
          </div>
        </div>
      ) : (
        <ul className="mt-4 grid gap-3">
          {spells.map((s) => (
            <li key={s.start} className="flex gap-4 rounded-[24px] bg-mist p-4">
              <StillWater kind={s.kind} className="size-16 shrink-0" />
              <div className="min-w-0">
                <h3 className="text-xl leading-tight font-bold">
                  {s.kind === "cold_calm" ? "Possible cold and calm spell" : "Possible calm spell"}
                </h3>
                <p className="mt-1 text-lg leading-snug">{when(s)}</p>
                {s.reaches_forecast_end && (
                  <p className="text-lg leading-snug">It may last longer than we can see.</p>
                )}
                {s.hours !== null && !s.reaches_forecast_end && (
                  <p className="text-lg leading-snug">About {s.hours} hours</p>
                )}
                {s.lowest_gw !== null && (
                  <p className="text-lg leading-snug">Lowest wind power {gigawatts(s.lowest_gw, false)}</p>
                )}
                {s.avg_temp_c !== null && (
                  <p className="text-lg leading-snug">Average temperature {Math.round(s.avg_temp_c)}°C</p>
                )}
                <Confidence level={s.confidence} className="mt-1.5 text-soft" />
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
