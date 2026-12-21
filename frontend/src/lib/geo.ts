/** Small map sums, shared by our own drawing and by MapLibre so both show the same view. */

const BOUNDS = { west: -10.75, east: 3.2, south: 49.75, north: 61.0 };

export interface Size {
  width: number;
  height: number;
}
export interface Point {
  x: number;
  y: number;
}
export type Project = (lon: number, lat: number) => Point;

/** Web Mercator, with north and south counted in degrees of longitude. */
const north = (lat: number) => (Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) * 180) / Math.PI;
const latOf = (y: number) => (Math.atan(Math.exp((y * Math.PI) / 180)) * 360) / Math.PI - 90;

export interface View {
  scale: number;
  center: [number, number];
  zoom: number;
  project: Project;
}

/** Fits the UK and Ireland into a box. */
export function fitView({ width, height }: Size): View {
  const top = north(BOUNDS.north);
  const bottom = north(BOUNDS.south);
  const scale = Math.min(width / (BOUNDS.east - BOUNDS.west), height / (top - bottom));
  const midX = (BOUNDS.east + BOUNDS.west) / 2;
  const midY = (top + bottom) / 2;
  return {
    scale,
    center: [midX, latOf(midY)],
    zoom: Math.log2((scale * 360) / 512),
    project: (lon, lat) => ({
      x: width / 2 + (lon - midX) * scale,
      y: height / 2 - (north(lat) - midY) * scale,
    }),
  };
}

export function toPath(polygons: number[][][][], project: Project): string {
  let d = "";
  for (const rings of polygons) {
    for (const ring of rings) {
      ring.forEach(([lon, lat], i) => {
        const p = project(lon ?? 0, lat ?? 0);
        d += `${i ? "L" : "M"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`;
      });
      d += "Z";
    }
  }
  return d;
}

/** Moves crowded points apart a little, so every dot can be tapped. */
export function spread(points: Point[], gap: number): Point[] {
  const out = points.map((p) => ({ ...p }));
  for (let round = 0; round < 60; round++) {
    let moved = false;
    for (let i = 0; i < out.length; i++) {
      for (let j = i + 1; j < out.length; j++) {
        const a = out[i]!;
        const b = out[j]!;
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const distance = Math.hypot(dx, dy) || 0.01;
        if (distance >= gap - 0.1) continue;
        const push = (gap - distance) / 2 / distance;
        a.x -= dx * push;
        a.y -= dy * push;
        b.x += dx * push;
        b.y += dy * push;
        moved = true;
      }
    }
    if (!moved) break;
  }
  return out;
}
