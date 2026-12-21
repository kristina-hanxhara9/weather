/** "none" means the app answered but has no forecast. "unreachable" means it did not answer properly. */
export type Problem = "none" | "unreachable";

export class ApiError extends Error {
  constructor(readonly problem: Problem) {
    super(problem);
  }
}

export async function getJson<T>(path: string, signal: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, { signal: AbortSignal.any([signal, AbortSignal.timeout(20_000)]) });
  } catch {
    throw new ApiError("unreachable");
  }
  if (response.status === 503) throw new ApiError("none");
  if (!response.ok) throw new ApiError("unreachable");
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError("unreachable");
  }
}
