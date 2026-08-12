"use client";

import { useState } from "react";
import type { PRRecord } from "@/lib/types";
import { fmtKg, fmtDate, parseT, titleCase } from "@/lib/format";

const DAY_ORDER = ["push", "pull", "legs", "full_body"];

export default function PRTabs({ prs }: { prs: Record<string, PRRecord[]> }) {
  const present = Object.keys(prs);
  const ordered = DAY_ORDER.filter((d) => present.includes(d)).concat(
    present.filter((d) => !DAY_ORDER.includes(d))
  );
  const [active, setActive] = useState(ordered[0] ?? "");
  const rows = prs[active] ?? [];

  if (!ordered.length) {
    return (
      <div className="card">
        <div className="empty">No workouts logged yet.</div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="tabs" role="tablist">
        {ordered.map((day) => (
          <button
            key={day}
            className="tab"
            role="tab"
            aria-selected={active === day}
            onClick={() => setActive(day)}
          >
            {titleCase(day)}
          </button>
        ))}
      </div>
      <div className="table-scroll">
        {rows.length ? (
          <table>
            <thead>
              <tr>
                <th>Exercise</th>
                <th className="num">Best weight</th>
                <th className="num">Reps</th>
                <th className="num">Est. 1RM</th>
                <th className="num">Last done</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.exercise}>
                  <td className="ex">
                    {titleCase(r.exercise)}
                    {r.assisted && <span className="tag">assist</span>}
                  </td>
                  <td className="num">{fmtKg(r.best_weight)}</td>
                  <td className="num">{r.best_reps ?? "—"}</td>
                  <td className="num">{r.est_1rm != null ? fmtKg(r.est_1rm) : "—"}</td>
                  <td className="num">{fmtDate(parseT(r.last_date))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="empty">No exercises logged for this session type.</div>
        )}
      </div>
    </div>
  );
}
