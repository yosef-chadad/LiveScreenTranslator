import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";

interface YosTranslateLogoProps {
  variant?: "hero" | "nav" | "company";
}

const SPARKS = [
  { id: 1, x: "6%", y: "14%", size: 13, delay: 0.0, tone: "#e5e7eb" },
  { id: 2, x: "23%", y: "4%", size: 10, delay: 0.14, tone: "#39a89d" },
  { id: 3, x: "48%", y: "-4%", size: 14, delay: 0.08, tone: "#ffffff" },
  { id: 4, x: "71%", y: "6%", size: 11, delay: 0.22, tone: "#3b74b8" },
  { id: 5, x: "91%", y: "12%", size: 15, delay: 0.1, tone: "#e5e7eb" },
  { id: 6, x: "14%", y: "88%", size: 10, delay: 0.26, tone: "#3b74b8" },
  { id: 7, x: "60%", y: "94%", size: 12, delay: 0.18, tone: "#39a89d" },
  { id: 8, x: "94%", y: "84%", size: 11, delay: 0.3, tone: "#ffffff" },
];

/**
 * Transparent YosTranslate! and Yos! logos using the user's EXACT real artwork
 * with zero black background and preserved turquoise glow.
 * - variant="nav": static transparent cutout '/yos-translate-logo.png'
 * - variant="company": static transparent company emblem '/yos-company-logo.png'
 * - variant="hero": animates the 4 pixel-exact real artwork slices every 20s:
 *   'Y' -> 'Yos!' -> gap opens -> 'Translate' sweeps in -> sparks -> steady hold.
 */
export function YosTranslateLogo({ variant = "hero" }: YosTranslateLogoProps) {
  const [cycle, setCycle] = useState(0);
  const [step, setStep] = useState<"y" | "yos" | "open" | "typing" | "sparks" | "hold">(
    variant === "hero" ? "y" : "hold"
  );

  useEffect(() => {
    if (variant !== "hero") return;

    let cancelled = false;
    const timers: number[] = [];

    setStep("y");
    timers.push(window.setTimeout(() => !cancelled && setStep("yos"), 650));
    timers.push(window.setTimeout(() => !cancelled && setStep("open"), 1500));
    timers.push(window.setTimeout(() => !cancelled && setStep("typing"), 2150));
    timers.push(window.setTimeout(() => !cancelled && setStep("sparks"), 3550));
    timers.push(window.setTimeout(() => !cancelled && setStep("hold"), 5000));
    timers.push(window.setTimeout(() => !cancelled && setCycle((c) => c + 1), 20000));

    return () => {
      cancelled = true;
      timers.forEach(clearTimeout);
    };
  }, [variant, cycle]);

  if (variant === "nav") {
    return (
      <img
        src="/yos-translate-logo.png"
        alt="YosTranslate!"
        className="yos-logo-img-nav"
        draggable={false}
      />
    );
  }

  if (variant === "company") {
    return (
      <img
        src="/yos-company-logo.png"
        alt="Yos!"
        className="yos-logo-img-company"
        draggable={false}
      />
    );
  }

  const showOs = step !== "y";
  const showGap = step === "open" || step === "typing" || step === "sparks" || step === "hold";
  const showTranslate = step === "typing" || step === "sparks" || step === "hold";
  const showSparks = step === "sparks";

  return (
    <div
      key={cycle}
      className="yos-logo-stage"
      dir="ltr"
      aria-label="YosTranslate!"
      title="לחץ להפעלה מחדש של אנימציית הלוגו (חוזר אוטומטית כל 20 שניות)"
      onClick={() => setCycle((c) => c + 1)}
    >
      <div className="yos-slice-row">
        {/* Slice 1: Real 3D 'Y' */}
        <motion.img
          src="/logo-part-y.png"
          alt=""
          className="yos-slice-img"
          draggable={false}
          initial={{ opacity: 0, scale: 0.84, y: 6 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
        />

        {/* Slice 2: Real 3D 'os' */}
        <motion.div
          className="yos-slice-slot"
          initial={{ width: 0, opacity: 0 }}
          animate={{
            width: showOs ? "auto" : 0,
            opacity: showOs ? 1 : 0,
          }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
        >
          <motion.img
            src="/logo-part-os.png"
            alt=""
            className="yos-slice-img"
            draggable={false}
            initial={{ clipPath: "inset(0 100% 0 0)" }}
            animate={{ clipPath: showOs ? "inset(0 0% 0 0)" : "inset(0 100% 0 0)" }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          />
        </motion.div>

        {/* Slice 3: Real 'Translate' (gap opens first, then sweeps cleanly left-to-right) */}
        <motion.div
          className="yos-slice-slot"
          initial={{ width: 0 }}
          animate={{ width: showGap ? "auto" : 0 }}
          transition={{ duration: 0.58, ease: [0.22, 1, 0.36, 1] }}
        >
          <motion.img
            src="/logo-part-translate.png"
            alt=""
            className="yos-slice-img"
            draggable={false}
            initial={{ clipPath: "inset(0 100% 0 0)", opacity: 0 }}
            animate={{
              clipPath: showTranslate ? "inset(0 0% 0 0)" : "inset(0 100% 0 0)",
              opacity: showTranslate ? 1 : 0,
            }}
            transition={{ duration: 1.25, ease: [0.22, 1, 0.36, 1] }}
          />
        </motion.div>

        {/* Slice 4: Real 3D '!' */}
        <motion.div
          className="yos-slice-slot"
          initial={{ width: 0, opacity: 0 }}
          animate={{
            width: showOs ? "auto" : 0,
            opacity: showOs ? 1 : 0,
          }}
          transition={{ duration: 0.45, delay: showOs ? 0.18 : 0, ease: [0.22, 1, 0.36, 1] }}
        >
          <img
            src="/logo-part-bang.png"
            alt=""
            className="yos-slice-img"
            draggable={false}
          />
        </motion.div>

        {/* Sparks around the completed real logo */}
        <AnimatePresence>
          {showSparks && (
            <div className="yos-sparks-layer" aria-hidden="true">
              {SPARKS.map((sp) => (
                <motion.svg
                  key={sp.id}
                  viewBox="0 0 24 24"
                  className="yos-spark"
                  style={{ left: sp.x, top: sp.y, width: sp.size, height: sp.size, color: sp.tone }}
                  initial={{ scale: 0, opacity: 0, rotate: -20 }}
                  animate={{
                    scale: [0, 1.4, 0.25, 0],
                    opacity: [0, 1, 0.85, 0],
                    rotate: [-20, 35, 90],
                  }}
                  transition={{ duration: 1.15, delay: sp.delay, ease: "easeOut" }}
                >
                  <path
                    fill="currentColor"
                    d="M12 1L14.3 9.7L23 12L14.3 14.3L12 23L9.7 14.3L1 12L9.7 9.7L12 1Z"
                  />
                </motion.svg>
              ))}
            </div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
