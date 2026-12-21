import type { ReactNode } from "react";
import { staleText, weekdayOf } from "../lib/format";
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
    const text =
      i < levels.length - 1
        ? `${CONFIDENCE[level]} until ${weekdayOf(last.date)}`
        : i === 0
          ? CONFIDENCE[level]
          : `${CONFIDENCE[level]} after that`;
    return { level, text };
  });
}

export function BigText({ children }: { children: ReactNode }) {
  return (
    <h1 className="max-w-[15ch] text-[clamp(2.6rem,1.4rem+5vw,4.9rem)] lg:text-[clamp(3.4rem,min(5.4vw,9.4vh),5rem)] leading-[0.98] font-bold tracking-[-0.03em] text-balance">
      {children}
    </h1>
  );
}

export function Hero({ overview }: { overview: Overview }) {
  return (
    <div>
      {overview.stale && (
        <p className="mb-3 inline-block rounded-full bg-white/70 px-4 py-1.5 text-base font-medium">
          {staleText(overview.built)}
        </p>
      )}
      <BigText>{overview.sentence}</BigText>
      <p className="sr-only">How sure we are</p>
      <ul className="mt-3 flex flex-wrap gap-x-5 text-[0.95rem] sm:text-base lg:gap-x-4 xl:gap-x-5 font-medium">
        {weekLabels(overview.days).map(({ level, text }) => (
          <li key={level} className="flex items-center gap-2">
            <SureDots level={level} />
            {text}
          </li>
        ))}
      </ul>
      {/* Phase 4 puts the ask box and its three example questions here. */}
    </div>
  );
}
