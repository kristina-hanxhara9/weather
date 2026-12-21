import type { Confidence as Level } from "../types";
import { CONFIDENCE } from "../lib/words";

const FILLED: Record<Level, number> = { good: 3, rough: 2, hint: 1 };

/** Three small dots, like signal bars. */
export function SureDots({ level }: { level: Level }) {
  return (
    <svg viewBox="0 0 34 10" width="29" height="8.5" aria-hidden="true" className="shrink-0">
      {[0, 1, 2].map((i) => (
        <circle
          key={i}
          cx={5 + i * 12}
          cy="5"
          r="3.9"
          fill={i < FILLED[level] ? "currentColor" : "none"}
          stroke="currentColor"
          strokeWidth="1.6"
        />
      ))}
    </svg>
  );
}

/** Goes next to every answer, so nobody takes a forecast as a promise. */
export function Confidence({ level, className = "" }: { level: Level; className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2 font-medium whitespace-nowrap ${className}`}>
      <SureDots level={level} />
      {CONFIDENCE[level]}
    </span>
  );
}
