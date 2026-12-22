import { useEffect, useLayoutEffect, useRef, type RefObject } from "react";
import type { Point, Size } from "../lib/geo";
import { HOLLOW_LINE, KIND_MARKS, KIND_WORDS, KINDS, nearest, within } from "../lib/powerSites";
import type { PowerSite, PowerSiteKind } from "../types";

/** How far from a small mark a tap still counts, in pixels. */
const REACH = 22;
/** Marks this close to each other look like one spot. */
const SAME_SPOT = 9;
const MOST_NAMES = 4;
/** From the middle of a mark to its label, with room for the ring around both. */
const GAP = 20;
const EDGE = 6;

export function KindMark({ kind, size = 18 }: { kind: PowerSiteKind; size?: number }) {
  const { path, color, hollow } = KIND_MARKS[kind];
  return (
    <svg viewBox="-7 -7 14 14" width={size} height={size} aria-hidden="true" className="shrink-0">
      <path
        d={path}
        fill={hollow ? "#fff" : color}
        stroke={hollow ? color : "none"}
        strokeWidth={HOLLOW_LINE}
      />
    </svg>
  );
}

/** One picture of each mark, ready to stamp on the map many times. */
function makeStamps(scale: number) {
  const side = Math.ceil(18 * scale);
  return KINDS.map((kind) => {
    const { path, color, hollow } = KIND_MARKS[kind];
    const stamp = document.createElement("canvas");
    stamp.width = stamp.height = side;
    const pen = stamp.getContext("2d")!;
    pen.setTransform(scale, 0, 0, scale, side / 2, side / 2);
    const shape = new Path2D(path);
    pen.lineJoin = "round";
    // A thin light edge keeps neighbours apart where they crowd together.
    pen.strokeStyle = "#fff";
    pen.lineWidth = hollow ? HOLLOW_LINE + 1.8 : 1.8;
    pen.stroke(shape);
    pen.fillStyle = hollow ? "#fff" : color;
    pen.fill(shape);
    if (hollow) {
      pen.strokeStyle = color;
      pen.lineWidth = HOLLOW_LINE;
      pen.stroke(shape);
    }
    return stamp;
  });
}

interface DotsProps {
  sites: PowerSite[];
  /** Where each site is on the screen right now, in the same order. */
  points: Point[];
  size: Size;
  /** Pixels for one degree from west to east. The marks grow a little as the map zooms in. */
  degree: number;
  picked: number | null;
}

/** The small marks. They are one picture, so they stay quick. The list holds the same places for everyone. */
export function PowerDots({ sites, points, size, degree, picked }: DotsProps) {
  const ref = useRef<HTMLCanvasElement>(null);
  const stamps = useRef<{ scale: number; pictures: HTMLCanvasElement[] } | null>(null);

  // The map redraws this component on every move, so there is no list of things to watch.
  useLayoutEffect(() => {
    const canvas = ref.current!;
    const pen = canvas.getContext("2d");
    if (!pen) return;
    const dpr = Math.min(3, devicePixelRatio || 1);
    const width = Math.round(size.width * dpr);
    const height = Math.round(size.height * dpr);
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;
    pen.setTransform(1, 0, 0, 1, 0, 0);
    pen.clearRect(0, 0, width, height);

    const zoomed = Math.max(0, Math.min(1, Math.log2(degree / 24) / 3));
    const scale = Math.round((0.74 + 0.56 * zoomed) * dpr * 20) / 20;
    if (stamps.current?.scale !== scale) stamps.current = { scale, pictures: makeStamps(scale) };
    const { pictures } = stamps.current;

    KINDS.forEach((kind, k) => {
      const picture = pictures[k]!;
      const half = picture.width / 2;
      sites.forEach((site, i) => {
        if (site.kind !== kind) return;
        const p = points[i]!;
        if (!within(p, size)) return;
        // The last few pixels fade, so no mark is cut in half at the edge.
        pen.globalAlpha = Math.min(1, Math.min(p.x, p.y, size.width - p.x, size.height - p.y) / 10);
        pen.drawImage(picture, Math.round(p.x * dpr - half), Math.round(p.y * dpr - half));
      });
    });
    pen.globalAlpha = 1;

    const chosen = picked === null ? undefined : sites[picked];
    const at = picked === null ? undefined : points[picked];
    if (!chosen || !at || !within(at, size)) return;
    const picture = pictures[KINDS.indexOf(chosen.kind)]!;
    pen.beginPath();
    pen.arc(at.x * dpr, at.y * dpr, 11 * dpr, 0, 7);
    pen.fillStyle = "#fff";
    pen.fill();
    pen.strokeStyle = "#0f3142";
    pen.lineWidth = 2.5 * dpr;
    pen.stroke();
    pen.drawImage(
      picture,
      Math.round(at.x * dpr - picture.width / 2),
      Math.round(at.y * dpr - picture.height / 2),
    );
  });

  return (
    <canvas
      ref={ref}
      aria-hidden="true"
      data-power-dots
      className="pointer-events-none absolute inset-0 h-full w-full"
    />
  );
}

