import { useCallback, useState } from "react";
import type { Unit } from "../lib/format";

export const LIMIT_MIN = 3;
export const LIMIT_MAX = 15;
export const LIMIT_DEFAULT = 8;

// Private windows can refuse storage. The app then simply forgets between visits.
function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
function save(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Nothing to do.
  }
}

function savedLimit(): number {
  const n = Number(read("limit"));
  return Number.isInteger(n) && n >= LIMIT_MIN && n <= LIMIT_MAX ? n : LIMIT_DEFAULT;
}

/** The two things we remember on this device, the speed unit and the person's own wind limit in m/s. */
export function usePrefs() {
  const [unit, setUnitState] = useState<Unit>(() => (read("unit") === "kmh" ? "kmh" : "mph"));
  const [limit, setLimitState] = useState(savedLimit);
  const setUnit = useCallback((next: Unit) => {
    setUnitState(next);
    save("unit", next);
  }, []);
  const setLimit = useCallback((next: number) => {
    setLimitState(next);
    save("limit", String(next));
  }, []);
  return { unit, setUnit, limit, setLimit };
}
