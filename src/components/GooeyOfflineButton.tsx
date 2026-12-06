import { useEffect, useRef, useState } from "react";
import { Check, HardDriveDownload, Loader2 } from "lucide-react";

interface GooeyOfflineButtonProps {
  href: string;
  sizeLabel: string;
  fullWidth?: boolean;
}

/**
 * Native <a> download link styled with morphing gooey fill progress so iOS Safari,
 * Microsoft Edge and Chrome trigger downloads reliably on the synchronous click event.
 */
export function GooeyOfflineButton({
  href,
  sizeLabel,
  fullWidth = false,
}: GooeyOfflineButtonProps) {
  const [phase, setPhase] = useState<"idle" | "preparing" | "done">("idle");
  const [pct, setPct] = useState(0);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current);
    };
  }, []);

  const triggerDownload = () => {
    if (phase === "preparing") return;
    setPhase("preparing");
    setPct(12);

    if (timerRef.current) window.clearInterval(timerRef.current);
    let current = 12;
    timerRef.current = window.setInterval(() => {
      current += 22;
      if (current >= 100) {
        if (timerRef.current) window.clearInterval(timerRef.current);
        setPct(100);
        setPhase("done");
        window.setTimeout(() => {
          setPhase("idle");
          setPct(0);
        }, 3200);
      } else {
        setPct(current);
      }
    }, 85);
  };

  return (
    <a
      href={href}
      download=""
      target="_blank"
      rel="noopener noreferrer"
      onClick={triggerDownload}
      className={`gooey-btn is-${phase} ${fullWidth ? "is-full" : ""}`}
      aria-live="polite"
    >
      <span className="btn-beam-ring btn-beam-ring--blue" aria-hidden="true" />
      <span
        className="gooey-fill"
        style={{ transform: `scaleX(${phase === "idle" ? 0 : pct / 100})` }}
        aria-hidden="true"
      />
      <span className="gooey-content">
        {phase === "idle" && (
          <>
            <HardDriveDownload size={18} strokeWidth={1.75} />
            <span>
              הורד חבילה מלאה ללא אינטרנט (<bdi>{sizeLabel}</bdi>)
            </span>
          </>
        )}
        {phase === "preparing" && (
          <>
            <Loader2 size={18} className="spin-icon" />
            <span>
              מכין חבילת אופליין מלאה... <bdi className="tabular">{pct}%</bdi>
            </span>
          </>
        )}
        {phase === "done" && (
          <>
            <Check size={18} strokeWidth={2.2} />
            <span>ההורדה החלה (ארוז ל-USB)</span>
          </>
        )}
      </span>
    </a>
  );
}
