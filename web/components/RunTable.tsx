import type { RunRow } from "@/lib/types";
import { fmtKm, fmtPace, fmtDate, parseT, titleCase } from "@/lib/format";

export default function RunTable({ rows }: { rows: RunRow[] }) {
  const sorted = [...rows].sort((a, b) => b.date.localeCompare(a.date));

  if (!sorted.length) {
    return (
      <div className="card">
        <div className="empty">No runs logged yet.</div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th className="num">Week</th>
              <th>Type</th>
              <th className="num">Distance</th>
              <th className="num">Duration</th>
              <th className="num">Pace</th>
              <th>Notes</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((r, i) => (
              <tr key={r.id ?? i}>
                <td>{fmtDate(parseT(r.date))}</td>
                <td className="num">{r.week ?? "—"}</td>
                <td>{r.session_type ? titleCase(r.session_type) : "—"}</td>
                <td className="num">{r.distance_km != null ? fmtKm(r.distance_km) : "—"}</td>
                <td className="num">{r.duration_min != null ? `${r.duration_min} min` : "—"}</td>
                <td className="num">{r.avg_pace_sec_per_km ? `${fmtPace(r.avg_pace_sec_per_km)}/km` : "—"}</td>
                <td>{r.notes ?? ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
