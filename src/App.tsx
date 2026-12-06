import { useEffect, useRef, useState } from "react";
import { MotionConfig, motion, useInView } from "motion/react";
import {
  Check,
  Download,
  Github,
  HardDrive,
  Keyboard,
  Menu,
  ShieldCheck,
  Sparkles,
  WifiOff,
  X,
} from "lucide-react";
import { TechDotWaveCanvas } from "./components/TechDotWaveCanvas";
import { YosTranslateLogo } from "./components/YosTranslateLogo";
import { SnapSweepHeadline } from "./components/SnapSweepHeadline";
import { VenomButton } from "./components/VenomButton";
import { GooeyOfflineButton } from "./components/GooeyOfflineButton";
import { RadialShareMenu } from "./components/RadialShareMenu";
import { InteractiveWaysDemo } from "./components/InteractiveWaysDemo";
import { BeforeAfterSlider } from "./components/BeforeAfterSlider";

const ONLINE_URL =
  "https://github.com/yosef-chadad/LiveScreenTranslator/releases/download/v1.1.0/YosTranslate-Setup.exe";
const OFFLINE_URL =
  "https://github.com/yosef-chadad/LiveScreenTranslator/releases/download/v1.1.0/YosTranslate-Offline-Setup.exe";
const GITHUB_URL = "https://github.com/yosef-chadad/LiveScreenTranslator";
const GITHUB_PROFILE_URL = "https://github.com/yosef-chadad";

function CountStat({
  target,
  suffix = "",
  label,
  sub,
}: {
  target: number;
  suffix?: string;
  label: string;
  sub: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once: true, amount: 0.4 });
  const [val, setVal] = useState(0);

  useEffect(() => {
    if (!isInView) return;
    let raf = 0;
    const start = performance.now();
    const duration = 950;
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setVal(Math.round(target * eased));
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [isInView, target]);

  return (
    <div ref={ref} className="stat-card corner-accent">
      <div className="stat-value">
        {val}
        {suffix && <span className="stat-suffix">{suffix}</span>}
      </div>
      <div className="stat-label">{label}</div>
      <div className="stat-sub">{sub}</div>
    </div>
  );
}

const STUDIO_ROWS = [
  {
    en: "Production Workspace & Service Health",
    he: "סביבת העבודה הראשית ומצב השירותים",
  },
  {
    en: "Regional Edge Gateway  •  Operational",
    he: "שער הרשת המקומי  •  פעיל ותקין",
  },
  {
    en: "Local Model Cache  •  Loaded in RAM",
    he: "זיכרון מודל מקומי  •  טעון ומוכן לעבודה",
  },
  {
    en: "Background Capture  •  Right Ctrl + ←",
    he: "לכידת מסך ברקע  •  Right Ctrl + ←",
  },
];

