import type { Confidence, PowerLevel } from "../types";

/** The top of the bar in GW, and where Low, Medium and High begin and end. From the contract. */
const TOP = 18;
const BAND: Record<PowerLevel, [number, number]> = { low: [0, 5], medium: [5, 11], high: [11, TOP] };
const percent = (gw: number) => `${Math.min(100, (gw / TOP) * 100)}%`;

interface Props {
  level: PowerLevel;
  gw: number | null;
  confidence: Confidence;
  words?: boolean;
}

/** A filled bar when we have a number. A soft striped band when we only know Low, Medium or High. */
export function PowerBar({ level, gw, confidence, words = false }: Props) {
  const [from, to] = BAND[level];
  const exact = gw !== null && confidence !== "hint";
  return (
    <div aria-hidden="true">
      <div className="relative h-4 overflow-hidden rounded-full bg-[#d5e6ea]">
        {[5, 11].map((edge) => (
          <span key={edge} className="absolute inset-y-0 w-0.5 bg-white" style={{ left: percent(edge) }} />
        ))}
        {exact ? (
          <div
            className="glide absolute inset-y-0 left-0 rounded-full bg-breeze"
            style={{ width: percent(gw) }}
          />
        ) : (
          <div
            className="glide stripes absolute inset-y-0 rounded-full"
            style={{ left: percent(from), width: percent(to - from) }}
          />
        )}
      </div>
      {words && (
        <div className="relative mt-1.5 h-5 text-sm text-soft">
          {(["low", "medium", "high"] as const).map((name) => (
            <span
              key={name}
              className={`absolute -translate-x-1/2 capitalize ${name === level ? "font-bold text-ink" : ""}`}
              style={{ left: percent((BAND[name][0] + BAND[name][1]) / 2) }}
            >
              {name}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
