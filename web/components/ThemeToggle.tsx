"use client";

import { useEffect, useState } from "react";

type Mode = "auto" | "light" | "dark";
const MODES: Mode[] = ["auto", "light", "dark"];
const ICON: Record<Mode, string> = { auto: "◐", light: "☀", dark: "☾" };

export default function ThemeToggle() {
  const [mode, setMode] = useState<Mode>("auto");

  useEffect(() => {
    const saved = (localStorage.getItem("fit-theme") as Mode) || "auto";
    setMode(saved);
  }, []);

  function apply(next: Mode) {
    setMode(next);
    localStorage.setItem("fit-theme", next);
    const root = document.documentElement;
    if (next === "auto") root.removeAttribute("data-theme");
    else root.setAttribute("data-theme", next);
  }

  return (
    <button
      className="btn"
      type="button"
      onClick={() => apply(MODES[(MODES.indexOf(mode) + 1) % MODES.length])}
      aria-label={`Theme: ${mode}`}
    >
      <span aria-hidden>{ICON[mode]}</span>
      <span style={{ textTransform: "capitalize" }}>{mode}</span>
    </button>
  );
}
