import type { CSSProperties } from "react";
import type { CalmKind, PowerLevel, StormLevel } from "../types";

/** Small drawings for the cards. They are decoration, the words next to them say the same thing. */
const box = {
  viewBox: "0 0 80 80",
  "aria-hidden": true,
  fill: "none",
  strokeLinecap: "round",
  strokeLinejoin: "round",
} as const;

const TURN: Record<PowerLevel, string> = { low: "14s", medium: "7s", high: "3.2s" };

export function Turbine({ level, className }: { level: PowerLevel; className?: string }) {
  const blade = "M40 31c-3.2-5-4-14 .4-25 3.4 9 3.3 19-.4 25Z";
  return (
    <svg {...box} className={className}>
      <path d="M38.2 34h3.6l2.2 41h-8z" fill="#fff" stroke="var(--color-ink)" strokeWidth="2" />
      <path d="M14 75h52" stroke="var(--color-ink)" strokeWidth="2.4" />
      <g className="spin" style={{ transformOrigin: "40px 31px", "--turn": TURN[level] } as CSSProperties}>
        {[0, 120, 240].map((turn) => (
          <path
            key={turn}
            d={blade}
            transform={`rotate(${turn} 40 31)`}
            fill="#fff"
            stroke="var(--color-ink)"
            strokeWidth="2"
          />
        ))}
      </g>
      <circle cx="40" cy="31" r="3.6" fill="var(--color-sun)" stroke="var(--color-ink)" strokeWidth="2" />
    </svg>
  );
}

export function HardHat({ className }: { className?: string }) {
  return (
    <svg {...box} className={className} stroke="var(--color-ink)" strokeWidth="2.2">
      <path d="M15 53c0-17 10-28 25-28s25 11 25 28Z" fill="var(--color-sun)" />
      <path d="M33 26.5c-3 8-3.5 16-3 23M47 26.5c3 8 3.5 16 3 23" />
      <path d="M33.5 27c0-5 13-5 13 0" fill="#fff" />
      <path d="M9 53h62c0 5-4 8-9 8H18c-5 0-9-3-9-8Z" fill="#fff" />
    </svg>
  );
}

const Cloud = ({ fill }: { fill: string }) => (
  <path
    d="M22 52a11.5 11.5 0 0 1 .8-23A16.5 16.5 0 0 1 54 27.5 12.5 12.5 0 0 1 57 52Z"
    fill={fill}
    stroke="var(--color-ink)"
    strokeWidth="2.2"
  />
);

export function StormSky({ level, className }: { level: StormLevel | null; className?: string }) {
  if (!level)
    return (
      <svg {...box} className={className} stroke="var(--color-ink)" strokeWidth="2.2">
        <circle cx="42" cy="33" r="14" fill="var(--color-sun)" />
        <path d="M42 10v-5M58.3 16.7l3.5-3.5M65 33h5M25.7 16.7l-3.5-3.5M19 33h-5M58.3 49.3l2.5 2.5" />
        <path d="M17 66a8 8 0 0 1 1-16 11 11 0 0 1 20.5-1.5A9 9 0 0 1 40 66Z" fill="#fff" />
      </svg>
    );
  const lines =
    level === "storm"
      ? "M12 60h44a4.5 4.5 0 1 1-4 6.5M24 67h14M20 74h26"
      : "M14 60h42a4.5 4.5 0 1 1-4 6.5M24 67h14";
  return (
    <svg {...box} className={className}>
      <Cloud fill={level === "gale" ? "#cdd7e6" : "#93a3c0"} />
      <path d={lines} stroke="currentColor" strokeWidth="2.6" />
    </svg>
  );
}

export function StillWater({ kind, className }: { kind: CalmKind | null; className?: string }) {
  if (!kind)
    return (
      <svg {...box} className={className} stroke="var(--color-breeze)" strokeWidth="3">
        <path d="M12 32h36a8 8 0 1 0-7.6-10.5" stroke="var(--color-ink)" />
        <path d="M12 43h48a8 8 0 1 1-7.6 10.5" />
        <path d="M20 54h18" />
      </svg>
    );
  return (
    <svg {...box} className={className} stroke="var(--color-ink)" strokeWidth="2.2">
      <path d="M22 50a18 18 0 0 1 36 0Z" fill={kind === "cold_calm" ? "#d6eaf5" : "var(--color-sun)"} />
      <path d="M8 50h64M20 59h40M31 68h18" stroke="var(--color-breeze)" strokeWidth="3" />
      {kind === "cold_calm" && <path d="M62 10v16M55 14l14 8M69 14l-14 8" />}
    </svg>
  );
}

/** The quiet sea shown when there are no storms at all. */
export function QuietSea({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 600 260"
      preserveAspectRatio="xMidYMax slice"
      aria-hidden="true"
      className={className}
      fill="none"
    >
      <defs>
        <linearGradient id="quiet-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#a9ddeb" />
          <stop offset="1" stopColor="#fdeecb" />
        </linearGradient>
      </defs>
      <path d="M0 0h600v260H0z" fill="url(#quiet-sky)" />
      <circle cx="410" cy="172" r="58" fill="#fff" opacity=".45" />
      <circle cx="410" cy="172" r="40" fill="var(--color-sun)" />
      <g fill="#fff" opacity=".9">
        <path d="M88 84a19 19 0 0 1 2-38 28 28 0 0 1 53-3 21 21 0 0 1 4 41Z" />
        <path d="M478 62a12 12 0 0 1 1-24 18 18 0 0 1 34-2 13 13 0 0 1 3 26Z" opacity=".75" />
      </g>
      <g stroke="var(--color-ink)" strokeWidth="2.6" strokeLinecap="round">
        <path d="M296 70c5-7 11-7 15 0 4-7 10-7 15 0M338 92c3.5-5 8-5 11 0 3-5 7.5-5 11 0" />
      </g>
      {[
        [150, 1],
        [212, 0.74],
        [262, 0.56],
      ].map(([x, s]) => (
        <g
          key={x}
          transform={`translate(${x} 190) scale(${s})`}
          fill="#fff"
          stroke="#7fb4c4"
          strokeWidth="1.5"
        >
          <path d="M-2-92h4L4 0h-8z" />
          {[20, 140, 260].map((turn) => (
            <path key={turn} d="M0-92c-4-8-4-26 .5-44 4 16 4 36-.5 44Z" transform={`rotate(${turn} 0 -92)`} />
          ))}
        </g>
      ))}
      <path d="M0 188h600v72H0z" fill="#6fbfd3" />
      <g stroke="#fff" strokeWidth="3" strokeLinecap="round" opacity=".7">
        <path d="M372 200h78M392 212h42M60 214h70M212 232h96M470 236h72M20 246h50" />
      </g>
    </svg>
  );
}
