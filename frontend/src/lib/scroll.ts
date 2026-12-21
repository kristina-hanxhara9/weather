/** Brings something into the free part of the screen, above a bar that sticks to the bottom. */
export function showBetween(target: HTMLElement, barSelector: string) {
  const bar = document.querySelector(barSelector);
  const sticks = bar !== null && getComputedStyle(bar).position === "sticky";
  const free = innerHeight - (sticks ? bar.getBoundingClientRect().height : 0);
  const { top, height } = target.getBoundingClientRect();
  if (top >= 0 && top + height <= free) return;
  // Tall things start at the top. Shorter ones sit in the middle.
  const gap = Math.max(8, (free - height) / 2);
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  scrollTo({ top: scrollY + top - gap, behavior: calm ? "auto" : "smooth" });
}
