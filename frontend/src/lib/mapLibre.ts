/**
 * The interactive map. This file loads on its own, after the words are on screen.
 *
 * Our own coastline is always the bottom layer. OpenFreeMap adds town names, borders, lakes and main
 * roads on top. If its tiles never arrive, the map still looks finished.
 */
import {
  Map as MapLibre,
  setWorkerUrl,
  type GeoJSONSource,
  type FilterSpecification,
  type LayerSpecification,
  type StyleSpecification,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import outline from "../data/outline.json";
import type { Point, Project, View } from "./geo";

setWorkerUrl(workerUrl);

const DOT = 34;
const TILES = "https://tiles.openfreemap.org/planet";
const GLYPHS = "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf";

const style: StyleSpecification = {
  version: 8,
  glyphs: GLYPHS,
  sources: {
    outline: { type: "geojson", data: outline as GeoJSON.FeatureCollection },
    dots: { type: "geojson", data: { type: "FeatureCollection", features: [] } },
  },
  // There is no background layer. The sea is see through, so the sky of the page shows.
  layers: [
    {
      id: "land-shadow",
      type: "fill",
      source: "outline",
      paint: { "fill-color": "#0f3142", "fill-opacity": 0.13, "fill-translate": [3, 5] },
    },
    {
      id: "land",
      type: "fill",
      source: "outline",
      paint: { "fill-color": ["match", ["get", "part"], "uk", "#fdf8ea", "#eff3e6"] },
    },
    {
      id: "coast",
      type: "line",
      source: "outline",
      layout: { "line-join": "round" },
      paint: { "line-color": "#6fa5b3", "line-width": 1 },
    },
  ],
};

/** Roughly the UK and Ireland. It keeps French and Belgian names off our open sea. */
const OUR_AREA: GeoJSON.Polygon = {
  type: "Polygon",
  coordinates: [
    [
      [-11, 49.7],
      [-5, 49.7],
      [0.5, 50.3],
      [1.45, 50.9],
      [1.75, 51.3],
      [3.4, 52],
      [3.4, 61.3],
      [-11, 61.3],
      [-11, 49.7],
    ],
  ],
};
const NEAR_US: FilterSpecification = ["within", OUR_AREA];

const tileLayers: LayerSpecification[] = [
  {
    id: "lakes",
    type: "fill",
    source: "tiles",
    "source-layer": "water",
    // "within" does not work for shapes such as lakes. Without this a Dutch lake floats on our sea.
    filter: ["all", ["==", ["get", "class"], "lake"], ["<", ["distance", OUR_AREA], 1]],
    paint: { "fill-color": "#a9d9e6" },
  },
  {
    id: "roads",
    type: "line",
    source: "tiles",
    "source-layer": "transportation",
    minzoom: 5.5,
    filter: ["all", ["==", ["get", "class"], "motorway"], NEAR_US],
    paint: { "line-color": "#e9ddbd", "line-width": 1.5 },
  },
  {
    id: "borders",
    type: "line",
    source: "tiles",
    "source-layer": "boundary",
    filter: ["all", ["<=", ["get", "admin_level"], 4], ["!=", ["get", "maritime"], 1], NEAR_US],
    paint: { "line-color": "#a9b9a9", "line-width": 1, "line-dasharray": [3, 2] },
  },
  {
    id: "towns",
    type: "symbol",
    source: "tiles",
    "source-layer": "place",
    filter: [
      "all",
      ["==", ["get", "class"], "city"],
      ["<=", ["get", "rank"], ["step", ["zoom"], 6, 5.5, 9, 6.5, 14]],
      NEAR_US,
    ],
    layout: {
      "text-field": ["coalesce", ["get", "name:en"], ["get", "name"]],
      "text-font": ["Noto Sans Regular"],
      "text-size": 13,
      "text-padding": 4,
      // A name that would sit under a dot moves a little, then to another side. If there is no room, it is left out.
      // prettier-ignore
      "text-variable-anchor-offset": [
        "center", [0, 0], "left", [-1.5, 0], "right", [1.5, 0],
        "top", [0, 1.1], "bottom", [0, -1.1], "right", [-1.5, 0], "left", [1.5, 0],
      ],
    },
    paint: { "text-color": "#4a6470", "text-halo-color": "#fdf8ea", "text-halo-width": 1.5 },
  },
  {
    // See through squares under our own dots. The top layer gets its place first, so names keep off them.
    id: "dots",
    type: "symbol",
    source: "dots",
    layout: { "icon-image": "dot", "icon-allow-overlap": true, "icon-padding": 0 },
  },
];

export interface MapHandle {
  project: Project;
  zoomIn: () => void;
  zoomOut: () => void;
  goHome: (view: View) => void;
  panTo: (lon: number, lat: number) => void;
  /** Keeps town names away from these points on the screen. */
  keepClear: (points: Point[]) => void;
  destroy: () => void;
}

interface Options {
  container: HTMLElement;
  view: View;
  gentle: boolean;
  onReady: (map: MapHandle) => void;
  onMove: () => void;
  onTiles: () => void;
  onFail: () => void;
}

export function createMap({ container, view, gentle, onReady, onMove, onTiles, onFail }: Options) {
  const map = new MapLibre({
    container,
    style,
    center: view.center,
    zoom: view.zoom,
    minZoom: view.zoom,
    maxZoom: 8,
    maxBounds: [
      [-17, 47],
      [10, 63.5],
    ],
    attributionControl: false, // We show our own credit line under the map.
    cooperativeGestures: true, // One finger still scrolls the page.
    locale: {
      "CooperativeGesturesHandler.WindowsHelpText": "Hold Ctrl and scroll to zoom the map",
      "CooperativeGesturesHandler.MacHelpText": "Hold Command and scroll to zoom the map",
      "CooperativeGesturesHandler.MobileHelpText": "Use two fingers to move the map",
    },
    dragRotate: false,
    pitchWithRotate: false,
    keyboard: false,
    renderWorldCopies: false,
    fadeDuration: gentle ? 0 : 300,
  });
  map.touchZoomRotate.disableRotation();
  const canvas = map.getCanvas();
  canvas.tabIndex = -1; // Keyboard users have the zoom buttons and the dots.
  canvas.removeAttribute("aria-label");

  const duration = gentle ? 0 : 400;
  const handle: MapHandle = {
    project: (lon, lat) => map.project([lon, lat]),
    zoomIn: () => map.zoomIn({ duration }),
    zoomOut: () => map.zoomOut({ duration }),
    goHome: (next) => {
      map.resize();
      map.setMinZoom(next.zoom);
      map.jumpTo({ center: next.center, zoom: next.zoom });
    },
    panTo: (lon, lat) => map.panTo([lon, lat], { duration }),
    keepClear: (points) =>
      map.getSource<GeoJSONSource>("dots")?.setData({
        type: "FeatureCollection",
        features: points.map(({ x, y }) => ({
          type: "Feature",
          properties: {},
          geometry: { type: "Point", coordinates: map.unproject([x, y]).toArray() },
        })),
      }),
    destroy: () => map.remove(),
  };

  let ready = false;
  let tiles = false;
  // Blocked or broken tiles end up here. Our own coastline is already drawn, so nobody needs to know.
  map.on("error", () => {
    if (!ready) onFail();
  });
  map.on("move", onMove);
  map.on("load", () => {
    ready = true;
    onReady(handle);
    map.addImage("dot", { width: DOT, height: DOT, data: new Uint8Array(DOT * DOT * 4) });
    map.addSource("tiles", { type: "vector", url: TILES });
    for (const layer of tileLayers) map.addLayer(layer);
  });
  map.on("sourcedata", (e) => {
    if (!tiles && e.sourceId === "tiles" && e.tile && e.tile.state === "loaded") {
      tiles = true;
      onTiles();
    }
  });
  return handle;
}

export type CreateMap = typeof createMap;
