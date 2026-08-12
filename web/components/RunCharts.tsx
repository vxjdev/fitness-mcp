"use client";

import type { RunsData } from "@/lib/types";
import { fmtKm, fmtPace, parseT } from "@/lib/format";
import LineChart from "./LineChart";

export default function RunCharts({ runs }: { runs: RunsData }) {
  return (
    <div className="charts-2">
      <div className="card">
        <div className="legend">
          <span className="key">
            <span className="swatch" style={{ background: "var(--s1)" }} />
            Pace (m:ss/km · lower is faster)
          </span>
        </div>
        <LineChart
          series={[
            {
              name: "",
              colorVar: "--s1",
              goal: runs.goals.pace_sec_per_km,
              points: runs.pace_series.map((p) => ({ t: parseT(p.date), y: p.pace_sec })),
            },
          ]}
          yTick={(v) => fmtPace(v)}
          yTip={(v) => `${fmtPace(v)}/km`}
          emptyText="No runs logged yet — goal pace shown"
        />
      </div>
      <div className="card">
        <div className="legend">
          <span className="key">
            <span className="swatch" style={{ background: "var(--s1)" }} />
            Distance per run (km)
          </span>
        </div>
        <LineChart
          series={[
            {
              name: "",
              colorVar: "--s1",
              goal: runs.goals.distance_km,
              points: runs.distance_series.map((p) => ({ t: parseT(p.date), y: p.distance_km })),
            },
          ]}
          yTick={(v) => `${Math.round(v * 10) / 10}`}
          yTip={(v) => fmtKm(v)}
          emptyText="No runs logged yet — goal distance shown"
          floorZero
        />
      </div>
    </div>
  );
}
