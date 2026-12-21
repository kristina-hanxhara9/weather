import type { Answer, Question } from "./types";

/** "none" means the app answered but has no forecast. "unreachable" means it did not answer properly. */
export type Problem = "none" | "unreachable";

export class ApiError extends Error {
  constructor(
    readonly problem: Problem,
    readonly status?: number,
    /** A plain sentence from the backend that can be shown as it is. */
    readonly detail?: string,
  ) {
    super(problem);
  }
}

async function request<T>(path: string, signal: AbortSignal, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, { ...init, signal: AbortSignal.any([signal, AbortSignal.timeout(20_000)]) });
  } catch {
    throw new ApiError("unreachable");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : undefined;
    throw new ApiError(response.status === 503 ? "none" : "unreachable", response.status, detail);
  }
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError("unreachable");
  }
}

export const getJson = <T>(path: string, signal: AbortSignal) => request<T>(path, signal);

/** The question goes in the body, so it never shows up in an address. */
export const postQuestion = (question: Question, signal: AbortSignal) =>
  request<Answer>("/api/ask", signal, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(question),
  });
