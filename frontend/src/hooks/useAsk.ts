import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, postQuestion } from "../api";
import type { Unit } from "../lib/format";
import type { Answer } from "../types";

const WAIT_MS = 300;

/** What the ask box shows. An answer and its question always change together. */
export interface Reply {
  id: number;
  question: string;
  answer?: Answer;
  trouble?: { text: string; reason?: string; canRetry: boolean };
}

interface State {
  /** The last reply. It stays while a newer one is on the way. */
  reply: Reply | null;
  /** The question on its way, or null. */
  waiting: string | null;
  /** True when we asked again by ourselves because the unit, the limit or the forecast changed. */
  quiet: boolean;
}

const EMPTY: State = { reply: null, waiting: null, quiet: false };

function troubleFrom(error: unknown): Reply["trouble"] {
  const { status, detail } = error instanceof ApiError ? error : {};
  // The same words would be refused again, so a 422 gets no "Try again".
  if (detail) return { text: detail, canRetry: status !== 422 };
  return {
    text: "We can't reach the app right now.",
    reason: "Check your internet connection, then try again.",
    canRetry: true,
  };
}

/**
 * Asks one question at a time. A newer question always drops the older one.
 * The question lives only in memory. It is never saved.
 */
export function useAsk(limit: number, unit: Unit, forecast: string) {
  const [state, setState] = useState(EMPTY);
  const flight = useRef<AbortController>(undefined);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const count = useRef(0);
  const latest = useRef({ state, limit, unit });
  latest.current = { state, limit, unit };

  const stop = useCallback(() => {
    clearTimeout(timer.current);
    flight.current?.abort();
  }, []);

  const send = useCallback(
    async (question: string, quiet: boolean) => {
      stop();
      const control = new AbortController();
      flight.current = control;
      setState((s) => ({ ...s, waiting: question, quiet }));
      const reply: Reply = { id: count.current, question };
      try {
        const { limit, unit } = latest.current;
        reply.answer = await postQuestion({ question, limit, unit }, control.signal);
      } catch (error) {
        reply.trouble = troubleFrom(error);
      }
      if (control.signal.aborted) return;
      // A quiet answer keeps its id, so the words change in place. Trouble is always news.
      const still = quiet && !reply.trouble;
      if (!still) reply.id = ++count.current;
      setState({ reply, waiting: null, quiet: still });
    },
    [stop],
  );

  const ask = useCallback(
    (text: string) => {
      const question = text.trim();
      const { waiting, quiet } = latest.current.state;
      if (question && (question !== waiting || quiet)) void send(question, false);
    },
    [send],
  );

  const clear = useCallback(() => {
    stop();
    setState(EMPTY);
  }, [stop]);

  // The numbers in an answer must match the rest of the page, so ask again when what is behind them changes.
  const settings = `${limit} ${unit} ${forecast}`;
  const used = useRef(settings);
  useEffect(() => {
    if (used.current === settings) return;
    used.current = settings;
    const { waiting, reply, quiet } = latest.current.state;
    const question = waiting ?? reply?.question;
    if (!question) return;
    const byItself = waiting === null || quiet;
    stop();
    setState((s) => ({ ...s, waiting: question, quiet: byItself }));
    timer.current = setTimeout(() => void send(question, byItself), WAIT_MS);
  }, [settings, send, stop]);

  useEffect(() => stop, [stop]);

  return { ...state, ask, clear };
}

export type Ask = ReturnType<typeof useAsk>;
