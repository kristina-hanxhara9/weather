import { useRef, type CSSProperties, type PointerEvent } from "react";
import { dayNumber, longDay, nearName, shortDay } from "../lib/format";
import { CONFIDENCE } from "../lib/words";
import type { Confidence as Level } from "../types";
import { Confidence } from "./Confidence";

export interface Day {
  date: string;
  weekday: string;
  confidence: Level;
}

interface Props {
  days: Day[];
  index: number;
  onIndex: (index: number) => void;
}

/** Neighbouring days that share a label, for example three days of Good guide. */
function groups(days: Day[]) {
  const out: { confidence: Level; length: number }[] = [];
  for (const { confidence } of days) {
    const last = out.at(-1);
    if (last?.confidence === confidence) last.length++;
    else out.push({ confidence, length: 1 });
  }
  return out;
}

export function DaySlider({ days, index, onIndex }: Props) {
  const day = days[index]!;
  const near = nearName(day.date);
  const dragging = useRef(false);

  // Some phones only move a slider when you grab its thumb. This lets a tap or a drag start on any day.
  const pick = (e: PointerEvent<HTMLInputElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const next = Math.floor(((e.clientX - box.left) / box.width) * days.length);
    onIndex(Math.max(0, Math.min(days.length - 1, next)));
  };

  return (
    <section
      aria-label="Choose a day"
      data-day-bar
      className="sticky top-0 bottom-0 z-20 -mx-4 bg-white px-3 pt-2 pb-[max(0.4rem,env(safe-area-inset-bottom))] shadow-[0_0_24px_rgb(15_49_66/0.14)] sm:-mx-8 sm:px-8 sm:pt-3 sm:pb-[max(0.6rem,env(safe-area-inset-bottom))] lg:static lg:mx-0 lg:rounded-[28px] lg:p-5 lg:shadow-none"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 px-1 lg:px-0">
        <h2 className="text-[1.1rem] leading-6 font-bold tracking-tight sm:text-2xl">
          {longDay(day.date)}
          {near && <span className="ml-2 hidden text-base font-medium text-soft sm:inline">{near}</span>}
        </h2>
        <Confidence level={day.confidence} className="text-[0.95rem] leading-6 sm:text-base" />
      </div>

      <div className="relative mt-1 @container sm:mt-1.5" style={{ "--days": days.length } as CSSProperties}>
        <input
          type="range"
          className="days peer z-10 rounded-[14px]"
          min={0}
          max={days.length - 1}
          step={1}
          value={index}
          aria-label="Day"
          aria-valuetext={`${longDay(day.date)}, ${CONFIDENCE[day.confidence]}`}
          onChange={(e) => onIndex(Number(e.target.value))}
          onPointerDown={(e) => {
            dragging.current = true;
            if (e.pointerType === "mouse") pick(e);
          }}
          onPointerMove={(e) => dragging.current && pick(e)}
          onPointerUp={(e) => {
            if (dragging.current) pick(e);
            dragging.current = false;
          }}
          onPointerCancel={() => (dragging.current = false)}
        />
        <div className="relative flex h-11 sm:h-14" aria-hidden="true">
          <span
            className="glide absolute inset-y-0 left-0 rounded-[14px] bg-ink"
            style={{ width: `${100 / days.length}%`, transform: `translateX(${index * 100}%)` }}
          />
          {days.map((d, i) => (
            <span
              key={d.date}
              className={`relative flex flex-1 flex-col items-center justify-center leading-tight ${
                i === index ? "text-white" : d.confidence === "hint" ? "text-[#567280]" : "text-ink"
              }`}
            >
              <span className="text-[0.74rem] font-medium sm:text-[0.95rem]">
                {nearName(d.date) === "Today" ? "Today" : shortDay(d.date)}
              </span>
              <span className={`text-lg ${d.confidence === "hint" ? "font-medium" : "font-bold"}`}>
                {dayNumber(d.date)}
              </span>
            </span>
          ))}
        </div>
      </div>

      <div
        className="mt-0.5 flex gap-1 text-[0.72rem] leading-none sm:mt-1 sm:text-[0.85rem] sm:leading-tight text-soft"
        aria-hidden="true"
      >
        {groups(days).map((g, i) => (
          <span key={i} className="min-w-0 pt-0.5 text-center sm:pt-1" style={{ flex: `${g.length} 1 0` }}>
            <span
              className={`mb-1 block h-1 rounded-full ${
                g.confidence === "good" ? "bg-breeze" : g.confidence === "rough" ? "bg-[#7fb9c9]" : "stripes"
              }`}
            />
            {CONFIDENCE[g.confidence]}
          </span>
        ))}
      </div>
    </section>
  );
}
