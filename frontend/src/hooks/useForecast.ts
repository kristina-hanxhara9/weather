import { useCallback, useEffect, useRef } from "react";
import type { Calm, Overview, Power, Sites, Storms } from "../types";
import { useResource } from "./useResource";

const FRESH_MS = 15 * 60 * 1000;

/** Everything the page shows. Each part loads and fails on its own. */
export function useForecast(limit: number) {
  const overview = useResource<Overview>(`/api/overview?limit=${limit}`);
  const sites = useResource<Sites>(`/api/sites?limit=${limit}`);
  const power = useResource<Power>("/api/power");
  const storms = useResource<Storms>("/api/storms");
  const calm = useResource<Calm>("/api/calm");

  const lastLoad = useRef(Date.now());
  const retries = [overview.retry, sites.retry, power.retry, storms.retry, calm.retry];
  const retryAll = useCallback(() => {
    lastLoad.current = Date.now();
    for (const retry of retries) retry();
  }, retries);

  // A tab left open overnight should not keep showing the old day.
  useEffect(() => {
    const onReturn = () => {
      if (!document.hidden && Date.now() - lastLoad.current > FRESH_MS) retryAll();
    };
    document.addEventListener("visibilitychange", onReturn);
    return () => document.removeEventListener("visibilitychange", onReturn);
  }, [retryAll]);

  return { overview, sites, power, storms, calm, retryAll };
}

export type Forecast = ReturnType<typeof useForecast>;
