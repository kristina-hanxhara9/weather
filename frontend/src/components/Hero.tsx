import type { ReactNode } from "react";
import { shortDay, staleText, weekdayOf } from "../lib/format";
import { CONFIDENCE } from "../lib/words";
import type { Overview, OverviewDay } from "../types";
import { SureDots } from "./Confidence";

/** The sentence looks at today and the six days after it, so each part of the week gets its own label. */
const DAYS_IN_SENTENCE = 7;

function weekLabels(days: OverviewDay[]) {
  const week = days.slice(0, DAYS_IN_SENTENCE);
  const levels = (["good", "rough", "hint"] as const).filter((c) => week.some((d) => d.confidence === c));
  return levels.map((level, i) => {
    const last = week.findLast((d) => d.confidence === level)!;
    const until = i < levels.length - 1 ? last.date : undefined;
    return { level, until, after: !until && i > 0 };
  });
}

export function BigText({ children }: { children: ReactNode }) {
  return (
    <h1 className="max-w-[15ch] text-[clamp(2.4rem,1.4rem+5vw,4.9rem)] lg:text-[clamp(3.4rem,min(5.4vw,9.4vh),5rem)] leading-[0.98] font-bold tracking-[-0.03em] text-balance">
      {children}
    </h1>
  );
}

/** The children sit under the sentence. That is where the ask box goes. */
export function Hero({ overview, children }: { overview: Overview; children: ReactNode }) {
  return (
    <div>
      {overview.stale && (
        <p className="mb-3 inline-block rounded-full bg-white/70 px-4 py-1.5 text-base font-medium">
          {staleText(overview.built)}
        </p>
      )}
      <BigText>{overview.sentence}</BigText>
      <p className="sr-only">How sure we are</p>
      <ul className="-mr-3 mt-2 flex flex-wrap gap-x-3 text-[0.8rem] font-medium sm:mt-3 sm:mr-0 sm:gap-x-5 sm:text-base">
        {weekLabels(overview.days).map(({ level, until, after }) => (
          <li key={level} className="flex items-center gap-1.5 sm:gap-2">
            <SureDots level={level} />
            <span>
              {CONFIDENCE[level]}
              {until && (
                <>
                  {" until "}
                  <span aria-hidden="true">{shortDay(until)}</span>
                  <span className="sr-only">{weekdayOf(until)}</span>
                </>
              )}
              {after && " after that"}
            </span>
          </li>
        ))}
      </ul>
      {children}
    </div>
  );
}
