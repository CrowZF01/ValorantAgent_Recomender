"use client";
import { AnimatePresence, LayoutGroup, motion } from "motion/react";
import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties, type PointerEvent } from "react";
import { displayName, loadMap, loadMeta, ROLES, scores, type Evidence, type Meta, type Role } from "@/lib/model";
import { explain } from "@/lib/reasons";
import { ripple, useReducedMotion } from "./hooks";
import { sfx } from "./sound";

const SNAP = { type: "spring", stiffness: 520, damping: 34, mass: 0.8 } as const;
const EASE = [0.2, 0.8, 0.2, 1] as const;
const ROLE_COLOR: Record<Role, string> = { Duelist: "#F59E5B", Initiator: "#5FD0A0", Controller: "#9AA8FF", Sentinel: "#4CC6DD" };
const icon = (n: string) => `/img/icons/${n}.webp`;
const portrait = (n: string) => `/img/portraits/${n}.webp`;
const mapArt = (f: string) => `/img/maps/${f}.webp`;
const mapThumb = (f: string) => `/img/maps/thumb/${f}.webp`;

function listNames(names: string[]) {
  if (names.length < 2) return names.join("");
  return `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

export function Draft() {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [map, setMap] = useState<string>("");
  const [picks, setPicks] = useState<number[]>([]);
  const [role, setRole] = useState<Role | "All">("All");
  const [data, setData] = useState<{ file: string; bytes: Uint8Array; ev: Evidence } | null>(null);
  const [filling, setFilling] = useState(false);
  const [focus, setFocus] = useState(0);
  const [copied, setCopied] = useState(false);
  const reduced = useReducedMotion();
  const fillTimer = useRef<number>(0);
  const tag = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    loadMeta().then((m) => {
      setMeta(m);
      const q = new URLSearchParams(location.search);
      const files = m.map.map((x) => x.file);
      const fromUrl = q.get("map");
      setMap(fromUrl && files.includes(fromUrl) ? fromUrl : (m.map.find((x) => x.aktif) ?? m.map[0]).file);
      const ids = (q.get("agents") ?? "").split(",").map((n) => m.agent.findIndex((a) => a.nama === n)).filter((i) => i >= 0);
      setPicks([...new Set(ids)].slice(0, 5));
    }, (e) => setError(String(e.message ?? e)));
  }, []);

  useEffect(() => {
    if (!map) return;
    let live = true;
    loadMap(map).then(([bytes, ev]) => live && setData({ file: map, bytes, ev }), () => live && setError("Could not load this map. Check your connection and reload."));
    return () => { live = false; };
  }, [map]);

  useEffect(() => {
    if (!meta || !map) return;
    const q = new URLSearchParams({ map });
    if (picks.length) q.set("agents", picks.map((i) => meta.agent[i].nama).join(","));
    history.replaceState(null, "", `?${q}`);
  }, [meta, map, picks]);

  const ready = meta && data && data.file === map;
  const mapInfo = meta?.map.find((m) => m.file === map);
  const recs = useMemo(() => {
    if (!ready || picks.length >= 5) return [];
    const p = scores(data.bytes, picks, meta.agent.length, meta.skala);
    return p.map((v, id) => ({ id, v })).sort((a, b) => b.v - a.v).slice(0, 3)
      .map(({ id, v }) => explain(id, picks, v, meta.agent, data.ev, mapInfo!.nama));
  }, [ready, data, picks, meta, mapInfo]);
  useEffect(() => setFocus(0), [recs]);

  const pick = useCallback((id: number) => {
    if (picks.includes(id)) { sfx.remove(); setPicks(picks.filter((x) => x !== id)); return; }
    if (picks.length >= 5) return;
    sfx.lock();
    setPicks([...picks, id]);
  }, [picks]);

  const complete = () => {
    if (!ready || filling) return;
    setFilling(true);
    let cur = picks;
    const step = () => {
      if (cur.length >= 5) { setFilling(false); return; }
      const p = scores(data.bytes, cur, meta.agent.length, meta.skala);
      cur = [...cur, p.indexOf(Math.max(...p))];
      sfx.lock();
      setPicks(cur);
      fillTimer.current = window.setTimeout(step, reduced ? 0 : 320);
    };
    step();
  };
  useEffect(() => () => clearTimeout(fillTimer.current), []);

  const share = async () => {
    try { await navigator.clipboard.writeText(location.href); setCopied(true); setTimeout(() => setCopied(false), 1600); } catch { /* izin ditolak */ }
  };

  // Label kecil yang mengikuti kursor di atas tile agent
  const tagShow = (text: string) => (e: PointerEvent<HTMLElement>) => {
    if (e.pointerType !== "mouse" || !tag.current) return;
    sfx.hover();
    tag.current.textContent = text;
    tag.current.classList.add("is-on");
    tagMove(e);
  };
  const tagMove = (e: PointerEvent<HTMLElement>) => {
    tag.current?.style.setProperty("transform", `translate(${e.clientX + 14}px, ${e.clientY + 16}px)`);
  };
  const tagHide = () => tag.current?.classList.remove("is-on");

  if (error) return <p className="notice" role="alert">{error}</p>;
  if (!meta || !mapInfo) return <div className="loading" aria-live="polite">Loading the pro draft data</div>;

  const agents = meta.agent;
  const shown = agents.map((a, id) => ({ ...a, id })).filter((a) => role === "All" || a.peran === role);
  const rankOf = new Map(recs.map((r, i) => [r.id, i + 1]));
  const cur = recs[focus] ?? recs[0];
  const curAgent = cur ? agents[cur.id] : null;
  const pickedNames = picks.map((i) => displayName(agents[i].nama));
  const lead = picks.length >= 5 ? `Your lineup on ${mapInfo.nama} is complete:`
    : picks.length ? `Your lineup on ${mapInfo.nama} has ${listNames(pickedNames)}. Pro teams picked next:`
    : `No agents yet. Pro teams on ${mapInfo.nama} picked first:`;
  const last = cur?.examples[0];

  return (
    <LayoutGroup>
      <nav className="maps" aria-label="Map">
        {meta.map.map((m) => {
          const on = m.file === map;
          return (
            <button key={m.file} className={`map-card${on ? " is-on" : ""}${m.aktif ? "" : " is-off"}`}
              aria-pressed={on} onPointerEnter={sfx.hover} onPointerDown={ripple} onClick={() => { if (m.file !== map) sfx.map(); setMap(m.file); }}
              title={m.aktif ? `${m.komposisi.toLocaleString()} pro lineups` : "Not in the current pro map pool"}>
              <img src={mapThumb(m.file)} alt="" loading="lazy" onError={(e) => { e.currentTarget.style.visibility = "hidden"; }} />
              <span className="map-label">{m.nama}</span>
              {!m.aktif && <span className="map-off">Off pool</span>}
              {on && <motion.span layoutId="map-ink" className="map-ink" transition={SNAP} />}
            </button>
          );
        })}
      </nav>

      <section className={`hero${picks.length >= 5 ? " is-full-team" : ""}`} aria-label={`Best next pick on ${mapInfo.nama}`}>
        <AnimatePresence initial={false}>
          <motion.img key={map} className="hero-map" src={mapArt(map)} alt="" onError={(e) => { e.currentTarget.style.visibility = "hidden"; }}
            initial={reduced ? false : { opacity: 0, scale: 1.04 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }}
            transition={{ duration: 0.6, ease: EASE }} />
        </AnimatePresence>
        <div className="hero-shade" />
        <AnimatePresence initial={false} mode="popLayout">
          <motion.p key={mapInfo.nama} className="hero-word" aria-hidden="true" style={{ "--wlen": mapInfo.nama.length } as CSSProperties}
            initial={reduced ? false : { opacity: 0, y: -30 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 30 }}
            transition={{ duration: 0.5, ease: EASE }}>{mapInfo.nama}</motion.p>
        </AnimatePresence>
        <AnimatePresence initial={false}>
          {curAgent && picks.length < 5 && (
            <motion.img key={curAgent.nama} className="hero-portrait" src={portrait(curAgent.nama)} alt=""
              initial={reduced ? false : { opacity: 0, x: 40 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -30 }}
              transition={{ duration: 0.45, ease: EASE }} />
          )}
        </AnimatePresence>

        {picks.length >= 5 && (
          <ol className="hero-team" aria-label={`Your lineup on ${mapInfo.nama}`}>
            {picks.map((id, i) => {
              const a = agents[id];
              return (
                <motion.li key={id} style={{ "--role": ROLE_COLOR[a.peran], "--z": i === 2 ? 5 : 4 - Math.abs(i - 2) } as CSSProperties}
                  initial={reduced ? false : { opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5, ease: EASE, delay: reduced ? 0 : i * 0.08 }}>
                  <img src={portrait(a.nama)} alt="" />
                  <span className="hero-team-label"><b>{displayName(a.nama)}</b><small>{a.peran}</small></span>
                </motion.li>
              );
            })}
          </ol>
        )}
        <div className={`hero-body${picks.length >= 5 ? " is-full" : ""}`}>
          <p className="hero-lead">{lead}</p>
          {!mapInfo.aktif && <p className="pool-note">{mapInfo.nama} is out of the pro map pool, so these picks rely on older games.</p>}
          {!ready ? <p className="muted">Loading {mapInfo.nama}</p> : picks.length >= 5 ? (
<p className="hero-done">Click an agent in your lineup to swap it out, or copy the link to share this lineup.</p>
          ) : (
            <>
              <ol className="ranks">
                {recs.map((r, i) => {
                  const a = agents[r.id];
                  return (
                    <li key={r.id}>
                      <button className={`rank-row${i === focus ? " is-on" : ""}`} style={{ "--role": ROLE_COLOR[a.peran] } as CSSProperties}
                        onPointerEnter={sfx.hover} onPointerDown={ripple} onClick={() => { if (i !== focus) sfx.click(); setFocus(i); }}
                        aria-pressed={i === focus}
                        aria-label={`Show ${displayName(a.nama)}, ranked ${i + 1}, ${Math.round(r.p * 100)} percent`}>
                        <span className="rank-n">{i + 1}</span>
                        <span className="rank-name" style={{ "--len": displayName(a.nama).length } as CSSProperties}>{displayName(a.nama)}</span>
                        {i === focus && <span className="rank-role">{a.peran}</span>}
                        <span className="rank-pct">{Math.round(r.p * 100)}%</span>
                      </button>
                    </li>
                  );
                })}
              </ol>
              {cur && (
                <ul className="reasons">
                  {cur.reasons.map((x) => <li key={x.text} className={`reason reason-${x.kind}`}>{x.text}</li>)}
                  {last && <li>Last seen: {last[0]} {last[2]}–{last[3]} {last[1]}, {data!.ev.turnamen[last[4]]}</li>}
                </ul>
              )}
            </>
          )}
          <div className="hero-actions">
            {cur && curAgent && (
              <button className="btn btn-main" onPointerDown={ripple} onClick={() => pick(cur.id)}>Lock in {displayName(curAgent.nama)}</button>
            )}
            <button className="btn btn-line" onPointerDown={ripple} onClick={complete} disabled={!ready || picks.length >= 5 || filling}>Complete the lineup</button>
          </div>
          <p className="fine">The percentage is how often pro teams picked that agent next. It is not a win rate.</p>
        </div>
      </section>

      <section className="lineup" aria-label="Your lineup">
        <h2>Your lineup</h2>
        <ol className="slots">
          {Array.from({ length: 5 }, (_, s) => {
            const id = picks[s];
            if (id === undefined) {
              const next = s === picks.length;
              return <li key={s} className={`slot slot-empty${next ? " is-next" : ""}`}>{next && <><span className="slot-plus">+</span>Next pick</>}</li>;
            }
            const a = agents[id];
            return (
              <li key={s} className="slot">
                <button className="slot-agent" style={{ "--role": ROLE_COLOR[a.peran] } as CSSProperties}
                  onPointerDown={ripple} onClick={() => pick(id)} aria-label={`Remove ${displayName(a.nama)}`}>
                  <motion.img layoutId={`icon-${id}`} transition={SNAP} src={icon(a.nama)} alt="" />
                  <span><b>{displayName(a.nama)}</b><small>{a.peran}</small></span>
                </button>
              </li>
            );
          })}
        </ol>
        <div className="lineup-actions">
          <button className="btn btn-ghost" onPointerDown={ripple} onClick={() => { sfx.remove(); setPicks([]); }} disabled={!picks.length}>Clear</button>
          <button className="btn btn-ghost" onPointerDown={ripple} onClick={() => { sfx.click(); void share(); }}>{copied ? "Link copied" : "Copy link"}</button>
        </div>
      </section>

      <section className="pool" aria-label="Agents">
        <div className="pool-head">
          <div className="filters" role="group" aria-label="Filter by role">
            {(["All", ...ROLES] as const).map((r) => (
              <button key={r} className={`filter${role === r ? " is-on" : ""}`} aria-pressed={role === r}
                style={r === "All" ? undefined : ({ "--role": ROLE_COLOR[r] } as CSSProperties)}
                onPointerDown={ripple} onClick={() => { sfx.click(); setRole(r); }}>{r}</button>
            ))}
          </div>
          <p className="muted">Numbers on a portrait match the ranked picks above.</p>
        </div>
        <ul className="grid">
          {shown.map((a) => {
            const on = picks.includes(a.id);
            const full = !on && picks.length >= 5;
            const rank = rankOf.get(a.id);
            const name = displayName(a.nama);
            return (
              <motion.li layout="position" key={a.id} transition={SNAP}>
                <motion.button className={`tile${on ? " is-picked" : ""}${rank === 1 ? " is-top" : ""}`} disabled={full}
                  style={{ "--role": ROLE_COLOR[a.peran] } as CSSProperties}
                  onPointerEnter={tagShow(on ? "Remove" : "Lock in")} onPointerMove={tagMove} onPointerLeave={tagHide}
                  onPointerDown={ripple} onClick={() => { pick(a.id); tagHide(); }}
                  whileTap={reduced ? undefined : { scale: 0.94 }}
                  aria-label={on ? `Remove ${name}` : `Add ${name}, ${a.peran}`}>
                  <span className="tile-art">
                    {on ? <img src={icon(a.nama)} alt="" /> : <motion.img layoutId={`icon-${a.id}`} transition={SNAP} src={icon(a.nama)} alt="" />}
                  </span>
                  <span className="tile-name">{name}</span>
                  {rank && !on && <span className="tile-rank">{rank}</span>}
                  {on && <span className="tile-in">In lineup</span>}
                </motion.button>
              </motion.li>
            );
          })}
        </ul>
      </section>
      <span className="cursor-tag" ref={tag} aria-hidden="true" />
    </LayoutGroup>
  );
}
