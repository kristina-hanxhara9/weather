export type Unit = "mph" | "kmh";
export const UNIT_LABEL: Record<Unit, string> = { mph: "mph", kmh: "km/h" };

const PER_MS: Record<Unit, number> = { mph: 2.236936, kmh: 3.6 };
/** Keeps a number and its unit on the same line. */
const GAP = "\u00a0";
const LONDON = "Europe/London";

export const speed = (ms: number, unit: Unit) => `${Math.round(ms * PER_MS[unit])}${GAP}${UNIT_LABEL[unit]}`;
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

/** For example "Sunday 25 October at 18:00". An Early hint gets the day and no hour. */
export function moment(time: string, withHour: boolean): string {
  return withHour ? `${longDay(londonDate(time))} at ${clockTime(time)}` : longDay(time.slice(0, 10));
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