interface TapProps {
  box: RefObject<HTMLDivElement | null>;
  points: Point[];
  size: Size;
  open: boolean;
  onPick: (index: number | null) => void;
  onEscape: () => void;
}

/**
 * Listens for taps on the small marks. The canvas itself lets everything through, so zooming the map and
 * scrolling the page work as before. Buttons on the map keep their own taps.
 */
export function usePowerTaps(on: boolean, props: TapProps) {
  const latest = useRef(props);
  latest.current = props;

  useEffect(() => {
    if (!on) return;
    const box = latest.current.box.current!;
    let from: Point | null = null;
    const find = (e: MouseEvent) => {
      const { left, top } = box.getBoundingClientRect();
      const { points, size } = latest.current;
      return nearest(points, { x: e.clientX - left, y: e.clientY - top }, REACH, size);
    };
    const onDown = (e: PointerEvent) => void (from = { x: e.clientX, y: e.clientY });
    const onClick = (e: MouseEvent) => {
      const target = e.target as Element;
      if (target.closest("[data-power-label], [data-map-buttons], dialog")) return;
      if (box.contains(target) && !target.closest("button")) {
        // The end of a drag also arrives as a click. It moved the map and did not choose anything.
        if (from && Math.hypot(e.clientX - from.x, e.clientY - from.y) > 8) return;
        const found = find(e);
        latest.current.onPick(found < 0 ? null : found);
      } else if (latest.current.open) latest.current.onPick(null);
    };
    const onHover = (e: PointerEvent) => {
      if (e.pointerType !== "mouse" || e.buttons) return;
      box.toggleAttribute("data-near-site", find(e) >= 0);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || !latest.current.open || document.querySelector("dialog[open]")) return;
      latest.current.onEscape();
    };
    document.addEventListener("pointerdown", onDown, true);
    document.addEventListener("click", onClick);
    document.addEventListener("keydown", onKey);
    box.addEventListener("pointermove", onHover);
    return () => {
      document.removeEventListener("pointerdown", onDown, true);
      document.removeEventListener("click", onClick);
      document.removeEventListener("keydown", onKey);
      box.removeEventListener("pointermove", onHover);
      box.removeAttribute("data-near-site");
    };
  }, [on]);
}

interface LabelProps {
  sites: PowerSite[];
  points: Point[];
  size: Size;
  picked: number;
  /** False when the map is as close as it gets, so we do not ask for the impossible. */
  canZoom: boolean;
  /** The zoom buttons. The label keeps clear of them. */
  controls: RefObject<HTMLDivElement | null>;
  ref: RefObject<HTMLDivElement | null>;
}

/** The names at one spot. */
export function PowerLabel({ sites, points, size, picked, canZoom, controls, ref }: LabelProps) {
  const at = points[picked]!;
  const seen = within(at, size);
  const gap = (i: number) => Math.hypot(points[i]!.x - at.x, points[i]!.y - at.y);
  const here = sites
    .map((_, i) => i)
    .filter((i) => i !== picked && gap(i) <= SAME_SPOT)
    .sort((a, b) => gap(a) - gap(b));
  const shown = [picked, ...here.slice(0, MOST_NAMES - 1)].map((i) => sites[i]!);
  const more = here.length > MOST_NAMES - 1;

  // The size of the label depends on the names, so it finds its place after it is written.
  useLayoutEffect(() => {
    const label = ref.current;
    if (!label) return;
    const { offsetWidth: w, offsetHeight: h } = label;
    const fits = (y: number) => y >= EDGE && y + h <= size.height - EDGE;
    const above = at.y - GAP - h;
    const below = at.y + GAP;
    const y = fits(above)
      ? above
      : fits(below)
        ? below
        : Math.max(EDGE, Math.min(size.height - h - EDGE, above));
    const buttons = controls.current!;
    const left = y < buttons.offsetHeight + EDGE ? buttons.offsetWidth + EDGE : EDGE;
    const x = Math.max(left, Math.min(size.width - w - EDGE, at.x - w / 2));
    label.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`;
  });

  if (!seen) return null;
  return (
    <div
      ref={ref}
      role="group"
      tabIndex={-1}
      aria-label="Chosen on the map"
      data-power-label
      className="absolute top-0 left-0 z-10 w-max max-w-[min(17rem,calc(100%-3.75rem))] rounded-2xl bg-white px-3.5 py-2.5 shadow-[0_3px_16px_rgb(15_49_66/0.3)]"
    >
      <ul className="grid gap-1.5">
        {shown.map((site, i) => (
          <li key={i} className="flex gap-2">
            <span className="mt-0.5">
              <KindMark kind={site.kind} />
            </span>
            <span className="min-w-0">
              <span className="block leading-tight font-semibold wrap-anywhere">{site.name}</span>
              <span className="block text-[0.9rem] leading-snug text-soft">{KIND_WORDS[site.kind]}</span>
            </span>
          </li>
        ))}
      </ul>
      {more && (
        <p className="mt-1.5 text-[0.9rem] leading-snug text-soft">
          {canZoom ? "and more nearby, zoom in" : "and more nearby, see the list"}
        </p>
      )}
    </div>
  );
}
