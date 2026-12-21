import type { ReactNode } from "react";
import type { Day } from "../components/DaySlider";
import { DayStepper } from "../components/DayStepper";
import { PartProblem } from "../components/Notice";
import { SiteList } from "../components/SiteList";
import type { Resource } from "../hooks/useResource";
import type { Unit } from "../lib/format";
import { AREA_NOTE, DAY_OVER } from "../lib/words";
import type { OverviewDay, Sites } from "../types";
import { LimitSlider } from "./LimitSlider";

interface Props {
  sites: Resource<Sites>;
  /** The overview answer for the chosen day, when we have it. */
  today: OverviewDay | undefined;
  days: Day[];
  index: number;
  onIndex: (index: number) => void;
  limit: number;
  onLimit: (limit: number) => void;
  unit: Unit;
  workNote: string | undefined;
  /** A message, when the new limit did not get through. */
  limitProblem: ReactNode;
  onSite: (id: string) => void;
}

export function WorkDetail({
  sites,
  today,
  days,
  index,
  onIndex,
  limit,
  onLimit,
  unit,
  workNote,
  limitProblem,
  onSite,
}: Props) {
  const note = sites.data?.note ?? workNote;
  return (
    <>
      <DayStepper days={days} index={index} onIndex={onIndex} />
      {today && (
        <p className="mt-4 text-2xl font-bold tracking-tight" aria-live="polite">
          {today.work.over ? DAY_OVER : today.work.headline}
        </p>
      )}
      {note && <p className="mt-1 text-lg">{note}</p>}
      <div className="mt-4">
        <LimitSlider limit={limit} onLimit={onLimit} unit={unit} />
      </div>
      {limitProblem}
      <div className="mt-4">
        {sites.data ? (
          <div className="-mx-1 rounded-3xl bg-mist p-1.5">
            <SiteList
              sites={sites.data.sites}
              date={days[index]!.date}
              unit={unit}
              limit={sites.data.limit}
              galeIds={today?.storms.site_ids ?? []}
              onSite={onSite}
            />
          </div>
        ) : (
          <PartProblem problem={sites.problem} busy={sites.loading} onRetry={sites.retry} />
        )}
      </div>
      <p className="mt-4 text-base text-soft">
        We look at the morning and the middle of the day, and show the stronger wind. {AREA_NOTE}
      </p>
    </>
  );
}
