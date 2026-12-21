import type { Problem } from "../api";

const TEXT: Record<Problem, string> = {
  unreachable: "We could not load this part.",
  none: "We have no forecast for this part right now.",
};

export function RetryButton({
  onRetry,
  busy,
  children = "Try again",
}: {
  onRetry: () => void;
  busy: boolean;
  children?: string;
}) {
  return (
    <button
      type="button"
      className="pill bg-ink text-white"
      aria-disabled={busy}
      onClick={() => !busy && onRetry()}
    >
      {busy ? "Trying again" : children}
    </button>
  );
}

/** Shown where one part of the page failed and the rest still works. */
export function PartProblem({
  problem,
  busy,
  onRetry,
}: {
  problem: Problem | undefined;
  busy: boolean;
  onRetry: () => void;
}) {
  if (!problem)
    return (
      <p role="status" className="waiting rounded-2xl bg-white/60 p-5 text-lg">
        Getting the forecast
      </p>
    );
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-[28px] bg-white/75 p-5"
    >
      <p className="text-lg">{TEXT[problem]}</p>
      <RetryButton onRetry={onRetry} busy={busy} />
    </div>
  );
}
