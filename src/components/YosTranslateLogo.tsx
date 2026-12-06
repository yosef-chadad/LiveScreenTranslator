import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";

interface YosTranslateLogoProps {
  variant?: "hero" | "nav" | "company";
}

const SPARKS = [
  { id: 1, x: "6%", y: "14%", size: 12, delay: 0.0, tone: "#e5e7eb" },
  { id: 2, x: "23%", y: "4%", size: 9, delay: 0.14, tone: "#39a89d" },
  { id: 3, x: "48%", y: "-4%", size: 13, delay: 0.08, tone: "#ffffff" },
  { id: 4, x: "71%", y: "6%", size: 10, delay: 0.22, tone: "#3b74b8" },
  { id: 5, x: "91%", y: "12%", size: 14, delay: 0.1, tone: "#e5e7eb" },
  { id: 6, x: "14%", y: "88%", size: 9, delay: 0.26, tone: "#3b74b8" },
  { id: 7, x: "60%", y: "94%", size: 11, delay: 0.18, tone: "#39a89d" },
  { id: 8, x: "94%", y: "84%", size: 10, delay: 0.3, tone: "#ffffff" },
];

const TRANSLATE_LETTERS = "Translate".split("");

/**
 * Transparent YosTranslate! and Yos! logos (zero black background).
 * - variant="nav": uses the clean transparent static cutout '/yos-translate-logo.png'
 * - variant="company": uses the transparent company emblem '/yos-company-logo.png' (Yos! without Translate)
 * - variant="hero": cycles every 20s ('Y' -> 'Yos!' -> gap opens -> 'Translate' writes -> sparks -> holds exact artwork)
 */
export function YosTranslateLogo({ variant = "hero" }: YosTranslateLogoProps) {
  const [cycle, setCycle] = useState(0);
  const [step, setStep] = useState<"y" | "yos" | "open" | "typing" | "sparks" | "hold">(
    variant === "hero" ? "y" : "hold"
  );
  const [typedCount, setTypedCount] = useState(variant === "hero" ? 0 : 9);

  useEffect(() => {
    if (variant !== "hero") return;

    let cancelled = false;
    const timers: number[] = [];

    setStep("y");
    setTypedCount(0);

    timers.push(window.setTimeout(() => !cancelled && setStep("yos"), 650));
    timers.push(window.setTimeout(() => !cancelled && setStep("open"), 1550));
    timers.push(
      window.setTimeout(() => {
        if (cancelled) return;
        setStep("typing");
        TRANSLATE_LETTERS.forEach((_, idx) => {
          timers.push(
            window.setTimeout(() => {
              if (!cancelled) setTypedCount(idx + 1);
            }, idx * 125)
          );
        });
      }, 2250)
    );
    timers.push(window.setTimeout(() => !cancelled && setStep("sparks"), 3700));
    timers.push(window.setTimeout(() => !cancelled && setStep("hold"), 5200));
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
  const showSparks = step === "sparks";
  const isHold = step === "hold";
  const visibleLetters =
    step === "hold" || step === "sparks"
      ? TRANSLATE_LETTERS.length
      : step === "typing"
        ? typedCount
        : 0;

  return (
    <div
      key={cycle}
      className="yos-logo-stage"
      dir="ltr"
      aria-label="YosTranslate!"
      title="לחץ להפעלה מחדש של אנימציית הלוגו (חוזר אוטומטית כל 20 שניות)"
      onClick={() => setCycle((c) => c + 1)}
    >
      {isHold ? (
        <motion.div
          className="yos-logo-final-wrap"
          initial={{ opacity: 0.45, scale: 0.985 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
        >
          <img
            src="/yos-translate-logo.png"
            alt="YosTranslate!"
            className="yos-logo-img-hero"
            draggable={false}
          />
        </motion.div>
      ) : (
        <div className="yos-logo-lockup yos-logo-lockup--hero">
          <motion.span
            className="yos-glyph-wrap"
            initial={{ opacity: 0, scale: 0.78, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
          >
            <span className="yos-glyph-3d" data-text="Y">
              Y
            </span>
          </motion.span>

          <AnimatePresence>
            {showOs && (
              <motion.span
                className="yos-os-group"
                initial={{ width: 0, opacity: 0 }}
                animate={{ width: "auto", opacity: 1 }}
                transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
              >
                <motion.span
                  className="yos-glyph-wrap"
                  initial={{ opacity: 0, x: -6 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.25, delay: 0.05 }}
                >
                  <span className="yos-glyph-3d" data-text="o">
                    o
                  </span>
                </motion.span>
                <motion.span
                  className="yos-glyph-wrap"
                  initial={{ opacity: 0, x: -6 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ duration: 0.25, delay: 0.25 }}
                >
                  <span className="yos-glyph-3d" data-text="s">
                    s
                  </span>
                </motion.span>
              </motion.span>
            )}
          </AnimatePresence>

          <motion.span
            className="yos-translate-slot"
            initial={{ width: 0, marginInline: 0 }}
            animate={{
              width: showGap ? "auto" : 0,
              marginLeft: showGap ? 14 : 2,
              marginRight: showGap ? 10 : 0,
            }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          >
            <span className="yos-translate-word yos-translate-word--hero">
              {TRANSLATE_LETTERS.map((ch, idx) => (
                <motion.span
                  key={idx}
                  className="yos-tr-char"
                  initial={{ opacity: 0, y: 4 }}
                  animate={{
                    opacity: idx < visibleLetters ? 1 : 0,
                    y: idx < visibleLetters ? 0 : 4,
                  }}
                  transition={{ duration: 0.16 }}
                >
                  {ch}
                </motion.span>
              ))}
            </span>
          </motion.span>

          <AnimatePresence>
            {showOs && (
              <motion.span
                className="yos-glyph-wrap"
                layout
                initial={{ opacity: 0, scale: 0.7 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.4, delay: 0.38, ease: [0.22, 1, 0.36, 1] }}
              >
                <span className="yos-glyph-3d" data-text="!">
                  !
                </span>
              </motion.span>
            )}
          </AnimatePresence>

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
                      scale: [0, 1.35, 0.2, 0],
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
      )}
    </div>
  );
}
