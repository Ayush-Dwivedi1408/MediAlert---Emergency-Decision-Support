import { useEffect, useRef, useState } from "react";

// Counts a number up from 0 (or from its previous value) when it first appears or changes.
// Works with plain numbers and with text such as "85%", "3.5h" or "≥8 (incomplete)" -
// only the number inside is animated. Text with no number (e.g. "—") is shown as is.
// People who asked their device to reduce motion see the final value straight away.
const RE = /^(\D*?)(\d+(?:\.\d+)?)(\D*)$/;

export default function CountUp({ value, duration = 800 }) {
  const m = typeof value === "number" && Number.isFinite(value)
    ? ["", "", String(value), ""]
    : typeof value === "string" ? value.match(RE) : null;
  const target = m ? parseFloat(m[2]) : null;
  const decimals = m && m[2].includes(".") ? m[2].split(".")[1].length : 0;
  const [shown, setShown] = useState(0);
  const fromRef = useRef(0);

  useEffect(() => {
    if (target === null) return undefined;
    const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) { fromRef.current = target; setShown(target); return undefined; }
    const from = fromRef.current;
    const t0 = performance.now();
    let raf;
    const tick = (t) => {
      const p = Math.min(1, (t - t0) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      const v = from + (target - from) * eased;
      fromRef.current = v;
      setShown(v);
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration]);

  if (!m) return <>{value}</>;
  return <>{m[1]}{shown.toFixed(decimals)}{m[3]}</>;
}
