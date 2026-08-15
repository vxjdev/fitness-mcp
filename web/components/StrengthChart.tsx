"use client";

import type { StrengthData } from "@/lib/types";
import { fmtKg, parseT } from "@/lib/format";
import LineChart, { type ChartSeries } from "./LineChart";

const LIFTS = [
  { key: "bench_press", name: "Bench", colorVar: "--s1" },
  { key: "deadlift", name: "Deadlift", colorVar: "--s2" },
  { key: "squat", name: "Squat", colorVar: "--s3" },
];

export default function StrengthChart({ strength }: { strength: StrengthData }) {
  const series: ChartSeries[] = LIFTS.map((l) => ({
    name: l.name,
    colorVar: l.colorVar,
    goal: strength.goals[l.key],
    points: (strength.series[l.key] ?? []).map((p) => ({ t: parseT(p.date), y: p.weight })),
  }));

  return (
    <div className="card">
      <div className="legend">
        {LIFTS.map((l) => (
          <span className="key" key={l.key}>
            <span className="swatch" style={{ background: `var(${l.colorVar})` }} />
            {l.name}
          </span>
        ))}
        <span className="key">
          <span className="dash" />
          goal
        </span>
      </div>
      <LineChart
        series={series}
        yTick={(v) => `${Math.round(v)}`}
        yTip={(v) => fmtKg(v)}
        emptyText="No lifts logged yet"
      />
    </div>
  );
}
