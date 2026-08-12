export const fmtKg = (v: number): string => `${v % 1 ? v.toFixed(1) : v}kg`;

export const fmtKm = (v: number): string => `${v % 1 ? v.toFixed(1) : v} km`;

export const fmtPace = (secs: number): string => {
  const s = Math.round(secs);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
};

export const parseT = (d: string): number => new Date(d + "T00:00:00").getTime();

export const fmtDate = (t: number): string =>
  new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short" });

export const titleCase = (s: string): string => s.replace(/_/g, " ");
