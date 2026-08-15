import type { DashboardData } from "./types";
import { sampleData } from "./sample";

export interface LoadResult {
  data: DashboardData;
  source: "live" | "sample";
  error?: string;
}

/**
 * Fetch the dashboard data server-side. The token stays on the server (never
 * shipped to the browser) and the request is uncached, so every page load
 * reflects the current tracker state.
 *
 * Set FITNESS_API_URL (e.g. https://fitness.vxjdev.com/api/dashboard-data) and,
 * if the API is token-gated, FITNESS_API_TOKEN. With neither set, the bundled
 * sample snapshot is used so the app renders out of the box.
 */
export async function getDashboardData(): Promise<LoadResult> {
  const url = process.env.FITNESS_API_URL;
  const token = process.env.FITNESS_API_TOKEN;

  if (!url) return { data: sampleData, source: "sample" };

  try {
    const res = await fetch(url, {
      headers: token ? { "X-Dashboard-Token": token } : undefined,
      cache: "no-store",
    });
    if (!res.ok) throw new Error(`Fitness API responded ${res.status}`);
    const data = (await res.json()) as DashboardData;
    return { data, source: "live" };
  } catch (err) {
    return {
      data: sampleData,
      source: "sample",
      error: err instanceof Error ? err.message : String(err),
    };
  }
}
