import { useEffect, useRef } from "react";
import type { PowerLevel } from "../types";

const MOOD: Record<PowerLevel, { count: number; pace: number }> = {
  low: { count: 9, pace: 0.4 },
  medium: { count: 15, pace: 0.65 },
  high: { count: 22, pace: 0.95 },
};
const TAIL = 42;
/** We keep one point in every four frames. That is smooth enough and easy on a phone. */
const EVERY = 4;

interface Line {
  x: number;
  y: number;
  trail: number[];
  age: number;
  life: number;
}

/**
 * Soft moving lines, for decoration only. We have wind speed but no direction in the data, so the lines
 * wander in loops and never share one heading. The caller leaves this out for people who prefer less motion.
 */
export function WindLines({ width, height, level }: { width: number; height: number; level: PowerLevel }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const mood = useRef(MOOD[level]);
  mood.current = MOOD[level];

  useEffect(() => {
    const canvas = ref.current;
    const pen = canvas?.getContext("2d");
    if (!canvas || !pen) return;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    pen.scale(dpr, dpr);
    pen.lineCap = "round";

    const lines: Line[] = [];
    const start = (): Line => {
      const x = Math.random() * width;
      const y = Math.random() * height;
      return { x, y, trail: [x, y], age: 0, life: 320 + Math.random() * 260 };
    };
    let frame = 0;
    let visible = true;

    const draw = () => {
      frame = 0;
      const { count, pace } = mood.current;
      const wanted = Math.round((count * width * height) / 280_000);
      while (lines.length < wanted) lines.push(start());
      pen.clearRect(0, 0, width, height);

      for (let n = lines.length - 1; n >= 0; n--) {
        const line = lines[n]!;
        const { trail, life } = line;
        const turn = 2.6 * Math.sin(line.x / 62 + n) + 2.6 * Math.cos(line.y / 70 - n * 0.7);
        line.x += Math.cos(turn) * pace;
        line.y += Math.sin(turn) * pace;
        const age = ++line.age;
        if (age % EVERY === 0) trail.push(line.x, line.y);
        if (trail.length > TAIL * 2) trail.splice(0, 2);
        if (age > life) {
          if (lines.length > wanted) lines.splice(n, 1);
          else lines[n] = start();
          continue;
        }
        const fade = Math.min(1, age / 50, (life - age) / 50);
        for (let i = 2; i < trail.length; i += 2) {
          // Thin at both ends, so a line looks like a breath of air and not a scratch.
          const body = Math.sin((Math.PI * i) / trail.length);
          pen.beginPath();
          pen.moveTo(trail[i - 2]!, trail[i - 1]!);
          pen.lineTo(trail[i]!, trail[i + 1]!);
          pen.lineWidth = 2.4;
          pen.strokeStyle = `rgb(120 190 210 / ${0.5 * fade * body})`;
          pen.stroke();
          pen.lineWidth = 1.5;
          pen.strokeStyle = `rgb(255 255 255 / ${0.85 * fade * body})`;
          pen.stroke();
        }
      }
      go();
    };
    const go = () => {
      if (!frame && visible && !document.hidden) frame = requestAnimationFrame(draw);
    };
    const stop = () => {
      cancelAnimationFrame(frame);
      frame = 0;
    };
    const onHide = () => (document.hidden ? stop() : go());
    const seen = new IntersectionObserver(([entry]) => {
      visible = entry?.isIntersecting ?? true;
      if (visible) go();
      else stop();
    });
    seen.observe(canvas);
    document.addEventListener("visibilitychange", onHide);
    go();
    return () => {
      stop();
      seen.disconnect();
      document.removeEventListener("visibilitychange", onHide);
    };
  }, [width, height]);

  return (
    <canvas
      ref={ref}
      aria-hidden="true"
      data-wind-lines
      className="soft-edges pointer-events-none absolute inset-0 h-full w-full"
    />
  );
}
