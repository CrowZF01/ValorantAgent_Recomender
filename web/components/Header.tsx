"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { loadMeta, type Meta } from "@/lib/model";
import { initMusic, onSound, setSound, soundOn } from "./sound";

function ago(iso: string) {
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 864e5);
  return days <= 0 ? "today" : days === 1 ? "yesterday" : `${days} days ago`;
}

export function Header() {
  const path = usePathname();
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => { loadMeta().then(setMeta, () => {}); }, []);
  const [sound, setSoundState] = useState(true);
  useEffect(() => { setSoundState(soundOn()); return onSound(setSoundState); }, []);
  useEffect(() => initMusic(), []);
  const link = (href: string, label: string) => {
    const on = path === href || (href !== "/" && path.startsWith(href));
    return <Link href={href} className={`nav-link${on ? " is-on" : ""}`} aria-current={on ? "page" : undefined}>{label}</Link>;
  };
  return (
    <header className="top pass">
      <Link href="/" className="brand" aria-label="VLR Agent, draft">
        <span className="brand-mark">
          <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 4h5l4 9 4-9h5l-7 16h-4z" fill="currentColor" /></svg>
        </span>
        VLR Agent
      </Link>
      <nav className="nav">{link("/", "Draft")}{link("/how/", "How it works")}</nav>
      {meta && (
        <p className="status">
          <span className="pulse" aria-hidden="true" />
          <span>Updated {ago(meta.dibuat)}<span className="status-long"> with {meta.turnamen_terakhir.join(", ").replace(/^Valorant /, "")}</span></span>
        </p>
      )}
      <button className={`icon-btn${sound ? "" : " is-muted"}`} onClick={() => setSound(!sound)} aria-pressed={sound}
        aria-label={sound ? "Turn sound off" : "Turn sound on"} title={sound ? "Sound on" : "Sound off"}>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M11 5 6 9H3v6h3l5 4V5z" fill="currentColor" />
          {sound ? <><path d="M15.5 8.5a5 5 0 0 1 0 7" /><path d="M18.5 5.5a9 9 0 0 1 0 13" /></> : <><path d="m16 9 5 6" /><path d="m21 9-5 6" /></>}
        </svg>
      </button>
      <a className="icon-btn" href="https://github.com/CrowZF01/ValorantAgent_Recomender" aria-label="Source code on GitHub">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-3.2 19.5c.5.1.7-.2.7-.5v-1.7c-2.8.6-3.4-1.3-3.4-1.3-.5-1.2-1.1-1.5-1.1-1.5-.9-.6.1-.6.1-.6 1 .1 1.5 1 1.5 1 .9 1.6 2.4 1.1 3 .9.1-.7.4-1.1.6-1.4-2.2-.3-4.6-1.1-4.6-5a3.9 3.9 0 0 1 1-2.7 3.6 3.6 0 0 1 .1-2.7s.8-.3 2.8 1a9.6 9.6 0 0 1 5 0c1.9-1.3 2.8-1 2.8-1 .5 1.4.2 2.4.1 2.7a3.9 3.9 0 0 1 1 2.7c0 3.9-2.4 4.7-4.6 5 .4.3.7.9.7 1.9V21c0 .3.2.6.7.5A10 10 0 0 0 12 2z" /></svg>
      </a>
    </header>
  );
}
