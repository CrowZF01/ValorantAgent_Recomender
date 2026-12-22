"use client";
import { useEffect, useRef } from "react";

// Pecahan kaca gelap di belakang halaman, digambar di <canvas>.
// Kursor "membuka" pecahan di sekitarnya sehingga lapisan merah di bawahnya terlihat,
// lalu pecahan menutup lagi perlahan. Gerakan cepat tetap mulus karena jalur kursor
// diisi titik-titik di antaranya, bukan hanya posisi terakhir.

type Tri = { p: number[]; cx: number; cy: number; fill: number[]; e: number; spin: number };
type Crack = { x1: number; y1: number; x2: number; y2: number; phase: number };

const CELL = 84;         // ukuran rata-rata pecahan (px)
const REACH = 90;        // jangkauan kursor (px)
const CLOSE_TIME = 0.9;  // detik sampai pecahan menutup lagi
const FILLS = [[18, 26, 34], [21, 30, 39], [24, 34, 44], [27, 38, 49], [16, 23, 30], [30, 41, 52]];
const OPEN = [28, 18, 23];

function rng(seed: number) {
  return () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
}

function build(w: number, h: number) {
  const rand = rng(7);
  const C = Math.ceil(w / CELL) + 1, R = Math.ceil(h / CELL) + 1;
  const cw = w / (C - 1), ch = h / (R - 1);
  const pts = Array.from({ length: R + 1 }, (_, y) => Array.from({ length: C + 1 }, (_, x) => [
    (x - 0.5) * cw + (rand() * 2 - 1) * cw * 0.38,
    (y - 0.5) * ch + (rand() * 2 - 1) * ch * 0.38,
  ]));
  const tris: Tri[] = [];
  const cracks: Crack[] = [];
  for (let y = 0; y < R; y++) for (let x = 0; x < C; x++) {
    const a = pts[y][x], b = pts[y][x + 1], c = pts[y + 1][x + 1], d = pts[y + 1][x];
    const split = rand() < 0.5;
    const pair = split ? [[a, b, c], [a, c, d]] : [[a, b, d], [b, c, d]];
    for (const t of pair) {
      tris.push({
        p: t.flat(), cx: (t[0][0] + t[1][0] + t[2][0]) / 3, cy: (t[0][1] + t[1][1] + t[2][1]) / 3,
        fill: FILLS[Math.floor(rand() * FILLS.length)], e: 0, spin: rand() < 0.5 ? -1 : 1,
      });
    }
    if (rand() < 0.12) {
      const [p, q] = split ? [a, c] : [b, d];
      cracks.push({ x1: p[0], y1: p[1], x2: q[0], y2: q[1], phase: rand() * Math.PI * 2 });
    }
  }
  return { tris, cracks };
}

