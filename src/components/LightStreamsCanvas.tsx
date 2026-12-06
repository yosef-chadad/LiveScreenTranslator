import { useEffect, useRef } from 'react';

/**
 * Full-viewport dark tech background canvas rendering flowing turquoise & electric-blue
 * light streams, traveling energy pulses, and subtle starfield nodes (Google AI style).
 */
export function LightStreamsCanvas() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let raf = 0;
    let width = 0;
    let height = 0;
    let pointerX = 0.5;
    let pointerY = 0.3;

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.75);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = width * dpr;
      canvas.height = height * dpr;
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener('resize', resize);

    const onMove = (e: PointerEvent) => {
      pointerX = e.clientX / Math.max(1, width);
      pointerY = e.clientY / Math.max(1, height);
    };
    window.addEventListener('pointermove', onMove, { passive: true });

    const streams = [
      { yFrac: 0.18, amp: 55, speed: 0.00055, phase: 0.0, c1: '#00f5d4', c2: '#2f7cf6', width: 2.0 },
      { yFrac: 0.36, amp: 70, speed: 0.00042, phase: 1.7, c1: '#38bdf8', c2: '#00f5d4', width: 1.6 },
      { yFrac: 0.62, amp: 60, speed: 0.00048, phase: 3.1, c1: '#2f7cf6', c2: '#14d8c4', width: 1.8 },
      { yFrac: 0.82, amp: 45, speed: 0.00038, phase: 4.5, c1: '#00f5d4', c2: '#3b82f6', width: 1.4 },
    ];

    const nodes = Array.from({ length: 28 }, (_, i) => ({
      x: ((i * 137.5) % 100) / 100,
      y: ((i * 73.1) % 100) / 100,
      r: 1.1 + (i % 3) * 0.65,
      speed: 0.00018 + (i % 5) * 0.00008,
      hue: i % 2 === 0 ? '20, 245, 212' : '56, 165, 255',
    }));

    const drawFrame = (time: number) => {
      ctx.clearRect(0, 0, width, height);

      // Subtle pointer-reactive radial aura
      const gx = pointerX * width;
      const gy = pointerY * height;
      const aura = ctx.createRadialGradient(gx, gy, 0, gx, gy, Math.max(width, height) * 0.42);
      aura.addColorStop(0, 'rgba(20, 216, 196, 0.09)');
      aura.addColorStop(0.45, 'rgba(47, 124, 246, 0.06)');
      aura.addColorStop(1, 'rgba(6, 10, 20, 0)');
      ctx.fillStyle = aura;
      ctx.fillRect(0, 0, width, height);

      // Flowing light streams
      const scrollShift = (window.scrollY || 0) * 0.08;
      for (const s of streams) {
        const baseY = s.yFrac * height - (scrollShift % 120);
        const grad = ctx.createLinearGradient(0, baseY - s.amp, width, baseY + s.amp);
        grad.addColorStop(0, 'rgba(0, 245, 212, 0)');
        grad.addColorStop(0.25, `${s.c1}55`);
        grad.addColorStop(0.55, `${s.c2}77`);
        grad.addColorStop(0.85, `${s.c1}44`);
        grad.addColorStop(1, 'rgba(47, 124, 246, 0)');

        ctx.strokeStyle = grad;
        ctx.lineWidth = s.width;
        ctx.beginPath();
        const steps = 40;
        for (let i = 0; i <= steps; i++) {
          const t = i / steps;
          const x = t * width;
          const wave =
            Math.sin(t * 4.2 + time * s.speed + s.phase) * s.amp +
            Math.cos(t * 2.1 - time * s.speed * 0.7 + s.phase) * (s.amp * 0.4);
          const y = baseY + wave;
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();

        // Traveling luminous pulse along each stream
        if (!reduced) {
          const pulseT = ((time * s.speed * 0.25 + s.phase) % 1 + 1) % 1;
          const px = pulseT * width;
          const py =
            baseY +
            Math.sin(pulseT * 4.2 + time * s.speed + s.phase) * s.amp +
            Math.cos(pulseT * 2.1 - time * s.speed * 0.7 + s.phase) * (s.amp * 0.4);
          const pGrad = ctx.createRadialGradient(px, py, 0, px, py, 36);
          pGrad.addColorStop(0, 'rgba(110, 255, 238, 0.85)');
          pGrad.addColorStop(0.35, 'rgba(47, 145, 255, 0.35)');
          pGrad.addColorStop(1, 'rgba(47, 145, 255, 0)');
          ctx.fillStyle = pGrad;
          ctx.beginPath();
          ctx.arc(px, py, 36, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Floating glowing tech nodes
      for (const n of nodes) {
        const ny = ((n.y + (reduced ? 0 : time * n.speed * 0.08)) % 1) * height;
        const nx = n.x * width;
        const alpha = reduced ? 0.35 : 0.25 + 0.35 * Math.sin(time * 0.002 + n.x * 10);
        ctx.fillStyle = `rgba(${n.hue}, ${Math.max(0.1, alpha)})`;
        ctx.beginPath();
        ctx.arc(nx, ny, n.r, 0, Math.PI * 2);
        ctx.fill();
      }

      if (!reduced) {
        raf = requestAnimationFrame(drawFrame);
      }
    };

    if (reduced) {
      drawFrame(0);
    } else {
      raf = requestAnimationFrame(drawFrame);
    }

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', resize);
      window.removeEventListener('pointermove', onMove);
    };
  }, []);

  return <canvas ref={canvasRef} className="light-streams-canvas" aria-hidden="true" />;
}
