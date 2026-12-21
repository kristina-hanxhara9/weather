import { APP_NAME } from "../config";
import type { Unit } from "../lib/format";
import { UNIT_LABEL } from "../lib/format";
import { Logo } from "./icons";

export function Header({ unit, onUnit }: { unit: Unit; onUnit: (unit: Unit) => void }) {
  return (
    <header className="flex items-center justify-between gap-4 py-2.5 sm:py-4">
      <p className="flex items-center gap-2.5 text-2xl font-bold tracking-tight">
        <Logo />
        {APP_NAME}
      </p>
      <fieldset className="flex rounded-full bg-white/60 p-1">
        <legend className="sr-only">Show wind speed in</legend>
        {(["mph", "kmh"] as const).map((u) => (
          <label
            key={u}
            className="flex min-h-11 min-w-13 cursor-pointer items-center justify-center rounded-full px-3 font-semibold text-ink has-checked:bg-ink has-checked:text-white has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-ink"
          >
            <input
              type="radio"
              name="unit"
              className="sr-only"
              checked={unit === u}
              onChange={() => onUnit(u)}
            />
            <span aria-hidden="true">{UNIT_LABEL[u]}</span>
            <span className="sr-only">{u === "mph" ? "miles per hour" : "kilometres per hour"}</span>
          </label>
        ))}
      </fieldset>
    </header>
  );
}
