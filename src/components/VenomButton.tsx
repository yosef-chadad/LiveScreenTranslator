import { useEffect, useRef, useState, type ReactNode } from 'react';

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
 * Magnetic glossy pill button with fluid canvas tentacles & click droplets
 * (implements custom button style #2 from user preferences).
 */
export function VenomButton({ href, children, className = '' }: VenomButtonProps) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const pointerRef = useRef({ x: 0, y: 0, active: false });
  const dropsRef = useRef<Drop[]>([]);

  useEffect(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return;

    const canvas = canvasRef.current;
    const wrap = wrapRef.current;
    if (!canvas || !wrap) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let raf = 0;
    const pad = 34;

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
    window.addEventListener('resize', resize);

    const tick = (t: number) => {
      const rect = wrap.getBoundingClientRect();
      const w = rect.width + pad * 2;
      const h = rect.height + pad * 2;
      ctx.clearRect(0, 0, w, h);

      const p = pointerRef.current;
      if (p.active) {
        const cx = w / 2;
        const cy = h / 2;
        const tx = p.x + pad;
        const ty = p.y + pad;

        // Draw 5 fluid magnetic tentacles reaching from pill rim toward cursor
        for (let i = 0; i < 5; i++) {
          const spread = (i - 2) * 14;
          const sx = cx + spread * 1.4;
          const sy = cy + Math.sin(t * 0.005 + i) * 4;
          const mx = (sx + tx) / 2 + Math.cos(t * 0.006 + i * 1.7) * 6;
          const my = (sy + ty) / 2 + Math.sin(t * 0.006 + i) * 5;

          const grad = ctx.createLinearGradient(sx, sy, tx, ty);
          grad.addColorStop(0, 'rgba(26, 30, 38, 0.85)');
          grad.addColorStop(0.65, 'rgba(42, 166, 156, 0.42)');
          grad.addColorStop(1, 'rgba(38, 96, 168, 0.0)');

          ctx.strokeStyle = grad;
          ctx.lineWidth = 4 - Math.abs(i - 2) * 0.7;
          ctx.lineCap = 'round';
          ctx.beginPath();
          ctx.moveTo(sx, sy);
          ctx.quadraticCurveTo(mx, my, tx, ty);
          ctx.stroke();
        }
      }

      // Click micro-droplets
      const nextDrops: Drop[] = [];
      for (const d of dropsRef.current) {
        d.x += d.vx;
        d.y += d.vy;
        d.vy += 0.14;
        d.life -= 0.035;
        if (d.life > 0) {
          ctx.fillStyle = `rgba(42, 166, 156, ${d.life * 0.72})`;
          ctx.beginPath();
          ctx.arc(d.x + pad, d.y + pad, d.r * d.life, 0, Math.PI * 2);
          ctx.fill();
          nextDrops.push(d);
        }
      }
      dropsRef.current = nextDrops;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', resize);
    };
  }, []);

  const handleMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const rect = wrapRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    pointerRef.current = { x, y, active: true };
    const dx = ((x - rect.width / 2) / rect.width) * 10;
    const dy = ((y - rect.height / 2) / rect.height) * 7;
    setOffset({ x: dx, y: dy });
  };

  const handleLeave = () => {
    pointerRef.current.active = false;
    setOffset({ x: 0, y: 0 });
  };

  const handleClick = (e: React.MouseEvent<HTMLAnchorElement>) => {
    const rect = wrapRef.current?.getBoundingClientRect();
    if (!rect) return;
    const ox = e.clientX - rect.left;
    const oy = e.clientY - rect.top;
    for (let i = 0; i < 10; i++) {
      const ang = (Math.PI * 2 * i) / 10 + Math.random() * 0.4;
      const spd = 2.2 + Math.random() * 2.5;
      dropsRef.current.push({
        x: ox,
        y: oy,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd - 1.0,
        r: 4.5,
        life: 1.0,
      });
    }
  };

  return (
    <div
      ref={wrapRef}
      className={`venom-wrap ${className}`}
      onPointerMove={handleMove}
      onPointerLeave={handleLeave}
    >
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
