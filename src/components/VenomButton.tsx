import { useEffect, useRef, useState, type ReactNode } from "react";
import { Check, Loader2 } from "lucide-react";

interface VenomButtonProps {
  href: string;
  children: ReactNode;
  className?: string;
  compact?: boolean;
}

interface Drop {
  x: number;
  y: number;
  vx: number;
  vy: number;
  r: number;
  life: number;
}

/**
 * Dense tangled wavy black Venom strands stretching organically to the cursor
 * at medium-close proximity (~150px), with zero gaps between intertwined curls
 * and a morphing download progress click animation.
 */
export function VenomButton({
  href,
  children,
  className = "",
  compact = false,
}: VenomButtonProps) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [phase, setPhase] = useState<"idle" | "preparing" | "done">("idle");
  const [pct, setPct] = useState(0);

  const pointerRef = useRef({
    x: 0,
    y: 0,
    active: false,
    strength: 0,
  });
  const dropsRef = useRef<Drop[]>([]);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current);
    };
  }, []);

  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) return;

    const canvas = canvasRef.current;
    const wrap = wrapRef.current;
    if (!canvas || !wrap) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let raf = 0;
    const pad = 165;
    const reachRadius = compact ? 115 : 150;

    const resize = () => {
      const rect = wrap.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = (rect.width + pad * 2) * dpr;
      canvas.height = (rect.height + pad * 2) * dpr;
      canvas.style.width = `${rect.width + pad * 2}px`;
      canvas.style.height = `${rect.height + pad * 2}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener("resize", resize);

    const onWindowPointerMove = (e: PointerEvent) => {
      const rect = wrap.getBoundingClientRect();
      const relX = e.clientX - rect.left;
      const relY = e.clientY - rect.top;

      const clampedX = Math.max(0, Math.min(rect.width, relX));
      const clampedY = Math.max(0, Math.min(rect.height, relY));
      const dist = Math.hypot(relX - clampedX, relY - clampedY);

      if (dist <= reachRadius) {
        const proximity = 1 - dist / reachRadius;
        pointerRef.current = {
          x: relX,
          y: relY,
          active: true,
          strength: Math.min(1, Math.pow(proximity, 0.58)),
        };

        const pull = proximity * (compact ? 0.5 : 0.65);
        const dx = Math.max(-11, Math.min(11, ((relX - rect.width / 2) / rect.width) * 15 * pull));
        const dy = Math.max(-8, Math.min(8, ((relY - rect.height / 2) / rect.height) * 12 * pull));
        setOffset({ x: dx, y: dy });
      } else if (pointerRef.current.active) {
        pointerRef.current.active = false;
        pointerRef.current.strength = 0;
        setOffset({ x: 0, y: 0 });
      }
    };

    const onWindowBlur = () => {
      pointerRef.current.active = false;
      pointerRef.current.strength = 0;
      setOffset({ x: 0, y: 0 });
    };

    window.addEventListener("pointermove", onWindowPointerMove, { passive: true });
    window.addEventListener("blur", onWindowBlur);

    let smoothStrength = 0;
    let smoothX = 0;
    let smoothY = 0;

    // 16 tightly braided wavy strands with zero gap between them
    const strandCount = compact ? 12 : 16;

    const tick = (t: number) => {
      const rect = wrap.getBoundingClientRect();
      const w = rect.width + pad * 2;
      const h = rect.height + pad * 2;
      ctx.clearRect(0, 0, w, h);

      const p = pointerRef.current;
      const targetStrength = p.active ? p.strength : 0;
      smoothStrength += (targetStrength - smoothStrength) * 0.18;
      smoothX += (p.x - smoothX) * 0.25;
      smoothY += (p.y - smoothY) * 0.25;

      if (smoothStrength > 0.025) {
        const tx = smoothX + pad;
        const ty = smoothY + pad;

        const anchorX = Math.max(pad + 20, Math.min(pad + rect.width - 20, tx));
        const anchorY = Math.max(pad + 12, Math.min(pad + rect.height - 12, ty));
        const dx = tx - anchorX;
        const dy = ty - anchorY;
        const span = Math.hypot(dx, dy);

        if (span > 3) {
          const nx = -dy / span;
          const ny = dx / span;

          ctx.save();
          ctx.lineCap = "round";
          ctx.lineJoin = "round";

          // First pass: dark fused backing bundle so there is zero empty gap between the curls
          ctx.shadowColor = "rgba(44, 156, 146, 0.26)";
          ctx.shadowBlur = 10;

          for (let i = 0; i < strandCount; i++) {
            const norm = i / (strandCount - 1) - 0.5; // -0.5 .. +0.5
            const spread = norm * (compact ? 26 : 38) * (0.55 + 0.45 * smoothStrength);
            const sx = anchorX + nx * spread;
            const sy = anchorY + ny * spread;

            // Curl/braid phase along each strand so neighboring strands weave & cross tightly
            const phaseA = t * 0.0042 + i * 0.95;
            const phaseB = t * 0.0054 - i * 1.15;
            const amp1 = (compact ? 7 : 11) * smoothStrength * (1 - Math.abs(norm) * 0.45);
            const amp2 = (compact ? 6 : 9.5) * smoothStrength;

            const c1x = anchorX + dx * 0.33 + nx * (spread * 0.55 + Math.sin(phaseA) * amp1);
            const c1y = anchorY + dy * 0.33 + ny * (spread * 0.55 + Math.sin(phaseA) * amp1);

            const c2x = anchorX + dx * 0.68 + nx * (spread * 0.22 + Math.cos(phaseB) * amp2);
            const c2y = anchorY + dy * 0.68 + ny * (spread * 0.22 + Math.cos(phaseB) * amp2);

            const ex = tx + nx * (norm * 5 * smoothStrength);
            const ey = ty + ny * (norm * 5 * smoothStrength);

            // Pitch-black thick curly strand
            const width = (compact ? 4.2 : 5.6) * (1.15 - Math.abs(norm) * 0.55) * (0.5 + 0.5 * smoothStrength);
            ctx.strokeStyle = `rgba(4, 5, 8, ${0.96 * smoothStrength})`;
            ctx.lineWidth = width;
            ctx.beginPath();
            ctx.moveTo(sx, sy);
            ctx.bezierCurveTo(c1x, c1y, c2x, c2y, ex, ey);
            ctx.stroke();

            // Subtle glossy specular edge on every other strand so the intertwined curls read clearly on dark gray
            if (i % 2 === 0) {
              ctx.shadowBlur = 0;
              ctx.strokeStyle = `rgba(170, 224, 228, ${0.24 * smoothStrength})`;
              ctx.lineWidth = 1.05;
              ctx.beginPath();
              ctx.moveTo(sx + nx * 1.2, sy + ny * 1.2);
              ctx.bezierCurveTo(c1x + nx * 1.2, c1y + ny * 1.2, c2x + nx * 1.1, c2y + ny * 1.1, ex, ey);
              ctx.stroke();
            }
          }

          // Tight braided knot right at the cursor tip
          ctx.shadowBlur = 0;
          ctx.fillStyle = `rgba(4, 5, 8, ${0.98 * smoothStrength})`;
          ctx.beginPath();
          ctx.arc(tx, ty, (compact ? 7.5 : 10) * smoothStrength, 0, Math.PI * 2);
          ctx.fill();

          ctx.strokeStyle = `rgba(160, 222, 224, ${0.34 * smoothStrength})`;
          ctx.lineWidth = 1.2;
          ctx.stroke();

          ctx.restore();
        }
      }

      // Glossy black ink droplets on click
      const nextDrops: Drop[] = [];
      for (const d of dropsRef.current) {
        d.x += d.vx;
        d.y += d.vy;
        d.vy += 0.18;
        d.life -= 0.028;
        if (d.life > 0) {
          ctx.fillStyle = `rgba(3, 4, 6, ${d.life * 0.98})`;
          ctx.beginPath();
          ctx.arc(d.x + pad, d.y + pad, d.r * d.life, 0, Math.PI * 2);
          ctx.fill();

          ctx.strokeStyle = `rgba(110, 224, 220, ${d.life * 0.55})`;
          ctx.lineWidth = 1.2;
          ctx.stroke();
          nextDrops.push(d);
        }
      }
      dropsRef.current = nextDrops;

      raf = requestAnimationFrame(tick);
    };

    raf = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onWindowPointerMove);
      window.removeEventListener("blur", onWindowBlur);
    };
  }, [compact]);

  const handleClick = (e: React.MouseEvent<HTMLButtonElement>) => {
    const rect = wrapRef.current?.getBoundingClientRect();
    if (rect) {
      const ox = e.clientX - rect.left;
      const oy = e.clientY - rect.top;
      for (let i = 0; i < 16; i++) {
        const ang = (Math.PI * 2 * i) / 16 + Math.random() * 0.35;
        const spd = 2.8 + Math.random() * 3.4;
        dropsRef.current.push({
          x: ox,
          y: oy,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd - 1.4,
          r: 6.5 + Math.random() * 3.0,
          life: 1.0,
        });
      }
    }

    if (phase === "preparing") return;
    setPhase("preparing");
    setPct(10);

    if (timerRef.current) window.clearInterval(timerRef.current);
    let current = 10;
    timerRef.current = window.setInterval(() => {
      current += 18;
      if (current >= 100) {
        if (timerRef.current) window.clearInterval(timerRef.current);
        setPct(100);
        setPhase("done");

        const a = document.createElement("a");
        a.href = href;
        a.download = "";
        document.body.appendChild(a);
        a.click();
        a.remove();

        window.setTimeout(() => {
          setPhase("idle");
          setPct(0);
        }, 3000);
      } else {
        setPct(current);
      }
    }, 85);
  };

  return (
    <div ref={wrapRef} className={`venom-wrap ${className}`}>
      <canvas ref={canvasRef} className="venom-canvas" aria-hidden="true" />
      <button
        type="button"
        onClick={handleClick}
        className={`venom-btn is-${phase} ${compact ? "is-compact" : ""}`}
        style={{
          transform: `translate3d(${offset.x.toFixed(1)}px, ${offset.y.toFixed(1)}px, 0)`,
        }}
        aria-live="polite"
      >
        <span className="btn-beam-ring" aria-hidden="true" />
        <span
          className="venom-progress-fill"
          style={{ transform: `scaleX(${phase === "idle" ? 0 : pct / 100})` }}
          aria-hidden="true"
        />
        <span className="venom-btn-inner">
          {phase === "idle" && children}
          {phase === "preparing" && (
            <>
              <Loader2 size={compact ? 15 : 17} className="spin-icon" />
              <span>
                מכין הורדה... <bdi className="tabular">{pct}%</bdi>
              </span>
            </>
          )}
          {phase === "done" && (
            <>
              <Check size={compact ? 15 : 17} strokeWidth={2.2} />
              <span>ההורדה החלה!</span>
            </>
          )}
        </span>
      </button>
    </div>
  );
}
