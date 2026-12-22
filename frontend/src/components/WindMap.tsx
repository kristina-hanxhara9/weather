import { useEffect, useMemo, useRef, useState } from "react";
import outline from "../data/outline.json";
import { useMedia } from "../hooks/useMedia";
import { usePowerSites } from "../hooks/usePowerSites";
import { fitView, spread, toPath, type Size } from "../lib/geo";
import type { MapHandle } from "../lib/mapLibre";
import { windSpeed, type Unit } from "../lib/format";
import { showBetween } from "../lib/scroll";
import { CONFIDENCE, DAY_OVER, NO_DAY, statusWords } from "../lib/words";
import type { PowerLevel, Site } from "../types";
import { GaleMark, Icon, StatusMark } from "./icons";
import { PowerDots, PowerLabel, usePowerTaps } from "./PowerLayer";
import { PowerNotes, PowerSwitch } from "./PowerPanel";
import { PowerSiteSheet } from "./PowerSiteSheet";
import { WindLines } from "./WindLines";

const land = outline as GeoJSON.FeatureCollection<GeoJSON.MultiPolygon, { part: "uk" | "ireland" }>;
const LAND_FILL = { uk: "#fdf8ea", ireland: "#eff3e6" };
const DOT = 44;
/** From the middle of a dot to the outside of its focus ring. */
const RING = DOT / 2 + 6;
/** Close enough to tell one small mark from the next. */
const CLOSE_UP = 7;

function hasWebGL(): boolean {
  try {
    const context = document.createElement("canvas").getContext("webgl2");
    context?.getExtension("WEBGL_lose_context")?.loseContext();
    return context !== null;
  } catch {
    return false;
  }
}

interface Props {
  sites: Site[];
  date: string | undefined;
  galeIds: string[];
  level: PowerLevel;
  unit: Unit;
  /** The limit these answers were made with, in m/s. */
  limit: number;
  /** True when the chosen day is today and its working hours have passed. */
  over: boolean;
  onSite: (id: string) => void;
}

