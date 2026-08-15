export interface StrengthPoint {
  date: string;
  weight: number;
}

export interface StrengthData {
  goals: Record<string, number>;
  series: Record<string, StrengthPoint[]>;
}

export interface PRRecord {
  exercise: string;
  best_weight: number;
  best_reps: number | null;
  est_1rm: number | null;
  last_date: string;
  assisted: boolean;
}

export interface RunRow {
  id?: number;
  date: string;
  week: number | null;
  session_type: string | null;
  distance_km: number | null;
  duration_min: number | null;
  avg_pace_sec_per_km: number | null;
  notes: string | null;
}

export interface RunsData {
  goals: { pace_sec_per_km: number; distance_km: number };
  pace_series: { date: string; pace_sec: number }[];
  distance_series: { date: string; distance_km: number }[];
  table: RunRow[];
}

export interface DashboardData {
  generated_at: string;
  strength: StrengthData;
  prs: Record<string, PRRecord[]>;
  runs: RunsData;
}
