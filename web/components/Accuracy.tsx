"use client";
import { useEffect, useState } from "react";
import { loadMeta, type Meta } from "@/lib/model";

const NAMES: Record<string, string> = {
  "terpopuler per map": "Most picked on the map",
  "lama, tanpa pembaruan": "Old model, never updated",
  "lama, dilatih ulang": "Old model, retrained each event",
  baru: "VLR Agent",
};

export function Accuracy() {
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => { loadMeta().then(setMeta, () => {}); }, []);
  if (!meta?.akurasi) return <p className="muted">Loading the test results</p>;
  const rows = Object.entries(meta.akurasi);
  const best = Math.max(...rows.map(([, v]) => v.top3));
  return (
    <div className="table-wrap">
      <table className="acc">
        <thead><tr><th scope="col">Method</th><th scope="col">Top pick right</th><th scope="col">Right in top 3</th><th scope="col">Top 3, last slot</th></tr></thead>
        <tbody>
          {rows.map(([k, v]) => (
            <tr key={k} className={v.top3 === best ? "is-best" : ""}>
              <th scope="row">{NAMES[k] ?? k}</th>
              <td>{v.top1.toFixed(1)}%</td>
              <td><span className="acc-bar" style={{ ["--w" as string]: `${v.top3}%` }} />{v.top3.toFixed(1)}%</td>
              <td>{v.top3_sisa1.toFixed(1)}%</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
