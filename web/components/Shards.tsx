"use client";
import { useEffect, useMemo, useRef } from "react";

// Pecahan kaca gelap di belakang halaman. Saat disentuh kursor, pecahan mengecil
// dan memperlihatkan lapisan merah di bawahnya, lalu menutup lagi perlahan.
const W = 1440, H = 1000, C = 18, R = 12;

function rng(seed: number) {
  return () => {
    seed = (seed * 16807) % 2147483647;
    return (seed - 1) / 2147483646;
  };
}

function build() {
  const rand = rng(7);
  const jx = (W / C) * 0.4, jy = (H / R) * 0.4;
  const pts = Array.from({ length: R + 1 }, (_, y) => Array.from({ length: C + 1 }, (_, x) => [
    x * (W / C) + (x > 0 && x < C ? (rand() * 2 - 1) * jx : 0),
    y * (H / R) + (y > 0 && y < R ? (rand() * 2 - 1) * jy : 0),
  ]));
  const fills = ["#121A22", "#151E27", "#18222C", "#1B2631", "#10171E", "#1E2934"];
  const tris: { pts: string; fill: string }[] = [];
  const edges: number[][][] = [];
  for (let y = 0; y < R; y++) for (let x = 0; x < C; x++) {
    const a = pts[y][x], b = pts[y][x + 1], c = pts[y + 1][x + 1], d = pts[y + 1][x];
    const split = rand() < 0.5;
    const pair = split ? [[a, b, c], [a, c, d]] : [[a, b, d], [b, c, d]];
    edges.push(split ? [a, c] : [b, d], [a, b]);
    for (const t of pair) tris.push({ pts: t.map((p) => `${p[0].toFixed(0)},${p[1].toFixed(0)}`).join(" "), fill: fills[Math.floor(rand() * fills.length)] });
  }
  const cracks = edges.filter(() => rand() < 0.11).map(([p, q]) => ({ p, q, delay: (rand() * 6).toFixed(1) }));
  return { tris, cracks };
}

export function Shards() {
  const { tris, cracks } = useMemo(build, []);
  const light = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let raf = 0;
    const move = (e: PointerEvent) => {
      if (e.pointerType !== "mouse") return;
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        light.current?.style.setProperty("--lx", `${e.clientX}px`);
        light.current?.style.setProperty("--ly", `${e.clientY}px`);
        light.current?.classList.add("is-on");
      });
    };
    const out = () => light.current?.classList.remove("is-on");
    addEventListener("pointermove", move, { passive: true });
    document.documentElement.addEventListener("pointerleave", out);
    return () => {
      removeEventListener("pointermove", move);
      document.documentElement.removeEventListener("pointerleave", out);
    };
  }, []);

  return (
    <div className="shards" aria-hidden="true">
      <div className="shards-light" ref={light} />
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="xMidYMid slice">
        <g className="drift">
          {tris.map((t, i) => (
            <g className="cell" key={i}>
              <polygon className="hit" points={t.pts} />
              <polygon className="shard" points={t.pts} fill={t.fill} />
            </g>
          ))}
        </g>
        <g className="drift cracks">
          {cracks.map((c, i) => (
            <line key={i} className="crack" x1={c.p[0]} y1={c.p[1]} x2={c.q[0]} y2={c.q[1]} style={{ animationDelay: `-${c.delay}s` }} />
          ))}
        </g>
      </svg>
    </div>
  );
}
