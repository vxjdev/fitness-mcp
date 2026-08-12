import type { DashboardData } from "./types";

// A real snapshot of the tracker, used when FITNESS_API_URL is not configured
// (local preview / offline dev). In production the app fetches live data.
export const sampleData: DashboardData = {
  generated_at: "2026-08-12",
  strength: {
    goals: { bench_press: 80, deadlift: 150, squat: 100 },
    series: {
      bench_press: [
        { date: "2026-07-06", weight: 35 },
        { date: "2026-07-13", weight: 37.5 },
        { date: "2026-07-23", weight: 37.5 },
        { date: "2026-08-10", weight: 35 },
      ],
      deadlift: [
        { date: "2026-07-07", weight: 75 },
        { date: "2026-07-14", weight: 75 },
        { date: "2026-08-11", weight: 75 },
      ],
      squat: [
        { date: "2026-07-09", weight: 50 },
        { date: "2026-07-16", weight: 50 },
      ],
    },
  },
  prs: {
    push: [
      { exercise: "bench_press", best_weight: 37.5, best_reps: 6, est_1rm: 45.0, last_date: "2026-08-10", assisted: false },
      { exercise: "dumbbell_shoulder_press", best_weight: 10, best_reps: 10, est_1rm: 13.3, last_date: "2026-08-10", assisted: false },
      { exercise: "incline_dumbbell_press", best_weight: 8, best_reps: 12, est_1rm: 11.2, last_date: "2026-07-06", assisted: false },
      { exercise: "incline_press", best_weight: 10, best_reps: 12, est_1rm: 14.0, last_date: "2026-08-10", assisted: false },
      { exercise: "lateral_raise", best_weight: 8, best_reps: 12, est_1rm: 11.2, last_date: "2026-08-10", assisted: false },
      { exercise: "tricep_pushdown", best_weight: 8.75, best_reps: 12, est_1rm: 12.2, last_date: "2026-08-10", assisted: false },
    ],
    pull: [
      { exercise: "assisted_pull_up", best_weight: 40, best_reps: 8, est_1rm: null, last_date: "2026-07-05", assisted: true },
      { exercise: "bicep_curl", best_weight: 7.5, best_reps: 10, est_1rm: 10.0, last_date: "2026-08-11", assisted: false },
      { exercise: "cable_row", best_weight: 30, best_reps: 10, est_1rm: 40.0, last_date: "2026-08-11", assisted: false },
      { exercise: "deadlift", best_weight: 75, best_reps: 6, est_1rm: 90.0, last_date: "2026-08-11", assisted: false },
      { exercise: "face_pull", best_weight: 13.75, best_reps: 15, est_1rm: 20.6, last_date: "2026-08-11", assisted: false },
      { exercise: "lat_pulldown", best_weight: 40, best_reps: 8, est_1rm: 50.7, last_date: "2026-08-11", assisted: false },
    ],
    legs: [
      { exercise: "calf_raise", best_weight: 45, best_reps: 12, est_1rm: 63.0, last_date: "2026-07-09", assisted: false },
      { exercise: "leg_curl", best_weight: 32, best_reps: 12, est_1rm: 44.8, last_date: "2026-07-16", assisted: false },
      { exercise: "leg_press", best_weight: 50, best_reps: 12, est_1rm: 70.0, last_date: "2026-07-09", assisted: false },
      { exercise: "rdl", best_weight: 50, best_reps: 10, est_1rm: 66.7, last_date: "2026-07-09", assisted: false },
      { exercise: "seated_leg_curl", best_weight: 32, best_reps: 12, est_1rm: 44.8, last_date: "2026-07-09", assisted: false },
      { exercise: "squat", best_weight: 50, best_reps: 6, est_1rm: 60.0, last_date: "2026-07-16", assisted: false },
    ],
  },
  runs: {
    goals: { pace_sec_per_km: 461, distance_km: 6.5 },
    pace_series: [],
    distance_series: [],
    table: [],
  },
};
