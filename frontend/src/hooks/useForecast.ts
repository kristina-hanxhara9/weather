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

  // A page left open should not keep showing an old forecast or yesterday.
  useEffect(() => {
    const check = () => {
      if (!document.hidden && Date.now() - lastLoad.current > FRESH_MS) retryAll();
    };
    const timer = setInterval(check, 60_000);
    document.addEventListener("visibilitychange", check);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", check);
    };
  }, [retryAll]);

  return { overview, sites, power, storms, calm, retryAll };
}

export type Forecast = ReturnType<typeof useForecast>;
