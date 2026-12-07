import { useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import {
  Check,
  ChevronUp,
  Download,
  Globe,
  HardDriveDownload,
  ShieldCheck,
  X,
} from "lucide-react";

export interface DownloadOption {
  id: "online" | "google" | "google_offline" | "offline";
  title: string;
  tag: string;
  size: string;
  hint: string;
  href: string;
}

interface RadialDownloadLauncherProps {
  options: DownloadOption[];
}

const OPTION_ICONS = {
  online: Download,
  google: Globe,
  google_offline: ShieldCheck,
  offline: HardDriveDownload,
};

/**
 * Central Hero capsule button that expands the stage slightly upward and fans out
 * 4 large, readable download pills in a curved upper arc (no tiny round icons),
 * using native synchronous <a> downloads safe on iOS Safari, Edge, and Chrome.
 */
export function RadialDownloadLauncher({ options }: RadialDownloadLauncherProps) {
  const [open, setOpen] = useState(false);
  const [hoveredHint, setHoveredHint] = useState<string | null>(null);
  const [downloadingTitle, setDownloadingTitle] = useState<string | null>(null);

  const handleDownloadClick = (item: DownloadOption) => {
    setDownloadingTitle(item.title);
    window.setTimeout(() => {
      setOpen(false);
    }, 500);
    window.setTimeout(() => {
      setDownloadingTitle(null);
    }, 3200);
  };

  const statusText = downloadingTitle
    ? `מתחיל הורדה: ${downloadingTitle}`
    : hoveredHint
      ? hoveredHint
      : open
        ? "בחרו אחת מ-4 המהדורות להורדה ל-Windows"
        : "לחצו לפתיחת 4 מהדורות ההורדה (מקומי, Google אונליין ואופליין)";

  return (
    <div className={`hero-launcher ${open ? "is-open" : ""}`}>
      {/* Expands the hero stage upward smoothly to make room for the 4-button upper arc */}
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            key="arc-stage"
            className="hero-arc-stage"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.36, ease: [0.22, 1, 0.36, 1] }}
          >
            <div className="hero-arc-grid">
              {options.map((item, idx) => {
                const Icon = OPTION_ICONS[item.id];
                const isOuter = idx === 0 || idx === 3;
                const yRest = isOuter ? 16 : -6;
                const rotRest = idx === 0 ? 2.5 : idx === 1 ? 0.8 : idx === 2 ? -0.8 : -2.5;
                // Spread from bottom center toward each arc slot
                const originX = idx === 0 ? -140 : idx === 1 ? -48 : idx === 2 ? 48 : 140;

                return (
                  <motion.a
                    key={item.id}
                    href={item.href}
                    download=""
                    target="_blank"
                    rel="noopener noreferrer"
                    className={`arc-download-pill arc-pos-${idx + 1} ${
                      item.id === "google" || item.id === "google_offline"
                        ? "is-google-accent"
                        : item.id === "offline"
                          ? "is-blue-accent"
                          : ""
                    }`}
                    initial={{ opacity: 0, scale: 0.68, x: originX, y: 74, rotate: 0 }}
                    animate={{
                      opacity: 1,
                      scale: 1,
                      x: 0,
                      y: yRest,
                      rotate: rotRest,
                    }}
                    exit={{ opacity: 0, scale: 0.72, x: originX, y: 64, rotate: 0 }}
                    transition={{
                      type: "spring",
                      stiffness: 350,
                      damping: 25,
                      delay: idx * 0.045,
                    }}
                    whileHover={{
                      y: yRest - 5,
                      scale: 1.03,
                      rotate: 0,
                      transition: { duration: 0.16 },
                    }}
                    onMouseEnter={() => setHoveredHint(item.hint)}
                    onMouseLeave={() => setHoveredHint(null)}
                    onClick={() => handleDownloadClick(item)}
                  >
                    <span className="arc-pill-head">
                      <span className="arc-pill-icon">
                        <Icon size={17} strokeWidth={1.85} />
                      </span>
                      <span className="arc-pill-tag">{item.tag}</span>
                      <bdi className="arc-pill-size">{item.size}</bdi>
                    </span>
                    <span className="arc-pill-title">{item.title}</span>
                  </motion.a>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Central capsule trigger pill */}
      <button
        type="button"
        className={`venom-btn hero-launcher-trigger ${open ? "is-open" : ""} ${
          downloadingTitle ? "is-done" : ""
        }`}
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        <span className="btn-beam-ring" aria-hidden="true" />
        <span className="venom-btn-inner">
          {downloadingTitle ? (
            <Check size={18} strokeWidth={2.2} />
          ) : open ? (
            <X size={18} strokeWidth={1.9} />
          ) : (
            <Download size={18} strokeWidth={1.9} />
          )}
          <span>
            {downloadingTitle
              ? "ההורדה החלה!"
              : open
                ? "סגור אפשרויות הורדה"
                : "להורדה ל-Windows · בחרו מהדורה"}
          </span>
          {!downloadingTitle && !open && (
            <ChevronUp size={16} className="launcher-chevron" aria-hidden="true" />
          )}
        </span>
      </button>

      <span className={`radial-status hero-launcher-status ${downloadingTitle ? "is-done" : ""}`}>
        {statusText}
      </span>
    </div>
  );
}
