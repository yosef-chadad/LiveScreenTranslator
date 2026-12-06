import { useEffect, useState } from "react";

const PHRASES = [
  {
    source: "Everything on your Windows screen.",
    hebrew: "כל מה שמופיע על מסך ה-Windows.",
  },
  {
    source: "Read dashboards, code, and menus in Hebrew.",
    hebrew: "תפריטים, דשבורדים וקוד — ישירות בעברית.",
  },
  {
    source: "No cloud upload. Runs offline on CPU.",
    hebrew: "בלי ענן ובלי חיבור. רץ מקומית על המחשב.",
  },
];

/**
 * Snap-style animated translation sweep line under the Hero headline:
 * a crisp vertical scan bar wipes cleanly across foreign text to reveal live Hebrew.
 */
export function SnapSweepHeadline() {
  const [index, setIndex] = useState(0);
  const [scanPct, setScanPct] = useState(18);

  useEffect(() => {
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reducedMotion) {
      setScanPct(100);
      return;
    }

    let rafId = 0;
    let start = performance.now();
    const cycleMs = 4600;

    const tick = (now: number) => {
      const elapsed = now - start;
      if (elapsed >= cycleMs) {
        start = now;
        setIndex((i) => (i + 1) % PHRASES.length);
        setScanPct(0);
      } else {
        const p = elapsed / cycleMs;
        // 0..0.58 sweeps 0 -> 100%, 0.58..0.88 holds, 0.88..1.0 resets subtly
        let nextPct = 100;
        if (p < 0.58) {
          const t = p / 0.58;
          nextPct = 100 * (1 - Math.pow(1 - t, 2.2));
        } else if (p > 0.88) {
          nextPct = 100 * (1 - (p - 0.88) / 0.12);
        }
        setScanPct(nextPct);
      }
      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, []);

  const current = PHRASES[index];

  return (
    <div className="snap-sweep-wrap" aria-live="polite">
      <div className="snap-sweep-box" dir="ltr">
        {/* Background source English phrase (hidden behind the sweeping scan bar) */}
        <span
          className="snap-sweep-source"
          style={{ clipPath: `inset(0 0 0 ${scanPct}%)` }}
        >
          {current.source}
        </span>

        {/* Foreground Hebrew translation revealed by the sweeping vertical beam */}
        <span
          className="snap-sweep-hebrew"
          dir="rtl"
          style={{ clipPath: `inset(0 ${100 - scanPct}% 0 0)` }}
        >
          {current.hebrew}
        </span>

        {/* Glowing thin vertical scan cursor bar */}
        <span
          className="snap-sweep-bar"
          style={{ left: `${scanPct}%` }}
          aria-hidden="true"
        />
      </div>
    </div>
  );
}
