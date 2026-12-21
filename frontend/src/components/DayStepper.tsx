import { longDay, nearName } from "../lib/format";
import { Confidence } from "./Confidence";
import type { Day } from "./DaySlider";
import { Icon } from "./icons";

interface Props {
  days: Day[];
  index: number;
  onIndex: (index: number) => void;
}

/** Moves the same chosen day from inside a detail. */
export function DayStepper({ days, index, onIndex }: Props) {
  const day = days[index]!;
  const step = (to: number, label: string, icon: React.ReactNode) => {
    const off = to < 0 || to >= days.length;
    return (
      <button
        type="button"
        aria-label={label}
        aria-disabled={off}
        onClick={() => !off && onIndex(to)}
        className={`grid size-11 shrink-0 place-items-center rounded-full ${off ? "text-[#a9bcc4]" : "hover:bg-white"}`}
      >
        {icon}
      </button>
    );
  };
  const near = nearName(day.date);
  return (
    <div className="flex items-center justify-between rounded-2xl bg-mist p-1.5">
      {step(index - 1, "Day before", Icon.back)}
      <div className="text-center" aria-live="polite">
        <p className="text-[1.05rem] leading-tight font-bold sm:text-lg">{longDay(day.date)}</p>
        <p className="mt-0.5 flex items-center justify-center gap-3 text-base text-soft">
          {near && <span>{near}</span>}
          <Confidence level={day.confidence} />
        </p>
      </div>
      {step(index + 1, "Day after", Icon.next)}
    </div>
  );
}
