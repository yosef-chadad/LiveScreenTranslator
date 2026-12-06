import { useEffect, useRef, useState } from 'react';
import { Check, HardDriveDownload, Loader2 } from 'lucide-react';

interface GooeyOfflineButtonProps {
  href: string;
  sizeLabel: string;
  fullWidth?: boolean;
}

/**
 * Morphing gooey download pill with live preparation progress readout
 * (implements custom button style #3 from user preferences).
 */
export function GooeyOfflineButton({ href, sizeLabel, fullWidth = false }: GooeyOfflineButtonProps) {
  const [phase, setPhase] = useState<'idle' | 'preparing' | 'done'>('idle');
  const [pct, setPct] = useState(0);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current);
    };
  }, []);

  const triggerDownload = () => {
    if (phase === 'preparing') return;
    setPhase('preparing');
    setPct(8);

    if (timerRef.current) window.clearInterval(timerRef.current);
    let current = 8;
    timerRef.current = window.setInterval(() => {
      current += 18;
      if (current >= 100) {
        if (timerRef.current) window.clearInterval(timerRef.current);
        setPct(100);
        setPhase('done');

        const a = document.createElement('a');
        a.href = href;
        a.download = '';
        document.body.appendChild(a);
        a.click();
        a.remove();

        window.setTimeout(() => {
          setPhase('idle');
          setPct(0);
        }, 3200);
      } else {
        setPct(current);
      }
    }, 95);
  };

  return (
    <button
      type="button"
      onClick={triggerDownload}
      className={`gooey-btn is-${phase} ${fullWidth ? 'is-full' : ''}`}
      aria-live="polite"
    >
      <span className="btn-beam-ring btn-beam-ring--blue" aria-hidden="true" />
      <span
        className="gooey-fill"
        style={{ transform: `scaleX(${phase === 'idle' ? 0 : pct / 100})` }}
        aria-hidden="true"
      />
      <span className="gooey-content">
        {phase === 'idle' && (
          <>
            <HardDriveDownload size={18} strokeWidth={1.75} />
            <span>הורד חבילה מלאה ללא אינטרנט (<bdi>{sizeLabel}</bdi>)</span>
          </>
        )}
        {phase === 'preparing' && (
          <>
            <Loader2 size={18} className="spin-icon" />
            <span>מכין חבילת אופליין מלאה... <bdi className="tabular">{pct}%</bdi></span>
          </>
        )}
        {phase === 'done' && (
          <>
            <Check size={18} strokeWidth={2.2} />
            <span>ההורדה החלה (ארוז ל-USB)</span>
          </>
        )}
      </span>
    </button>
  );
}
