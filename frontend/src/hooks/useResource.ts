import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, getJson, type Problem } from "../api";

export interface Resource<T> {
  /** The last good answer. It stays while a newer one is on the way. */
  data: T | undefined;
  problem: Problem | undefined;
  loading: boolean;
  retry: () => void;
}

const WAIT_MS = 300;

/** Fetches a path, waits for a slider to settle, and drops answers that arrive too late. */
export function useResource<T>(path: string): Resource<T> {
  const [state, setState] = useState<Omit<Resource<T>, "retry">>({
    data: undefined,
    problem: undefined,
    loading: true,
  });
  const [attempt, setAttempt] = useState(0);
  const askedFor = useRef<string | undefined>(undefined);

  useEffect(() => {
    const control = new AbortController();
    const wait = askedFor.current !== undefined && askedFor.current !== path ? WAIT_MS : 0;
    askedFor.current = path;
    setState((s) => ({ ...s, loading: true }));

    const timer = setTimeout(async () => {
      try {
        const data = await getJson<T>(path, control.signal);
        if (!control.signal.aborted) setState({ data, problem: undefined, loading: false });
      } catch (error) {
        if (control.signal.aborted) return;
        const problem = error instanceof ApiError ? error.problem : "unreachable";
        setState((s) => ({ ...s, problem, loading: false }));
      }
    }, wait);

    return () => {
      clearTimeout(timer);
      control.abort();
    };
  }, [path, attempt]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...state, retry };
}
