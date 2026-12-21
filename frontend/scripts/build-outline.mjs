// Makes src/data/outline.json, the simple UK and Ireland coastline we draw ourselves.
// The shapes come from Natural Earth, which is in the public domain, through the world-atlas package.
import { readFileSync, writeFileSync } from "node:fs";
import { feature } from "topojson-client";
import { presimplify, simplify, sphericalTriangleArea } from "topojson-simplify";

const world = JSON.parse(
  readFileSync(new URL("../node_modules/world-atlas/countries-10m.json", import.meta.url)),
);
const wanted = { 826: "uk", 833: "uk", 372: "ireland" }; // United Kingdom, Isle of Man, Ireland

world.objects = {
  land: {
    type: "GeometryCollection",
    geometries: world.objects.countries.geometries.filter((g) => wanted[Number(g.id)]),
  },
};

const small = simplify(presimplify(world, sphericalTriangleArea), 1.3e-7);
const round = (n) => Math.round(n * 1000) / 1000;
const area = (ring) =>
  Math.abs(
    ring.reduce(
      (sum, [x, y], i) => sum + x * ring[(i + 1) % ring.length][1] - ring[(i + 1) % ring.length][0] * y,
      0,
    ) / 2,
  );

const parts = { uk: [], ireland: [] };
for (const { id, geometry } of feature(small, small.objects.land).features) {
  const polygons = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
  for (const polygon of polygons) {
    const rings = polygon.map((ring) => ring.map(([x, y]) => [round(x), round(y)]));
    if (rings[0].length >= 4 && area(rings[0]) > 0.004) parts[wanted[Number(id)]].push(rings);
  }
}

const out = {
  type: "FeatureCollection",
  features: Object.entries(parts).map(([part, coordinates]) => ({
    type: "Feature",
    properties: { part },
    geometry: { type: "MultiPolygon", coordinates },
  })),
};
writeFileSync(new URL("../src/data/outline.json", import.meta.url), JSON.stringify(out) + "\n");
const points = Object.values(parts)
  .flat(2)
  .reduce((n, ring) => n + ring.length, 0);
console.log(`Saved ${points} points, ${Math.round(JSON.stringify(out).length / 1024)} KB`);