export function WindMap({ sites, date, galeIds, level, unit, limit, over, onSite }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const holder = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState<Size>({ width: 0, height: 0 });
  const [map, setMap] = useState<MapHandle | null>(null);
  const [, redraw] = useState(0);
  const [tiles, setTiles] = useState(false);
  const [paused, setPaused] = useState(false);
  const lessMotion = useMedia("(prefers-reduced-motion: reduce)");

  useEffect(() => {
    const watch = new ResizeObserver(([entry]) => {
      if (!entry) return;
      const { width, height } = entry.contentRect;
      setSize({ width: Math.round(width), height: Math.round(height) });
    });
    watch.observe(box.current!);
    return () => watch.disconnect();
  }, []);

  const view = useMemo(() => fitView(size), [size]);
  const paths = useMemo(
    () =>
      land.features.map((f) => ({
        part: f.properties.part,
        d: toPath(f.geometry.coordinates, view.project),
      })),
    [view],
  );

  // MapLibre is big, so it waits until the page is quiet. Until then, and without WebGL, the SVG is the map.
  const latestView = useRef(view);
  latestView.current = view;
  const measured = size.width > 0;
  useEffect(() => {
    if (!measured || !hasWebGL()) return;
    let handle: MapHandle | undefined;
    let gone = false;
    const drop = () => {
      setMap(null);
      setTiles(false);
      handle?.destroy();
      handle = undefined;
    };
    const load = async () => {
      try {
        const { createMap } = await import("../lib/mapLibre");
        if (gone) return;
        handle = createMap({
          container: holder.current!,
          view: latestView.current,
          gentle: matchMedia("(prefers-reduced-motion: reduce)").matches,
          onReady: setMap,
          onMove: () => redraw((n) => n + 1),
          onTiles: () => setTiles(true),
          onFail: drop,
        });
      } catch {
        // The SVG map is already on screen.
      }
    };
    const timer = setTimeout(load, 600);
    return () => {
      gone = true;
      clearTimeout(timer);
      drop();
    };
  }, [measured]);

  useEffect(() => map?.goHome(view), [map, view]);

  // North to south, so the arrow keys move down the country.
  const ordered = useMemo(() => [...sites].sort((a, b) => b.lat - a.lat), [sites]);
  const [stop, setStop] = useState(0);
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);
  const project = map?.project ?? view.project;
  const exact = ordered.map((s) => project(s.lon, s.lat));
  const placed = spread(exact, DOT);
  // The names of towns give way to the dots, once the map has stopped moving.
  const spots = placed.map((p) => `${Math.round(p.x)},${Math.round(p.y)}`).join(" ");
  useEffect(() => {
    const timer = setTimeout(() => map?.keepClear(placed), 200);
    return () => clearTimeout(timer);
  }, [map, spots]);
  const inside = (i: number) => {
    const p = placed[i]!;
    return p.x > 6 && p.y > -8 && p.x < size.width - 6 && p.y < size.height + 8;
  };
  // A dot outside a zoomed map waits unseen at its edge, so the page gets no wider. Focus brings it back.
  const held = (i: number) => ({
    x: Math.max(DOT / 2, Math.min(size.width - DOT / 2, placed[i]!.x)),
    y: Math.max(0, Math.min(size.height, placed[i]!.y)),
  });
  const controls = useRef<HTMLDivElement>(null);
  /** True when the dot and its focus ring have a free place, clear of the page edge and the map buttons. */
  const clear = (i: number) => {
    const { x, y } = placed[i]!;
    const { offsetWidth, offsetHeight } = controls.current!;
    const underButtons = x < offsetWidth + RING && y < offsetHeight + RING;
    return inside(i) && x > 14 && x < size.width - 14 && !underButtons;
  };
  // However focus gets to a dot, the dot must be in sight. First the map moves to it, then the page.
  const reveal = (i: number, button: HTMLButtonElement) => {
    setStop(i);
    // A mouse click also gives focus. The map must not slide away under the mouse.
    if (inside(i) && !button.matches(":focus-visible")) return;
    const scroll = () =>
      requestAnimationFrame(() => {
        if (document.activeElement === button) button.scrollIntoView({ block: "nearest", inline: "nearest" });
      });
    if (map && !clear(i)) map.panTo(ordered[i]!.lon, ordered[i]!.lat, scroll);
    else scroll();
  };
  const move = (to: number) =>
    buttons.current[(to + ordered.length) % ordered.length]?.focus({ preventScroll: true });

  // The other wind and hydro sites. They are off until someone asks for them.
  const [showPower, setShowPower] = useState(false);
  const [listOpen, setListOpen] = useState(false);
  const [picked, setPicked] = useState<number | null>(null);
  const power = usePowerSites(showPower);
  const powerSites = showPower ? power.data?.sites : undefined;
  const powerPoints = powerSites?.map((s) => project(s.lon, s.lat)) ?? [];
  const toggle = useRef<HTMLButtonElement>(null);
  const listButton = useRef<HTMLButtonElement>(null);
  const label = useRef<HTMLDivElement>(null);
  usePowerTaps(powerSites !== undefined, {
    box,
    points: powerPoints,
    size,
    open: picked !== null,
    onPick: setPicked,
    onEscape: () => {
      if (label.current?.contains(document.activeElement)) listButton.current?.focus();
      setPicked(null);
    },
  });
  // The button to try again goes away once the list is here, so the switch next to it takes the focus.
  const retryPower = () => {
    toggle.current?.focus();
    power.retry();
  };
  const closeList = (chosen: number | null) => {
    setListOpen(false);
    const site = chosen === null ? undefined : powerSites?.[chosen];
    if (!site) return;
    setPicked(chosen);
    const arrive = () => requestAnimationFrame(() => label.current?.focus({ preventScroll: true }));
    // The page is held still until the sheet is gone.
    requestAnimationFrame(() => {
      showBetween(box.current!, "[data-day-bar]");
      if (map) map.panTo(site.lon, site.lat, arrive, CLOSE_UP);
      else arrive();
    });
  };

  return (
    <div className="relative">
      <div
        ref={box}
        className="relative data-near-site:[&_.maplibregl-canvas-container]:cursor-pointer h-[clamp(21.5rem,calc(100svh-25rem),min(33rem,132vw))] w-full sm:h-[clamp(27rem,calc(100svh-35rem),40rem)] lg:h-[min(44rem,max(34rem,calc(100dvh-12.5rem)))]"
      >
        {measured && (
          <svg
            width={size.width}
            height={size.height}
            className={`absolute inset-0 overflow-visible ${map ? "invisible" : ""}`}
            aria-hidden="true"
          >
            {paths.map(({ part, d }) => (
              <path key={`${part}-shadow`} d={d} transform="translate(3 5)" fill="#0f3142" opacity="0.13" />
            ))}
            {paths.map(({ part, d }) => (
              <path
                key={part}
                d={d}
                fill={LAND_FILL[part]}
                stroke="#6fa5b3"
                strokeWidth="1"
                strokeLinejoin="round"
              />
            ))}
          </svg>
        )}
        <div
          ref={holder}
          className={`!absolute inset-0 ${map ? "soft-edges" : "invisible"}`}
          aria-hidden="true"
          data-map-ready={map ? "" : undefined}
        />
        {measured && !lessMotion && !paused && <WindLines {...size} level={level} />}
        {measured && powerSites && (
          <PowerDots
            sites={powerSites}
            points={powerPoints}
            size={size}
            degree={project(1, 54).x - project(0, 54).x}
            picked={picked}
          />
        )}

        {measured && ordered.length > 0 && (
          <div
            role="group"
            aria-label="Map of the sites. Use the arrow keys to move between them. The same sites are in the list below."
            className="pointer-events-none absolute inset-0"
          >
            <svg width={size.width} height={size.height} className="absolute inset-0" aria-hidden="true">
              {placed.map((p, i) => {
                const from = exact[i]!;
                if (!inside(i) || Math.hypot(p.x - from.x, p.y - from.y) < 5) return null;
                return (
                  <g key={ordered[i]!.id} stroke="var(--color-ink)" strokeWidth="1.5">
                    <path d={`M${from.x} ${from.y}L${p.x} ${p.y}`} />
                    <circle cx={from.x} cy={from.y} r="2.5" fill="var(--color-ink)" />
                  </g>
                );
              })}
            </svg>
            {ordered.map((site, i) => {
              const day = site.days.find((d) => d.date === date);
              const gale = galeIds.includes(site.id);
              const p = inside(i) ? placed[i]! : held(i);
              const words = day
                ? [
                    statusWords(day.status, day.confidence),
                    day.wind !== null && windSpeed(day.wind, limit, unit),
                    CONFIDENCE[day.confidence],
                  ]
                : [NO_DAY];
              if (gale) words.push("Gale or stronger possible");
              return (
                <button
                  key={site.id}
                  ref={(el) => void (buttons.current[i] = el)}
                  type="button"
                  tabIndex={i === Math.min(stop, ordered.length - 1) ? 0 : -1}
                  aria-haspopup="dialog"
                  aria-label={`${site.name}. ${words.filter(Boolean).join(". ")}`}
                  onFocus={(e) => reveal(i, e.currentTarget)}
                  onClick={() => onSite(site.id)}
                  onKeyDown={(e) => {
                    const step = {
                      ArrowDown: i + 1,
                      ArrowRight: i + 1,
                      ArrowUp: i - 1,
                      ArrowLeft: i - 1,
                      Home: 0,
                      End: -1,
                    }[e.key];
                    if (step === undefined) return;
                    e.preventDefault();
                    move(step);
                  }}
                  className={`group pointer-events-auto absolute top-0 left-0 grid size-11 place-items-center rounded-full hover:z-10 focus-visible:z-10 ${inside(i) ? "" : "pointer-events-none! opacity-0 focus:opacity-100"}`}
                  style={{ transform: `translate(${p.x - DOT / 2}px, ${p.y - DOT / 2}px)` }}
                >
                  <span
                    className={`rounded-full drop-shadow-[0_1px_2px_rgb(15_49_66/0.45)] transition-transform group-hover:scale-115 ${day?.confidence === "hint" ? "brightness-125 saturate-50" : ""}`}
                  >
                    <StatusMark status={day?.status} size={34} />
                  </span>
                  {gale && (
                    <span className="absolute -top-0.5 right-0">
                      <GaleMark />
                    </span>
                  )}
                  <span
                    className={`pointer-events-none absolute top-full hidden rounded-full bg-ink px-2.5 py-1 text-sm font-medium whitespace-nowrap text-white group-hover:block group-focus-visible:block ${p.x < 70 ? "left-0" : p.x > size.width - 70 ? "right-0" : ""}`}
                  >
                    {site.name}
                  </span>
                </button>
              );
            })}
          </div>
        )}

        <div ref={controls} data-map-buttons className="absolute top-0 left-0 flex flex-col gap-2">
          {map && (
            <>
              <MapButton label="Zoom in" onClick={map.zoomIn}>
                {Icon.plus}
              </MapButton>
              <MapButton label="Zoom out" onClick={map.zoomOut}>
                {Icon.minus}
              </MapButton>
            </>
          )}
          {!lessMotion && (
            <MapButton
              label={paused ? "Show the moving lines" : "Hide the moving lines"}
              onClick={() => setPaused(!paused)}
            >
              {paused ? Icon.play : Icon.pause}
            </MapButton>
          )}
        </div>
        {powerSites && picked !== null && (
          <PowerLabel
            ref={label}
            sites={powerSites}
            points={powerPoints}
            size={size}
            picked={picked}
            canZoom={map?.canZoomIn() ?? false}
            controls={controls}
          />
        )}
      </div>

      <div className="mt-2 text-base text-soft">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 sm:gap-x-4">
          <ul className="contents font-medium text-ink" role="list" aria-label="What the marks mean">
            {(["calm", "check", "windy"] as const).map((s) => (
              <li key={s} className="flex items-center gap-1.5">
                <StatusMark status={s} size={22} />
                {statusWords(s, "good")}
              </li>
            ))}
            {galeIds.length > 0 && (
              <li className="flex items-center gap-1.5">
                <GaleMark size={22} />
                Gale or stronger possible
              </li>
            )}
          </ul>
          <PowerSwitch
            ref={toggle}
            on={showPower}
            onToggle={() => {
              setShowPower(!showPower);
              setPicked(null);
            }}
          />
        </div>
        {over && <p className="mt-1.5 font-medium text-ink">{DAY_OVER}</p>}
        <PowerNotes
          on={showPower}
          list={{ ...power, retry: retryPower }}
          onList={() => setListOpen(true)}
          listButton={listButton}
        />
        {!lessMotion && (
          <p className="mt-1.5 text-[0.9rem]">
            The moving lines are decoration. They do not show which way the wind blows.
          </p>
        )}
        {tiles && (
          <p className="mt-0.5 text-[0.9rem]">
            Map by{" "}
            <a className="link" href="https://openfreemap.org">
              OpenFreeMap
            </a>
            ,{" "}
            <a className="link" href="https://openmaptiles.org">
              © OpenMapTiles
            </a>
            , data from{" "}
            <a className="link" href="https://www.openstreetmap.org/copyright">
              © OpenStreetMap contributors
            </a>
          </p>
        )}
      </div>
      {listOpen && powerSites && <PowerSiteSheet sites={powerSites} onClose={closeList} />}
    </div>
  );
}

function MapButton(props: { label: string; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      aria-label={props.label}
      title={props.label}
      onClick={props.onClick}
      className="grid size-11 place-items-center rounded-full bg-white/80 hover:bg-white"
    >
      {props.children}
    </button>
  );
}
