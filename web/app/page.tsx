import { getDashboardData } from "@/lib/data";
import StatTiles from "@/components/StatTiles";
import StrengthChart from "@/components/StrengthChart";
import PRTabs from "@/components/PRTabs";
import RunCharts from "@/components/RunCharts";
import RunTable from "@/components/RunTable";
import ThemeToggle from "@/components/ThemeToggle";

// Always fetch fresh at request time so the dashboard reflects live tracker
// state (and picks up FITNESS_API_URL at runtime, not build time).
export const dynamic = "force-dynamic";

export default async function Page() {
  const { data, source } = await getDashboardData();

  return (
    <main className="wrap">
      <header className="top">
        <div className="title-wrap">
          <h1>Fitness Dashboard</h1>
          <p className="sub">
            <span className={`pill ${source === "live" ? "live" : ""}`}>
              {source === "live" ? "Live" : "Sample"}
            </span>
            <span>Updated {data.generated_at}</span>
          </p>
        </div>
        <div className="controls">
          <ThemeToggle />
        </div>
      </header>

      <section>
        <div className="section-head">
          <h2>Strength progression</h2>
          <p className="section-note">Heaviest working set per session. Dotted lines are goals.</p>
        </div>
        <StatTiles strength={data.strength} />
        <StrengthChart strength={data.strength} />
      </section>

      <section>
        <div className="section-head">
          <h2>Personal records</h2>
          <p className="section-note">Best set per exercise, grouped by session type.</p>
        </div>
        <PRTabs prs={data.prs} />
      </section>

      <section>
        <div className="section-head">
          <h2>Running</h2>
          <p className="section-note">
            Per-run pace and distance over time. Dotted lines are goals (7:41/km · 6.5&nbsp;km).
          </p>
        </div>
        <RunCharts runs={data.runs} />
      </section>

      <section>
        <div className="section-head">
          <h2>Run log</h2>
          <p className="section-note">Every logged run, most recent first.</p>
        </div>
        <RunTable rows={data.runs.table} />
      </section>
    </main>
  );
}
