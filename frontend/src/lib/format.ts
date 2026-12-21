export type Unit = "mph" | "kmh";
export const UNIT_LABEL: Record<Unit, string> = { mph: "mph", kmh: "km/h" };

const PER_MS: Record<Unit, number> = { mph: 2.236936, kmh: 3.6 };
/** "Check first" goes up to this much over the limit, in m/s. */
const CHECK_MARGIN = 4;
/** Keeps a number and its unit on the same line. */
const GAP = "\u00a0";
const LONDON = "Europe/London";

export const speed = (ms: number, unit: Unit) => `${Math.round(ms * PER_MS[unit])}${GAP}${UNIT_LABEL[unit]}`;
/**
 * The wind next to a status. Rounding can make 8.1 m/s look the same as a limit of 8 m/s,
 * so we say "over 18 mph" when the wind is just above the line that decided the status.
 */
export function windSpeed(ms: number, limit: number, unit: Unit): string {
  const text = speed(ms, unit);
  const justOver = [limit, limit + CHECK_MARGIN].some((line) => ms > line && speed(line, unit) === text);
  return justOver ? `over ${text}` : text;
}
export const metres = (ms: number) => `${ms.toFixed(1)}${GAP}m/s`;

/** 17.9 is the most our power sum can reach, so we say "or more" there. */
export const gigawatts = (gw: number, atTop: boolean) =>
  atTop ? "18 GW or more" : `${gw.toFixed(1)}${GAP}GW`;

// Day names come from plain dates such as 2026-12-23, so we read them at noon UTC to stay on that date.
const noon = (date: string) => new Date(`${date}T12:00:00Z`);
const utc = (options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-GB", { timeZone: "UTC", ...options });
const dayMonth = utc({ day: "numeric", month: "long" });
const shortWeekday = utc({ weekday: "short" });
const longWeekday = utc({ weekday: "long" });

export const longDay = (date: string) => `${longWeekday.format(noon(date))} ${dayMonth.format(noon(date))}`;
export const shortDay = (date: string) => shortWeekday.format(noon(date));
export const weekdayOf = (date: string) => longWeekday.format(noon(date));
export const dayNumber = (date: string) => noon(date).getUTCDate();

/** "Today", "Tomorrow" or nothing. Days in the data are UTC days. */
export function nearName(date: string, now = new Date()): "Today" | "Tomorrow" | undefined {
  const gap = (noon(date).getTime() - noon(now.toISOString().slice(0, 10)).getTime()) / 86_400_000;
  return gap === 0 ? "Today" : gap === 1 ? "Tomorrow" : undefined;
}

const london = (options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-GB", { timeZone: LONDON, ...options });
const clock = london({ hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const londonIso = new Intl.DateTimeFormat("en-CA", {
  timeZone: LONDON,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
});

/** The date in the UK at this moment, as 2026-12-23. */
export const londonDate = (time: string | Date) => londonIso.format(new Date(time));

export function clockTime(time: string): string {
  const text = clock.format(new Date(time));
  return text === "00:00" ? "midnight" : text;
}

const isMidnight = (time: string) => clockTime(time) === "midnight";
const justBefore = (time: string) => new Date(new Date(time).getTime() - 1);

/**
 * For example "Sunday 25 October, from 13:00 to 18:00". An Early hint gets the days and no hours.
 * "Thursday at midnight" can mean two different nights, so we say the start or the end of a day.
 */
export function timeSpan(start: string, end: string, withHours: boolean): string {
  if (!withHours) {
    // Something that ends at 00:00 does not reach into that date.
    const last = end > start ? justBefore(end).toISOString() : end;
    const [a, b] = [longDay(start.slice(0, 10)), longDay(last.slice(0, 10))];
    return a === b ? a : `${a} to ${b}`;
  }
  const first = londonDate(start);
  if (start === end)
    return isMidnight(start)
      ? `At the start of ${longDay(first)}`
      : `Around ${clockTime(start)} on ${longDay(first)}`;
  const last = londonDate(isMidnight(end) ? justBefore(end) : end);
  if (first === last) {
    if (isMidnight(start) && isMidnight(end)) return `All of ${longDay(first)}`;
    const from = isMidnight(start) ? "the start of the day" : clockTime(start);
    return `${longDay(first)}, from ${from} to ${isMidnight(end) ? "the end of the day" : clockTime(end)}`;
  }
  const until = isMidnight(end) ? `the end of ${longDay(last)}` : `${longDay(last)} at ${clockTime(end)}`;
  return `${startOf(start, true)} to ${until}`;
}

/** When something begins, for example "From the start of Thursday 29 October". */
export function startOf(time: string, withHour: boolean): string {
  if (!withHour) return `From ${longDay(time.slice(0, 10))}`;
  const day = longDay(londonDate(time));
  return isMidnight(time) ? `From the start of ${day}` : `From ${day} at ${clockTime(time)}`;
}

export function updatedText(built: string): string {
  return `Updated ${longDay(londonDate(built))} at ${clockTime(built)}`;
}

/** The quiet line shown when the forecast is old. */
export function staleText(built: string, now = new Date()): string {
  const day = londonDate(built);
  const gap = Math.round((noon(londonDate(now)).getTime() - noon(day).getTime()) / 86_400_000);
  if (gap <= 0) return "This forecast is from earlier today.";
  if (gap === 1) return "This forecast is from yesterday.";
  return `This forecast is from ${longDay(day)}.`;
}
