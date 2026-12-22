import { useEffect, useState } from "react";
// Only the address goes into the app. The list itself stays in the data folder.
import address from "../../../data/power-sites.json?url";
import { getJson } from "../api";
import type { PowerSites } from "../types";

export interface PowerSitesState {
  data: PowerSites | undefined;
  failed: boolean;
  loading: boolean;
  retry: () => void;
}

/** Fetches the list of wind and hydro sites the first time it is wanted, and then keeps it. */
export function usePowerSites(wanted: boolean): PowerSitesState {
  const [data, setData] = useState<PowerSites>();
  const [failed, setFailed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!wanted || data) return;
    const control = new AbortController();
    const load = async () => {
      let list: PowerSites | undefined;
      try {
        list = await getJson<PowerSites>(address, control.signal);
      } catch {
        // Handled below, together with a file that is not the list.
      }
      if (control.signal.aborted) return;
      const good = Array.isArray(list?.sites);
      setLoading(false);
      setFailed(!good);
      if (good) setData(list);
    };
    setLoading(true);
    void load();
    return () => control.abort();
  }, [wanted, data, attempt]);

  return { data, failed, loading, retry: () => setAttempt((n) => n + 1) };
}
