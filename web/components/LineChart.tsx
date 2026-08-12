"use client";

import { useMemo, useRef, useState } from "react";
import { fmtDate } from "@/lib/format";

export interface ChartPoint {
  t: number;
  y: number;
}
export interface ChartSeries {
  name: string;
  colorVar: string; // e.g. "--s1"
  points: ChartPoint[];
  goal?: number | null;
}
interface Props {
  series: ChartSeries[];
  yTick: (v: number) => string;
  yTip: (v: number) => string;
  emptyText?: string;
  floorZero?: boolean;
}

const W = 760;
const H = 360;
const M = { t: 22, r: 68, b: 34, l: 54 };
const IW = W - M.l - M.r;
const IH = H - M.t - M.b;

function niceTicks(min: number, max: number, count = 5): number[] {
  const span = max - min || 1;
  const step0 = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const n = step0 / mag;
  const step = (n < 1.5 ? 1 : n < 3 ? 2 : n < 7 ? 5 : 10) * mag;
  const out: number[] = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) {
    out.push(Math.round(v * 1000) / 1000);
  }
  return out;
}

interface Hover {
  t: number;
  left: number;
  top: number;
  rows: { name: string; color: string; label: string }[];
}

export default function LineChart({ series, yTick, yTip, emptyText, floorZero }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [hover, setHover] = useState<Hover | null>(null);

  const geom = useMemo(() => {
    const allPts = series.flatMap((s) => s.points);
    const goals = series.map((s) => s.goal).filter((v): v is number => v != null);
    const hasData = allPts.length > 0;

    let yMin: number;
    let yMax: number;
    if (!hasData && goals.length) {
      yMin = Math.min(...goals) * 0.82;
      yMax = Math.max(...goals) * 1.18;
    } else {
      const vals = allPts.map((p) => p.y).concat(goals);
      yMin = Math.min(...vals);
      yMax = Math.max(...vals);
      if (!isFinite(yMin)) {
        yMin = 0;
        yMax = 1;
      }
      if (yMin === yMax) {
        const e = Math.max(1, Math.abs(yMin) * 0.1);
        yMin -= e;
        yMax += e;
      }
      const pad = (yMax - yMin) * 0.12;
      yMin -= pad;
      yMax += pad;
    }
    if (floorZero && yMin < 0) yMin = 0;

    let tMin = hasData ? Math.min(...allPts.map((p) => p.t)) : Date.now() - 6.048e8;
    let tMax = hasData ? Math.max(...allPts.map((p) => p.t)) : Date.now();
    if (tMin === tMax) {
      tMin -= 4.32e8;
      tMax += 4.32e8;
    }

    const X = (t: number) => M.l + (tMax === tMin ? IW / 2 : ((t - tMin) / (tMax - tMin)) * IW);
    const Y = (v: number) => M.t + (1 - (v - yMin) / (yMax - yMin)) * IH;
    const times = [...new Set(allPts.map((p) => p.t))].sort((a, b) => a - b);

    return { hasData, yMin, yMax, tMin, tMax, X, Y, times, ticks: niceTicks(yMin, yMax, 5) };
  }, [series, floorZero]);

  const { hasData, tMin, tMax, X, Y, times, ticks } = geom;

  function onMove(evt: React.MouseEvent<SVGSVGElement>) {
    if (!times.length || !svgRef.current) return;
    const svg = svgRef.current;
    const pt = svg.createSVGPoint();
    pt.x = evt.clientX;
    pt.y = evt.clientY;
    const ctm = svg.getScreenCTM();
    if (!ctm) return;
    const u = pt.matrixTransform(ctm.inverse());
    let best = times[0];
    for (const t of times) {
      if (Math.abs(X(t) - u.x) < Math.abs(X(best) - u.x)) best = t;
    }
    const rows: Hover["rows"] = [];
    const root = getComputedStyle(document.documentElement);
    for (const s of series) {
      const p = s.points.find((p) => p.t === best);
      if (!p) continue;
      rows.push({
        name: s.name,
        color: root.getPropertyValue(s.colorVar).trim(),
        label: yTip(p.y),
      });
    }
    if (!rows.length) {
      setHover(null);
      return;
    }
    const rect = svg.getBoundingClientRect();
    setHover({
      t: best,
      left: (X(best) / W) * rect.width,
      top: ((M.t + 6) / H) * rect.height,
      rows,
    });
  }

  return (
    <div className="chart-holder">
      <svg
        ref={svgRef}
        className="chart"
        viewBox={`0 0 ${W} ${H}`}
        preserveAspectRatio="xMidYMid meet"
        onMouseMove={onMove}
        onMouseLeave={() => setHover(null)}
      >
        {/* gridlines + y ticks */}
        {ticks.map((tk) => (
          <g key={tk}>
            <line x1={M.l} y1={Y(tk)} x2={M.l + IW} y2={Y(tk)} stroke="var(--grid)" strokeWidth={1} />
            <text
              x={M.l - 10}
              y={Y(tk) + 4}
              textAnchor="end"
              fill="var(--muted)"
              fontSize={11.5}
              style={{ fontVariantNumeric: "tabular-nums" }}
            >
              {yTick(tk)}
            </text>
          </g>
        ))}
        <line x1={M.l} y1={M.t + IH} x2={M.l + IW} y2={M.t + IH} stroke="var(--axis)" strokeWidth={1} />

        {/* x ticks */}
        {Array.from({ length: 5 }).map((_, i) => {
          const t = tMin + ((tMax - tMin) * i) / 4;
          return (
            <text key={i} x={X(t)} y={H - 12} textAnchor="middle" fill="var(--muted)" fontSize={11.5}>
              {fmtDate(t)}
            </text>
          );
        })}

        {/* goal lines */}
        {series.map((s) =>
          s.goal == null ? null : (
            <g key={`goal-${s.name}`}>
              <line
                x1={M.l}
                y1={Y(s.goal)}
                x2={M.l + IW}
                y2={Y(s.goal)}
                stroke={`var(${s.colorVar})`}
                strokeWidth={2}
                strokeDasharray="2 5"
                strokeLinecap="round"
                opacity={0.9}
              />
              <text x={M.l + IW + 6} y={Y(s.goal) + 4} fill="var(--muted)" fontSize={11}>
                goal {yTick(s.goal)}
              </text>
            </g>
          )
        )}

        {/* series lines + end markers */}
        {series.map((s) => {
          if (!s.points.length) return null;
          const pts = [...s.points].sort((a, b) => a.t - b.t);
          const last = pts[pts.length - 1];
          const d = pts.map((p, i) => `${i ? "L" : "M"}${X(p.t).toFixed(1)} ${Y(p.y).toFixed(1)}`).join(" ");
          const len = pathLength(pts, X, Y);
          const endX = X(last.t);
          const flip = endX + 12 > W - 8;
          return (
            <g key={s.name || "series"}>
              {pts.length > 1 && (
                <path
                  className="series-line"
                  d={d}
                  fill="none"
                  stroke={`var(${s.colorVar})`}
                  strokeWidth={2}
                  strokeLinejoin="round"
                  strokeLinecap="round"
                  style={{ ["--len" as string]: String(len) }}
                />
              )}
              <circle cx={endX} cy={Y(last.y)} r={6} fill="var(--surface-solid)" />
              <circle cx={endX} cy={Y(last.y)} r={4} fill={`var(${s.colorVar})`} />
              <text
                x={flip ? W - 8 : endX + 10}
                y={Y(last.y) + 4}
                textAnchor={flip ? "end" : "start"}
                fill="var(--text-2)"
                fontSize={11.5}
                fontWeight={600}
                style={{ fontVariantNumeric: "tabular-nums" }}
              >
                {yTick(last.y)}
              </text>
            </g>
          );
        })}

        {/* empty state */}
        {!hasData && (
          <text x={M.l + IW / 2} y={M.t + IH * 0.28} textAnchor="middle" fill="var(--muted)" fontSize={13}>
            {emptyText ?? "No data yet"}
          </text>
        )}

        {/* hover crosshair + points */}
        {hover && (
          <>
            <line x1={X(hover.t)} y1={M.t} x2={X(hover.t)} y2={M.t + IH} stroke="var(--axis)" strokeWidth={1} />
            {series.map((s) => {
              const p = s.points.find((p) => p.t === hover.t);
              return p ? (
                <circle
                  key={`h-${s.name}`}
                  cx={X(hover.t)}
                  cy={Y(p.y)}
                  r={4.5}
                  fill={`var(${s.colorVar})`}
                  stroke="var(--surface-solid)"
                  strokeWidth={2}
                />
              ) : null;
            })}
          </>
        )}
      </svg>

      {hover && (
        <div className="tooltip" style={{ left: hover.left, top: hover.top, opacity: 1 }}>
          <div className="tt-date">{fmtDate(hover.t)}</div>
          {hover.rows.map((r, i) => (
            <div className="tt-row" key={i}>
              <span className="tdot" style={{ background: r.color }} />
              {r.name && <span>{r.name}</span>}
              <b>{r.label}</b>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function pathLength(pts: ChartPoint[], X: (t: number) => number, Y: (v: number) => number): number {
  let len = 0;
  for (let i = 1; i < pts.length; i++) {
    len += Math.hypot(X(pts[i].t) - X(pts[i - 1].t), Y(pts[i].y) - Y(pts[i - 1].y));
  }
  return Math.ceil(len) + 4;
}
