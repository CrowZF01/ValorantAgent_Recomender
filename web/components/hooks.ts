"use client";
import { useEffect, useState, type PointerEvent } from "react";

export function useReducedMotion() {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    const q = matchMedia("(prefers-reduced-motion: reduce)");
    const on = () => setReduced(q.matches);
    on();
    q.addEventListener("change", on);
    return () => q.removeEventListener("change", on);
  }, []);
  return reduced;
}

/** Lingkaran yang memancar dari titik klik. */
export function ripple(e: PointerEvent<HTMLElement>) {
  const el = e.currentTarget;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const r = el.getBoundingClientRect();
  const dot = document.createElement("span");
  dot.className = "ripple";
  dot.style.left = `${e.clientX - r.left}px`;
  dot.style.top = `${e.clientY - r.top}px`;
  el.appendChild(dot);
  dot.addEventListener("animationend", () => dot.remove());
}

/** Kartu sedikit miring ke arah kursor. */
export function tilt(e: PointerEvent<HTMLElement>) {
  if (e.pointerType !== "mouse") return;
  const el = e.currentTarget;
  const r = el.getBoundingClientRect();
  el.style.setProperty("--tx", `${((e.clientY - r.top) / r.height - 0.5) * -10}deg`);
  el.style.setProperty("--ty", `${((e.clientX - r.left) / r.width - 0.5) * 12}deg`);
  el.style.setProperty("--mx", `${e.clientX - r.left}px`);
  el.style.setProperty("--my", `${e.clientY - r.top}px`);
}

export function untilt(e: PointerEvent<HTMLElement>) {
  e.currentTarget.style.setProperty("--tx", "0deg");
  e.currentTarget.style.setProperty("--ty", "0deg");
}
