import type { Agent, Evidence, ProComp, Role } from "./model";

export type Reason = { text: string; kind: "role" | "core" | "map" | "thin" };
export type Pick = {
  id: number; p: number; reasons: Reason[]; examples: ProComp[];
  together: { hit: number; of: number } | null; onMap: { hit: number; of: number };
};

const has = (c: ProComp, ids: number[]) => ids.every((i) => c[6].includes(i));

export function explain(id: number, picks: number[], p: number, agents: Agent[], ev: Evidence, mapName: string): Pick {
  const comps = ev.komposisi;
  const onMap = { hit: comps.filter((c) => c[6].includes(id)).length, of: comps.length };
  const withCore = picks.length ? comps.filter((c) => has(c, picks)) : [];
  const together = picks.length && withCore.length >= 3
    ? { hit: withCore.filter((c) => c[6].includes(id)).length, of: withCore.length } : null;
  const reasons: Reason[] = [];

  const role = agents[id].peran;
  const count = (r: Role) => picks.filter((i) => agents[i].peran === r).length;
  if (picks.length >= 2 && count(role) === 0) reasons.push({ kind: "role", text: `Your lineup has no ${role} yet.` });
  if (together && together.hit > 0) {
    reasons.push({ kind: "core", text: `Picked in ${together.hit} of ${together.of} recent pro lineups that share your picks.` });
  }
  if (onMap.of > 0) {
    reasons.push({ kind: "map", text: `On ${onMap.hit} of ${onMap.of} pro teams on ${mapName} in recent months.` });
  }
  if (onMap.hit < 5) reasons.push({ kind: "thin", text: "Little recent pro data, so treat this pick with care." });

  const pool = (picks.length ? withCore : comps).filter((c) => c[6].includes(id));
  return { id, p, reasons, examples: pool.slice(0, 3), together, onMap };
}
