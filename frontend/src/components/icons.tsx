import type { ReactNode } from "react";
import type { SiteStatus } from "../types";

/** Each status has its own shape, picture and colour, so colour is never the only signal. */
const MARKS: Record<SiteStatus | "none", ReactNode> = {
  calm: (
    <>
      <circle cx="18" cy="18" r="15" fill="var(--color-calm)" />
      <path d="M10 19.5c2.7-3.6 5.3-3.6 8 0s5.3 3.6 8 0" stroke="#fff" />
    </>
  ),
  check: (
    <>
      <rect
        x="5.8"
        y="5.8"
        width="24.4"
        height="24.4"
        rx="6"
        transform="rotate(45 18 18)"
        fill="var(--color-check)"
      />
      <path d="M18 10.5v9M18 25.2v.1" stroke="var(--color-ink)" strokeWidth="3.4" />
    </>
  ),
  windy: (
    <>
      <rect x="3.5" y="3.5" width="29" height="29" rx="7" fill="var(--color-windy)" />
      <path d="M9 15.5h11.5a3.4 3.4 0 1 0-3.2-4.5M9 20.5h16a3.3 3.3 0 1 1-3.1 4.4" stroke="#fff" />
    </>
  ),
  none: (
    <>
      <circle
        cx="18"
        cy="18"
        r="13.5"
        fill="#fff"
        stroke="var(--color-soft)"
        strokeWidth="2"
        strokeDasharray="4 4"
      />
      <path d="M14.8 15.3a3.3 3.3 0 1 1 4.7 3c-1 .5-1.5 1.1-1.5 2.1M18 24.3v.1" stroke="var(--color-soft)" />
    </>
  ),
};

export function StatusMark({ status, size = 36 }: { status: SiteStatus | undefined; size?: number }) {
  return (
    <svg
      viewBox="0 0 36 36"
      width={size}
      height={size}
      aria-hidden="true"
      className="shrink-0"
      fill="none"
      strokeWidth="2.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {MARKS[status ?? "none"]}
    </svg>
  );
}

/** Marks a site where a gale is possible. */
export function GaleMark({ size = 20 }: { size?: number }) {
  return (
    <svg viewBox="0 0 20 20" width={size} height={size} aria-hidden="true" className="shrink-0" fill="none">
      <circle cx="10" cy="10" r="9" fill="var(--color-dusk)" stroke="#fff" strokeWidth="1.8" />
      <path
        d="M5.5 10.8 10 6.3l4.5 4.5M5.5 14.3 10 9.8l4.5 4.5"
        stroke="#fff"
        strokeWidth="1.9"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function Logo() {
  return (
    <svg
      viewBox="0 0 34 30"
      width="34"
      height="30"
      aria-hidden="true"
      fill="none"
      strokeWidth="3.4"
      strokeLinecap="round"
    >
      <path stroke="var(--color-ink)" d="M3 11.5h17a5 5 0 1 0-4.8-6.4" />
      <path stroke="#fff" d="M3 18.5h23.5a4.7 4.7 0 1 1-4.5 6.1" />
    </svg>
  );
}

const line = {
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2.4,
  strokeLinecap: "round",
  strokeLinejoin: "round",
} as const;
export const Icon = {
  close: (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" {...line}>
      <path d="m6 6 12 12M18 6 6 18" />
    </svg>
  ),
  back: (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" {...line}>
      <path d="m14.5 5-7 7 7 7" />
    </svg>
  ),
  next: (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" {...line}>
      <path d="m9.5 5 7 7-7 7" />
    </svg>
  ),
  plus: (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" {...line}>
      <path d="M12 5v14M5 12h14" />
    </svg>
  ),
  minus: (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" {...line}>
      <path d="M5 12h14" />
    </svg>
  ),
  pause: (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" {...line}>
      <path d="M8.5 6v12M15.5 6v12" />
    </svg>
  ),
  play: (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" {...line}>
      <path d="M8 5.5v13l10.5-6.5z" />
    </svg>
  ),
};
