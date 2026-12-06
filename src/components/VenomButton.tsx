import { useEffect, useRef, useState, type ReactNode } from "react";

interface VenomButtonProps {
  href: string;
  children: ReactNode;
  className?: string;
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
 * Magnetic glossy pill button with thick sticky black Venom liquid tentacles
 * that reach smoothly from the button toward the cursor at medium proximity (~145px),
 * plus dark liquid droplets on click (custom button preference #2).
 */
export function VenomButton({ href, children, className = "" }: VenomButtonProps) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const pointerRef = useRef({
    x: 0,
    y: 0,
    active: false,
    strength: 0,
  });
  const dropsRef = useRef<Drop[]>([]);

  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) return;

    const canvas = canvasRef.current;
    const wrap = wrapRef.current;
    if (!canvas || !wrap) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let raf = 0;
    const pad = 155;
    const reachRadius = 145;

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

      // Distance from pointer to nearest point on the pill's bounding box
      const clampedX = Math.max(0, Math.min(rect.width, relX));
      const clampedY = Math.max(0, Math.min(rect.height, relY));
      const dist = Math.hypot(relX - clampedX, relY - clampedY);

      if (dist <= reachRadius) {
        const proximity = 1 - dist / reachRadius;
        pointerRef.current = {
          x: relX,
          y: relY,
          active: true,
          strength: Math.min(1, Math.pow(proximity, 0.72)),
        };

        // Subtle magnetic pull toward cursor
        const pull = proximity * 0.65;
        const dx = Math.max(-11, Math.min(11, ((relX - rect.width / 2) / rect.width) * 14 * pull));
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

    const tick = (t: number) => {
      const rect = wrap.getBoundingClientRect();
      const w = rect.width + pad * 2;
      const h = rect.height + pad * 2;
      ctx.clearRect(0, 0, w, h);

      const p = pointerRef.current;
      const targetStrength = p.active ? p.strength : 0;
      smoothStrength += (targetStrength - smoothStrength) * 0.18;

      if (smoothStrength > 0.02) {
        const tx = p.x + pad;
        const ty = p.y + pad;

        // Anchor point on pill edge closest to cursor
        const anchorX = Math.max(pad + 18, Math.min(pad + rect.width - 18, tx));
        const anchorY = Math.max(pad + 12, Math.min(pad + rect.height - 12, ty));
        const span = Math.hypot(tx - anchorX, ty - anchorY);

        if (span > 2) {
          // 1) Thick central sticky black liquid bridge (symbiote web)
          const perpX = -(ty - anchorY) / Math.max(span, 1);
          const perpY = (tx - anchorX) / Math.max(span, 1);
          const baseWidth = 17 * smoothStrength;
          const tipWidth = 4.2 * smoothStrength;
          const midX = (anchorX + tx) * 0.5 + Math.sin(t * 0.005) * 3 * smoothStrength;
          const midY = (anchorY + ty) * 0.5 + Math.cos(t * 0.005) * 3 * smoothStrength;

          ctx.save();
          ctx.beginPath();
          ctx.moveTo(anchorX + perpX * baseWidth, anchorY + perpY * baseWidth);
          ctx.quadraticCurveTo(
            midX + perpX * (baseWidth * 0.24),
            midY + perpY * (baseWidth * 0.24),
            tx + perpX * tipWidth,
            ty + perpY * tipWidth
          );
          ctx.arc(tx, ty, Math.max(3, tipWidth * 1.35), 0, Math.PI * 2);
          ctx.quadraticCurveTo(
            midX - perpX * (baseWidth * 0.24),
            midY - perpY * (baseWidth * 0.24),
            anchorX - perpX * baseWidth,
            anchorY - perpY * baseWidth
          );
          ctx.closePath();

          // Glossy obsidian-black liquid fill with soft dark shadow
          ctx.shadowColor = "rgba(44, 156, 146, 0.28)";
          ctx.shadowBlur = 10;
          ctx.fillStyle = `rgba(5, 6, 9, ${0.94 * smoothStrength})`;
          ctx.fill();
          ctx.restore();

          // 2) Secondary elastic black tendrils curving around the main bridge
          for (let i = -2; i <= 2; i++) {
            if (i === 0) continue;
            const spread = i * 15;
            const sx = Math.max(pad + 14, Math.min(pad + rect.width - 14, anchorX + spread));
            const sy = anchorY + Math.sin(t * 0.004 + i * 1.4) * 3;
            const cx = (sx + tx) * 0.5 + Math.cos(t * 0.006 + i * 2.1) * 9 * smoothStrength;
            const cy = (sy + ty) * 0.5 + Math.sin(t * 0.006 + i * 1.6) * 8 * smoothStrength;

            ctx.strokeStyle = `rgba(6, 7, 10, ${0.88 * smoothStrength})`;
            ctx.lineWidth = (5.2 - Math.abs(i) * 1.2) * smoothStrength;
            ctx.lineCap = "round";
            ctx.beginPath();
            ctx.moveTo(sx, sy);
            ctx.quadraticCurveTo(cx, cy, tx, ty);
            ctx.stroke();

            // Subtle wet specular highlight along the black liquid strand
            ctx.strokeStyle = `rgba(170, 215, 220, ${0.22 * smoothStrength})`;
            ctx.lineWidth = 1.0 * smoothStrength;
            ctx.beginPath();
            ctx.moveTo(sx + 1, sy - 1);
            ctx.quadraticCurveTo(cx + 1, cy - 1, tx, ty);
            ctx.stroke();
          }

          // 3) Glossy black symbiote droplet clinging right at the cursor tip
          ctx.fillStyle = `rgba(5, 6, 9, ${0.96 * smoothStrength})`;
          ctx.beginPath();
          ctx.arc(tx, ty, 6.5 * smoothStrength, 0, Math.PI * 2);
          ctx.fill();

          ctx.fillStyle = `rgba(255, 255, 255, ${0.32 * smoothStrength})`;
          ctx.beginPath();
          ctx.arc(tx - 1.8, ty - 1.8, 1.8 * smoothStrength, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Click glossy black ink droplets
      const nextDrops: Drop[] = [];
      for (const d of dropsRef.current) {
        d.x += d.vx;
        d.y += d.vy;
        d.vy += 0.16;
        d.life -= 0.032;
        if (d.life > 0) {
          ctx.fillStyle = `rgba(6, 8, 11, ${d.life * 0.95})`;
          ctx.beginPath();
          ctx.arc(d.x + pad, d.y + pad, d.r * d.life, 0, Math.PI * 2);
          ctx.fill();

          ctx.strokeStyle = `rgba(44, 156, 146, ${d.life * 0.45})`;
          ctx.lineWidth = 1;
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
  }, []);

  const handleClick = (e: React.MouseEvent<HTMLAnchorElement>) => {
    const rect = wrapRef.current?.getBoundingClientRect();
    if (!rect) return;
    const ox = e.clientX - rect.left;
    const oy = e.clientY - rect.top;
    for (let i = 0; i < 12; i++) {
      const ang = (Math.PI * 2 * i) / 12 + Math.random() * 0.35;
      const spd = 2.6 + Math.random() * 2.8;
      dropsRef.current.push({
        x: ox,
        y: oy,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd - 1.1,
        r: 5.5,
        life: 1.0,
      });
    }
  };

  return (
    <div ref={wrapRef} className={`venom-wrap ${className}`}>
      <canvas ref={canvasRef} className="venom-canvas" aria-hidden="true" />
      <a
        href={href}
        onClick={handleClick}
        className="venom-btn"
        style={{
          transform: `translate3d(${offset.x.toFixed(1)}px, ${offset.y.toFixed(1)}px, 0)`,
        }}
      >
        <span className="btn-beam-ring" aria-hidden="true" />
        <span className="venom-btn-inner">{children}</span>
      </a>
    </div>
  );
}
