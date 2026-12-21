import type { CSSProperties } from "react";
import { LIMIT_DEFAULT, LIMIT_MAX, LIMIT_MIN } from "../hooks/usePrefs";
import { speed, type Unit } from "../lib/format";
import { LIMIT_NOTE } from "../lib/words";

interface Props {
  limit: number;
  onLimit: (limit: number) => void;
  unit: Unit;
}

export function LimitSlider({ limit, onLimit, unit }: Props) {
  const fill = ((limit - LIMIT_MIN) / (LIMIT_MAX - LIMIT_MIN)) * 100;
  return (
    <div className="rounded-[24px] bg-mist p-4 sm:p-5">
      <div className="flex items-baseline justify-between gap-3">
        <label htmlFor="limit" className="text-lg font-semibold">
          My wind limit
        </label>
        <p className="text-right text-2xl leading-tight font-bold">
          {speed(limit, unit)}{" "}
          <span className="block text-base sm:inline font-medium text-soft">{limit} metres per second</span>
        </p>
      </div>
      <input
        id="limit"
        type="range"
        className="limit rounded-full"
        style={{ "--fill": `${fill}%` } as CSSProperties}
        min={LIMIT_MIN}
        max={LIMIT_MAX}
        step={1}
        value={limit}
        aria-valuetext={speed(limit, unit)}
        aria-describedby="limit-note"
        onChange={(e) => onLimit(Number(e.target.value))}
      />
      <div className="flex justify-between text-base text-soft" aria-hidden="true">
        <span>{speed(LIMIT_MIN, unit)}</span>
        <span>{speed(LIMIT_MAX, unit)}</span>
      </div>
      <p id="limit-note" className="mt-2 text-base">
        {LIMIT_NOTE}
      </p>
      {limit !== LIMIT_DEFAULT && (
        <button
          type="button"
          className="link min-h-11 text-base font-semibold"
          onClick={() => {
            onLimit(LIMIT_DEFAULT);
            document.getElementById("limit")?.focus();
          }}
        >
          Go back to {speed(LIMIT_DEFAULT, unit)}
        </button>
      )}
    </div>
  );
}

/** Said when the new limit did not get through, so nobody reads old answers as new ones. */
export function LimitProblem(props: { shown: number; unit: Unit; onRetry: () => void }) {
  return (
    <p role="alert" className="mt-3 rounded-2xl bg-[#fdeeca] px-4 py-3 text-base">
      We could not check your new limit. These answers still use {speed(props.shown, props.unit)}.{" "}
      <button type="button" className="link min-h-11 font-semibold" onClick={props.onRetry}>
        Try again
      </button>
    </p>
  );
}