export function App() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [studioHe, setStudioHe] = useState(true);
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [releaseSizes, setReleaseSizes] = useState({
    online: "76 MB",
    offline: "640 MB",
  });

  useEffect(() => {
    fetch(
      "https://api.github.com/repos/yosef-chadad/LiveScreenTranslator/releases/tags/v1.1.0"
    )
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data?.assets) return;
        const on = data.assets.find((a: { name: string }) =>
          a.name.includes("YosTranslate-Setup.exe")
        );
        const off = data.assets.find((a: { name: string }) =>
          a.name.includes("YosTranslate-Offline-Setup.exe")
        );
        if (on?.size || off?.size) {
          setReleaseSizes({
            online: on?.size
              ? `${Math.round(on.size / 1048576)} MB`
              : "76 MB",
            offline: off?.size
              ? `${Math.round(off.size / 1048576)} MB`
              : "640 MB",
          });
        }
      })
      .catch(() => {});
  }, []);

  const faqs = [
    {
      q: "איך מתחילים ומפסיקים את התרגום?",
      a: "לוחצים יחד על מקש Ctrl הימני ועל חץ שמאלה (←). מסגרת דקה נדלקת מסביב למסך והטקסט באנגלית מתורגם בעדינות מעליו. לחיצה נוספת על אותם שני מקשים מכבה הכול מיד.",
    },
    {
      q: "מה ההבדל בין ההתקנה הרגילה לחבילת האופליין המלאה?",
      a: "אשף ההתקנה הרגיל (76 MB) מתקין את התוכנה ומוריד את מודל השפה המקומי פעם אחת בהתקנה. חבילת האופליין (640 MB) כוללת כבר את כל המודל בפנים — מורידים לדיסק און קי, מעבירים למחשב בלי אינטרנט ומתקינים ישירות.",
    },
    {
      q: "האם המידע על המסך שלי נשלח לשרת כלשהו?",
      a: "לא. זיהוי הטקסט רץ דרך מנוע ה-OCR המובנה של Windows, והתרגום לעברית רץ במודל NLLB-200 שנשמר בתיקייה המקומית של המחשב. אין שרת ענן, אין חיבור API ואין חשבון משתמש.",
    },
    {
      q: "אפשר להמשיך ללחוץ על כפתורים ולגלול בזמן שהתרגום פועל?",
      a: "כן. השכבה שמציגה את העברית שקופה לאירועי עכבר ומקלדת, כך שלחיצות עוברות ישר לחלון שמתחתיה, ובזמן גלילה התרגום עוקב בקצב של עד 60 FPS.",
    },
  ];

  return (
    <MotionConfig reducedMotion="user">
      <div className="site-root">
        <TechDotWaveCanvas />

        {/* Header */}
        <header className="nav-shell">
          <nav className="nav-pill corner-accent" aria-label="ניווט ראשי">
            <a href="#top" className="nav-brand" aria-label="YosTranslate!">
              <YosTranslateLogo variant="nav" />
            </a>

            <div className="nav-links">
              <a href="#ways">איך זה עובד</a>
              <a href="#ba">לפני ואחרי</a>
              <a href="#guide">הדמיית מקשים</a>
              <a href="#download">גרסאות להורדה</a>
              <a href="#faq">שאלות נפוצות</a>
            </div>

            <div className="nav-actions">
              <div className="nav-desktop-actions">
                <VenomButton href={ONLINE_URL} compact>
                  <Download size={15} />
                  <span>הורדה ל-Windows</span>
                </VenomButton>

                <a
                  href={GITHUB_PROFILE_URL}
                  target="_blank"
                  rel="noreferrer"
                  className="nav-github-btn"
                  aria-label="חשבון GitHub של יוסי"
                  title="חשבון GitHub של יוסי"
                >
                  <Github size={16} />
                  <span>GitHub</span>
                </a>
              </div>

              <button
                type="button"
                className="nav-mobile-btn"
                aria-label="פתח תפריט"
                aria-expanded={menuOpen}
                onClick={() => setMenuOpen((o) => !o)}
              >
                {menuOpen ? <X size={18} /> : <Menu size={18} />}
              </button>
            </div>
          </nav>

          {menuOpen && (
            <div className="mobile-drawer corner-accent">
              <a href="#ways" onClick={() => setMenuOpen(false)}>
                איך זה עובד
              </a>
              <a href="#ba" onClick={() => setMenuOpen(false)}>
                לפני ואחרי
              </a>
              <a href="#guide" onClick={() => setMenuOpen(false)}>
                הדמיית מקשים
              </a>
              <a href="#download" onClick={() => setMenuOpen(false)}>
                גרסאות להורדה
              </a>
              <a href="#faq" onClick={() => setMenuOpen(false)}>
                שאלות נפוצות
              </a>
            </div>
          )}
        </header>

        <main id="top" className="main-flow">
          {/* HERO */}
          <section className="hero-section">
            <div className="hero-inner">
              <div className="hero-kicker">
                <span className="kicker-dot" aria-hidden="true" />
                <span>מתרגם מסך מקומי ל-Windows 10 / 11</span>
              </div>

              {/* Transparent Animated Logo (20s loop, Y -> Yos! -> Yos Translate !) */}
              <YosTranslateLogo variant="hero" />

              <h1 className="hero-title">
                כל חלון באנגלית הופך לעברית.{" "}
                <span className="hero-title-subtle">ישירות על המסך.</span>
              </h1>

              {/* Snap Translate style animated vertical scan bar */}
              <SnapSweepHeadline />

              <p className="hero-desc">
                לחיצה על <kbd dir="ltr">Right Ctrl + ←</kbd> מניחה שכבת עברית נקייה
                מעל תפריטים, הגדרות, קוד ודפי אינטרנט — בלי צורך להעתיק טקסט, בלי
                ענן ובלי חיבור אינטרנט.
              </p>

              {/* Central CTA row with custom Venom & Gooey buttons + running light beams */}
              <div className="hero-ctas">
                <VenomButton href={ONLINE_URL}>
                  <Download size={18} strokeWidth={1.9} />
                  <span>
                    הורד אשף התקנה (<bdi>{releaseSizes.online}</bdi>)
                  </span>
                </VenomButton>

                <GooeyOfflineButton
                  href={OFFLINE_URL}
                  sizeLabel={releaseSizes.offline}
                />
              </div>

              <div className="hero-meta">
                <span>מופעל מתיקיית Windows או ממיקום לבחירה</span>
                <span className="sep">•</span>
                <span>מדריך הפעלה חזותי בסיום ההתקנה</span>
                <span className="sep">•</span>
                <span>זמין גם כחבילה סגורה ל-USB</span>
              </div>
            </div>

            {/* Interactive CloudDesk Studio Live Preview Card */}
            <motion.div
              className="studio-stage-wrap"
              initial={{ opacity: 0, y: 18 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
            >
              <div className="studio-topbar">
                <span className="studio-caption">
                  סימולציה חיה של חלון עבודה ברקע: נסו לכבות ולהדליק את התרגום
                </span>
                <button
                  type="button"
                  className={`studio-toggle-btn ${studioHe ? "is-on" : ""}`}
                  onClick={() => setStudioHe((v) => !v)}
                >
                  <Keyboard size={15} />
                  <span>
                    {studioHe
                      ? "תרגום חי פעיל — לחץ להצגת המקור באנגלית"
                      : "כבוי — לחץ להפעלת התרגום בעברית"}
                  </span>
                  <kbd dir="ltr">Right Ctrl + ←</kbd>
                </button>
              </div>

              <div
                className={`studio-frame ${studioHe ? "is-translated" : ""}`}
                dir={studioHe ? "rtl" : "ltr"}
              >
                <div className="studio-chrome">
                  <div className="chrome-dots" aria-hidden="true">
                    <span />
                    <span />
                    <span />
                  </div>
                  <div className="chrome-title">
                    CloudDesk Studio — System Monitor
                  </div>
                  <span
                    className={`chrome-pill ${studioHe ? "is-live" : ""}`}
                  >
                    {studioHe ? "מצב עברית פעיל" : "English Source"}
                  </span>
                </div>

                <div className="studio-body">
                  <aside className="studio-side">
                    <div className="side-item is-active">
                      {studioHe ? "סקירה כללית" : "Overview"}
                    </div>
                    <div className="side-item">
                      {studioHe ? "שירותי רקע" : "Background Services"}
                    </div>
                    <div className="side-item">
                      {studioHe ? "מדדי מעבד" : "CPU Metrics"}
                    </div>
                    <div className="side-item">
                      {studioHe ? "העדפות שמורות" : "Preferences"}
                    </div>
                  </aside>

                  <div className="studio-content">
                    <div className="studio-content-head">
                      <h2>
                        {studioHe
                          ? "ניטור מערכת ומצב מודל מקומי"
                          : "Workspace Status & Local Runtime"}
                      </h2>
                      <span className="edge-tag">
                        {studioHe ? "רץ מקומית" : "Local Node"}
                      </span>
                    </div>

                    <div className="studio-rows">
                      {STUDIO_ROWS.map((row, idx) => (
                        <div key={idx} className="studio-row">
                          <span className="row-dot" aria-hidden="true" />
                          <span>{studioHe ? row.he : row.en}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </motion.div>
          </section>

          {/* STATS BAND */}
          <section className="section-wrap" aria-label="נתוני עבודה">
            <div className="stats-grid">
              <CountStat
                target={60}
                suffix=" FPS"
                label="קצב סנכרון גלילה"
                sub="שכבת התרגום מחליקה בזמן גלילת עמודים"
              />
              <CountStat
                target={640}
                suffix=" MB"
                label="גודל חבילת האופליין"
                sub="מודל NLLB-200 והקבצים ארוזים ל-USB"
              />
              <CountStat
                target={0}
                label="שליחות לענן"
                sub="ללא מפתחות API וללא יציאה לרשת"
              />
              <CountStat
                target={100}
                suffix="%"
                label="עבודה מנותקת"
                sub="מתאים גם למחשבים חסומים וללפטופ בנסיעה"
              />
            </div>
          </section>

          {/* INTERACTIVE 3-TAB SHOWCASE (#ways) */}
          <section id="ways" className="section-wrap">
            <div className="section-header">
              <span className="section-kicker">מה קורה מאחורי הקלעים</span>
              <h2>שלוש התאמות קטנות שעושות את השימוש טבעי</h2>
              <p>
                במקום לצלם מסך ולהדביק בחלון חיצוני, כל ההתאמות נועדו כדי שתישארו
                בתוך התוכנה שבה אתם עובדים.
              </p>
            </div>
            <div className="panel-shell corner-accent">
              <InteractiveWaysDemo />
            </div>
          </section>

          {/* BEFORE / AFTER SLIDER (#ba) */}
          <section id="ba" className="section-wrap">
            <div className="section-header">
              <span className="section-kicker">השוואה ישירה</span>
              <h2>לפני ואחרי תרגום מסך מלא</h2>
              <p>
                גררו את הקו במרכז כדי לראות איך אותו ממשק באנגלית מתמפה לשכבת
                עברית מותאמת ברמת הכותרת, הכפתורים והשורות.
              </p>
            </div>
            <div className="panel-shell corner-accent">
              <BeforeAfterSlider />
            </div>
          </section>

          {/* 3D KEYBOARD GUIDE (#guide) */}
          <section id="guide" className="section-wrap">
            <div className="guide-grid corner-accent">
              <div className="guide-media">
                <img
                  src="/guide.gif?v=2"
                  alt="אנימציית מקלדת מכנית המציגה לחיצה על Right Ctrl וחץ שמאלה בלבד"
                  loading="lazy"
                />
              </div>

              <div className="guide-copy">
                <span className="section-kicker">קיצור מקשים קבוע</span>
                <h2>שתי אצבעות על המקלדת, וזהו.</h2>
                <p>
                  בסיום ההתקנה נפתחת גם חלונית ההסבר המצורפת בתוכנה עצמה, כדי
                  שמי שמתקין בפעם הראשונה ידע מיד מה ללחוץ.
                </p>

                <ol className="guide-steps">
                  <li>
                    <strong>1. הפעלה:</strong> לחיצה על{" "}
                    <kbd dir="ltr">Right Ctrl + ←</kbd> מציירת מסגרת עדינה
                    ומעלה את שכבת העברית מעל החלון הפעיל.
                  </li>
                  <li>
                    <strong>2. עבודה רגילה:</strong> אפשר להקליד, לגלול וללחוץ
                    כרגיל — המסך מתעדכן אוטומטית כל רגע.
                  </li>
                  <li>
                    <strong>3. כיבוי:</strong> לחיצה חוזרת על אותו הקיצור מסירה
                    את השכבה באפס זמן.
                  </li>
                </ol>
              </div>
            </div>
          </section>

          {/* DOWNLOAD HUB (#download) */}
          <section id="download" className="section-wrap">
            <div className="section-header">
              <span className="section-kicker">הורדה והתקנה</span>
              <h2>שתי חבילות, אותה תוכנה</h2>
              <p>
                תוכלו לבחור אם להוריד מתקין רשת קל למחשב מחובר, או מתקין סגור
                לגמרי שמחזיק את מודל השפה כבר בתוך הקובץ.
              </p>
            </div>

            <div className="download-grid">
              {/* Edition 1: Standard Installer */}
              <article className="dl-card corner-accent is-primary-edge">
                <div className="dl-card-top">
                  <span className="dl-badge">אשף התקנה רגיל</span>
                  <span className="dl-size">{releaseSizes.online}</span>
                </div>
                <h3>מתאים למחשב עם אינטרנט</h3>
                <p>
                  מריצים קובץ EXE אחד. האשף מתקין ברירת מחדל במערכת (כולל סימון
                  V מוכן לתיקיית Windows, עם אפשרות לשנות נתיב) ומוריד את מודל
                  התרגום פעם אחת.
                </p>
                <ul className="dl-list">
                  <li>
                    <Check size={16} /> מעקב התקדמות מלא עד לסיום
                  </li>
                  <li>
                    <Check size={16} /> קיצור להפעלה ולמדריך בתפריט ההתחלה
                  </li>
                  <li>
                    <Check size={16} /> לאחר ההתקנה — פועל גם ללא חיבור רשת
                  </li>
                </ul>
                <div className="dl-card-action">
                  <VenomButton href={ONLINE_URL}>
                    <Download size={18} />
                    <span>הורד גרסה רגילה ({releaseSizes.online})</span>
                  </VenomButton>
                </div>
              </article>

              {/* Edition 2: Offline Full Bundle */}
              <article className="dl-card corner-accent is-blue-edge">
                <div className="dl-card-top">
                  <span className="dl-badge is-blue">
                    <WifiOff size={13} /> ללא אינטרנט בכלל
                  </span>
                  <span className="dl-size">{releaseSizes.offline}</span>
                </div>
                <h3>חבילה מלאה לדיסק און קי</h3>
                <p>
                  כל ספריית ההרצה ומודל התרגום כבר דחוסים בתוך קובץ התקנה אחד.
                  מתאים במיוחד להעברה למחשבים מנותקים מרשת, עמדות עבודה או
                  לפטופים בלי קליטה.
                </p>
                <ul className="dl-list">
                  <li>
                    <Check size={16} /> התקנה שלמה בלי דרישת אינטרנט בשום שלב
                  </li>
                  <li>
                    <Check size={16} /> חוסך הורדה חוזרת כשמתקינים בכמה מחשבים
                  </li>
                  <li>
                    <Check size={16} /> כולל הכול מראש: ממשק, קיצורים ומדריך
                  </li>
                </ul>
                <div className="dl-card-action">
                  <GooeyOfflineButton
                    href={OFFLINE_URL}
                    sizeLabel={releaseSizes.offline}
                    fullWidth
                  />
                </div>
              </article>
            </div>

            <div className="share-bar corner-accent">
              <div className="share-text">
                <HardDrive size={18} />
                <span>
                  רוצים לבדוק את הקוד הפתוח או לשתף את העמוד עם חבר? השתמשו
                  בכפתור השיתוף המהיר:
                </span>
              </div>
              <RadialShareMenu
                siteUrl="https://live-screen-translator-alpha.vercel.app"
                offlineUrl={OFFLINE_URL}
                githubUrl={GITHUB_URL}
              />
            </div>
          </section>

          {/* FAQ (#faq) */}
          <section id="faq" className="section-wrap">
            <div className="section-header">
              <span className="section-kicker">תשובות קצרות</span>
              <h2>שאלות נפוצות</h2>
            </div>

            <div className="faq-list">
              {faqs.map((item, idx) => {
                const isOpen = openFaq === idx;
                return (
                  <div
                    key={idx}
                    className={`faq-item corner-accent ${isOpen ? "is-open" : ""}`}
                  >
                    <button
                      type="button"
                      className="faq-trigger"
                      aria-expanded={isOpen}
                      onClick={() => setOpenFaq(isOpen ? null : idx)}
                    >
                      <span>{item.q}</span>
                      <span className="faq-plus" aria-hidden="true">
                        {isOpen ? "−" : "+"}
                      </span>
                    </button>
                    {isOpen && <div className="faq-panel">{item.a}</div>}
                  </div>
                );
              })}
            </div>
          </section>

          {/* CLOSING CALLOUT */}
          <section className="closing-section corner-accent">
            <div className="closing-badge">
              <ShieldCheck size={16} />
              <span>נקי מפרסומות, מעקב ושירותי ענן</span>
            </div>
            <h2>מוכנים לנסות על המחשב?</h2>
            <p>
              בחרו את קובץ ההתקנה שמתאים למחשב שלכם, הריצו את האשף והפעילו
              בכל עת עם <kbd dir="ltr">Right Ctrl + ←</kbd>.
            </p>
            <div className="closing-actions">
              <VenomButton href={ONLINE_URL}>
                <Sparkles size={17} />
                <span>הורד את YosTranslate! עכשיו</span>
              </VenomButton>
            </div>
          </section>
        </main>

        <footer className="site-footer">
          <div className="footer-inner">
            <YosTranslateLogo variant="nav" />
            <div className="footer-credit">
              <span>בנוי ומתוחזק על ידי</span>
              <YosTranslateLogo variant="company" />
            </div>
            <a href={GITHUB_URL} target="_blank" rel="noreferrer">
              GitHub Repository
            </a>
          </div>
        </footer>
      </div>
    </MotionConfig>
  );
}

export default App;