export function Shards() {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current!;
    const ctx = canvas.getContext("2d")!;
    const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    let w = 0, h = 0, dpr = 1;
    let tris: Tri[] = [], cracks: Crack[] = [];
    let mx = -1e4, my = -1e4, light = 0, lastX = NaN, lastY = NaN;
    let raf = 0, prev = performance.now();

    const resize = () => {
      dpr = Math.min(devicePixelRatio || 1, 2);
      w = innerWidth; h = innerHeight;
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
      ({ tris, cracks } = build(w, h));
      if (reduced) draw(0);
    };

    // Buka pecahan di sekitar satu titik
    const touch = (x: number, y: number) => {
      for (const t of tris) {
        const dx = t.cx - x, dy = t.cy - y;
        if (Math.abs(dx) > REACH || Math.abs(dy) > REACH) continue;
        const d = Math.hypot(dx, dy);
        if (d < REACH) t.e = Math.max(t.e, 1 - (d / REACH) ** 2 * 0.65);
      }
    };
    // Isi jalur dari posisi sebelumnya agar gerakan cepat tidak melompati pecahan
    const trail = (x: number, y: number) => {
      if (!Number.isNaN(lastX)) {
        const steps = Math.min(40, Math.ceil(Math.hypot(x - lastX, y - lastY) / 18));
        for (let i = 1; i < steps; i++) touch(lastX + ((x - lastX) * i) / steps, lastY + ((y - lastY) * i) / steps);
      }
      touch(x, y);
      lastX = x; lastY = y;
    };
    const move = (e: PointerEvent) => {
      if (reduced) return;
      const list = e.getCoalescedEvents?.() ?? [];
      for (const c of list.length ? list : [e]) trail(c.clientX, c.clientY);
      mx = e.clientX; my = e.clientY; light = 1;
    };
    const leave = () => { lastX = lastY = NaN; mx = my = -1e4; };

    function draw(t: number) {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      const ox = reduced ? 0 : Math.sin(t / 2900) * 6, oy = reduced ? 0 : Math.cos(t / 3700) * 5;

      // Cahaya merah yang mengikuti kursor, di bawah pecahan
      if (light > 0.01) {
        const g = ctx.createRadialGradient(mx, my, 0, mx, my, 280);
        g.addColorStop(0, `rgba(255,130,140,${0.95 * light})`);
        g.addColorStop(0.4, `rgba(255,79,94,${0.4 * light})`);
        g.addColorStop(1, "rgba(255,79,94,0)");
        ctx.fillStyle = g;
        ctx.fillRect(mx - 280, my - 280, 560, 560);
      }

      ctx.translate(ox, oy);
      ctx.lineJoin = "round";
      for (const s of tris) {
        const e = s.e;
        const k = 1 - 0.27 * e, rot = s.spin * 0.07 * e;
        const cos = Math.cos(rot) * k, sin = Math.sin(rot) * k;
        ctx.beginPath();
        for (let i = 0; i < 6; i += 2) {
          const dx = s.p[i] - s.cx, dy = s.p[i + 1] - s.cy;
          const x = s.cx + dx * cos - dy * sin, y = s.cy + dx * sin + dy * cos;
          i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
        }
        ctx.closePath();
        const f = s.fill;
        ctx.fillStyle = e > 0.01
          ? `rgb(${f[0] + (OPEN[0] - f[0]) * e},${f[1] + (OPEN[1] - f[1]) * e},${f[2] + (OPEN[2] - f[2]) * e})`
          : `rgb(${f[0]},${f[1]},${f[2]})`;
        if (e > 0.04) { ctx.shadowColor = `rgba(255,79,94,${e})`; ctx.shadowBlur = 18 * e; }
        ctx.fill();
        ctx.shadowBlur = 0;
        ctx.strokeStyle = `rgba(255,${79 + 60 * e},${94 + 50 * e},${0.12 + 0.88 * e})`;
        ctx.lineWidth = 1 + 0.6 * e;
        ctx.stroke();
      }

      // Retakan yang menyala dan meredup sendiri
      ctx.lineWidth = 1.5;
      ctx.shadowColor = "#FF4F5E";
      ctx.shadowBlur = 8;
      for (const c of cracks) {
        const a = reduced ? 0.5 : 0.25 + 0.7 * (0.5 + 0.5 * Math.sin(t / 955 + c.phase));
        ctx.strokeStyle = `rgba(255,79,94,${a})`;
        ctx.beginPath(); ctx.moveTo(c.x1, c.y1); ctx.lineTo(c.x2, c.y2); ctx.stroke();
      }
      ctx.shadowBlur = 0;
    }

    const loop = (now: number) => {
      const dt = Math.min(0.05, (now - prev) / 1000);
      prev = now;
      for (const s of tris) if (s.e > 0) s.e = Math.max(0, s.e - dt / CLOSE_TIME);
      light = Math.max(0, light - dt * 0.8);
      draw(now);
      raf = requestAnimationFrame(loop);
    };

    resize();
    addEventListener("resize", resize);
    if (!reduced) {
      addEventListener("pointermove", move, { passive: true });
      document.documentElement.addEventListener("pointerleave", leave);
      raf = requestAnimationFrame(loop);
    }
    return () => {
      cancelAnimationFrame(raf);
      removeEventListener("resize", resize);
      removeEventListener("pointermove", move);
      document.documentElement.removeEventListener("pointerleave", leave);
    };
  }, []);

  return (
    <div className="shards" aria-hidden="true">
      <canvas ref={ref} />
    </div>
  );
}
