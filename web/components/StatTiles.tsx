import type { StrengthData } from "@/lib/types";

const LIFTS = [
  { key: "bench_press", name: "Bench", colorVar: "--s1" },
  { key: "deadlift", name: "Deadlift", colorVar: "--s2" },
  { key: "squat", name: "Squat", colorVar: "--s3" },
];

export default function StatTiles({ strength }: { strength: StrengthData }) {
  return (
    <div className="tiles">
      {LIFTS.map((lift) => {
        const pts = strength.series[lift.key] ?? [];
        const best = pts.length ? Math.max(...pts.map((p) => p.weight)) : null;
        const goal = strength.goals[lift.key];
        const pct = best ? Math.min(100, Math.round((best / goal) * 100)) : 0;
        return (
          <div className="tile" key={lift.key}>
            <div className="label">
              <span className="dot" style={{ background: `var(${lift.colorVar})` }} />
              {lift.name}
            </div>
            <div className="value">
              {best ?? "—"}
              {best != null && <small>kg</small>}
            </div>
            <div className="goal">
              {pct}% of {goal}kg goal
            </div>
            <div className="meter">
              <i style={{ width: `${pct}%`, background: `var(${lift.colorVar})` }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}
