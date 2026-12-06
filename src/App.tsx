import { useEffect, useRef, useState } from 'react';
import { MotionConfig, motion, useInView, useScroll, useTransform } from 'motion/react';
import {
  BarChart3,
  CheckCircle2,
  Download,
  FolderCog,
  Keyboard,
  Layers,
  LayoutDashboard,
  Menu,
  Search,
  Settings,
  ShieldCheck,
  Users,
  X,
} from 'lucide-react';
import { BeforeAfterSlider } from './components/BeforeAfterSlider';
import { GooeyOfflineButton } from './components/GooeyOfflineButton';
import { InteractiveWaysDemo } from './components/InteractiveWaysDemo';
import { LightStreamsCanvas } from './components/LightStreamsCanvas';
import { RadialShareMenu } from './components/RadialShareMenu';
import { VenomButton } from './components/VenomButton';

const REPO_SLUG = 'yosef-chadad/LiveScreenTranslator';
const SITE_URL = 'https://live-screen-translator-alpha.vercel.app';
const ONLINE_URL = `https://github.com/${REPO_SLUG}/releases/latest/download/YosTranslate-Setup.exe`;
const OFFLINE_URL = `https://github.com/${REPO_SLUG}/releases/latest/download/YosTranslate-Offline-Setup.exe`;

function CountStat({ target, suffix = '', label, sub }: { target: number; suffix?: string; label: string; sub: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: '-40px' });
  const [val, setVal] = useState(0);

  useEffect(() => {
    if (!inView) return;
    if (target === 0) {
      setVal(0);
      return;
    }
    let start = 0;
    const duration = 850;
    const t0 = performance.now();
    let raf = 0;
    const tick = (now: number) => {
      const p = Math.min(1, (now - t0) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      start = Math.round(eased * target);
      setVal(start);
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [inView, target]);

  return (
    <div ref={ref} className="stat-item">
      <div className="stat-val tabular" dir="ltr">
        {val}
        {suffix}
      </div>
      <div className="stat-label">{label}</div>
      <div className="stat-sub">{sub}</div>
    </div>
  );
}

const NAV_ITEMS = [
  { icon: LayoutDashboard, en: 'Overview', he: 'סקירה כללית', current: true },
  { icon: Layers, en: 'Deployments', he: 'פריסות מערכת' },
  { icon: BarChart3, en: 'Analytics', he: 'נתוני שימוש' },
  { icon: FolderCog, en: 'Environment', he: 'משתני סביבה' },
  { icon: Users, en: 'Team Access', he: 'הרשאות צוות' },
  { icon: Settings, en: 'Settings', he: 'הגדרות חשבון' },
];

const APP_ROWS = [
  { en: 'Update offline neural OCR model path', he: 'עדכון נתיב מודל זיהוי הטקסט האופליין', stEn: 'Ready', stHe: 'מוכן', tmEn: '2m ago', tmHe: 'לפני 2 דק׳' },
  { en: 'Improve scrolling frame rate stability', he: 'שיפור יציבות קצב הפריימים בגלילה', stEn: 'Ready', stHe: 'מוכן', tmEn: '18m ago', tmHe: 'לפני 18 דק׳' },
  { en: 'Add Windows startup shortcut option', he: 'הוספת אפשרות הפעלה אוטומטית בווינדוס', stEn: 'Verified', stHe: 'מאומת', tmEn: '1h ago', tmHe: 'לפני שעה' },
  { en: 'Configure local disk translation cache', he: 'הגדרת מטמון תרגום מהיר בדיסק המקומי', stEn: 'Active', stHe: 'פעיל', tmEn: 'Yesterday', tmHe: 'אתמול' },
];

const formatMb = (bytes: number) => `${Math.round(bytes / (1024 * 1024))} MB`;

export default function App() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [translated, setTranslated] = useState(true);
  const [onlineSize, setOnlineSize] = useState('76 MB');
  const [offlineSize, setOfflineSize] = useState('640 MB');

  const { scrollYProgress } = useScroll();
  const stageScale = useTransform(scrollYProgress, [0, 0.18], [0.97, 1.0]);
  const stageY = useTransform(scrollYProgress, [0, 0.25], [0, -18]);

  useEffect(() => {
    fetch(`https://api.github.com/repos/${REPO_SLUG}/releases/latest`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!data?.assets) return;
        const onAsset = data.assets.find(
          (a: { name: string; size: number }) =>
            a.name === 'YosTranslate-Setup.exe' || a.name === 'LiveScreenTranslator-Setup.exe'
        );
        const offAsset = data.assets.find(
          (a: { name: string; size: number }) =>
            a.name === 'YosTranslate-Offline-Setup.exe' || a.name === 'LiveScreenTranslator-Offline-Setup.exe'
        );
        if (onAsset?.size) setOnlineSize(formatMb(onAsset.size));
        if (offAsset?.size) setOfflineSize(formatMb(offAsset.size));
      })
      .catch(() => {});
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <div className="page-root">
        {/* Flowing Google-AI Style Turquoise & Electric Blue Light Streams */}
        <LightStreamsCanvas />
        <div className="tech-grid-bg" aria-hidden="true" />

        {/* Scroll-Driven Light Beam Bar */}
        <div className="scroll-beam-track" aria-hidden="true">
          <motion.div className="scroll-beam-fill" style={{ scaleX: scrollYProgress }} />
        </div>

        {/* ==================== Translucent Header ==================== */}
        <header className="site-header">
          <div className="container">
            <div className="header-bar">
              <a href="#" className="brand" aria-label="YosTranslate">
                <span className="brand-mark" aria-hidden="true">
                  ת
                </span>
                <bdi>YosTranslate</bdi>
              </a>

              <nav className="nav-links" aria-label="ניווט ראשי">
                <a href="#ways">איך זה עובד</a>
                <a href="#ba">לפני ואחרי</a>
                <a href="#guide">גיף 3D</a>
                <a href="#download">גרסאות להורדה</a>
                <a href="#faq">שאלות נפוצות</a>
              </nav>

              <a className="nav-cta" href="#download">
                <Download size={16} />
                <span>הורדה ל-Windows</span>
              </a>

              <button
                type="button"
                className="mobile-toggle"
                aria-label={menuOpen ? 'סגור תפריט' : 'פתח תפריט'}
                aria-expanded={menuOpen}
                onClick={() => setMenuOpen((v) => !v)}
              >
                {menuOpen ? <X size={18} /> : <Menu size={18} />}
              </button>
            </div>

            {menuOpen && (
              <nav className="mobile-drawer" aria-label="תפריט נייד">
                <a href="#ways" onClick={() => setMenuOpen(false)}>איך זה עובד</a>
                <a href="#ba" onClick={() => setMenuOpen(false)}>לפני ואחרי</a>
                <a href="#guide" onClick={() => setMenuOpen(false)}>גיף הדרכה 3D</a>
                <a href="#download" onClick={() => setMenuOpen(false)}>גרסאות להורדה</a>
                <a href="#faq" onClick={() => setMenuOpen(false)}>שאלות נפוצות</a>
              </nav>
            )}
          </div>
        </header>

        <main>
          {/* ==================== Hero + Scroll-Reactive App Stage ==================== */}
          <section className="hero">
            <div className="container">
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
              >
                <div className="hero-badge-row">
                  <span className="live-dot" aria-hidden="true" />
                  <span><bdi>YosTranslate</bdi> • תרגום מסך חי אופליין ל-<bdi>Windows</bdi></span>
                </div>

                <h1 className="hero-title">
                  כל מה שעל המסך. <em>עכשיו בעברית.</em>
                </h1>

                <p className="hero-lead">
                  לוחצים <bdi dir="ltr">Right Ctrl + ←</bdi>, המסגרת הזוהרת נדלקת סביב המסך, וכל
                  אפליקציה, אתר או תפריט באנגלית מתרגם את עצמו בזמן אמת — מקומית על המעבד, בלי
                  ענן, בלי מפתח <bdi>API</bdi> ובלי חיבור אינטרנט.
                </p>

                <div className="hero-actions">
                  <VenomButton href={ONLINE_URL}>
                    <Download size={18} />
                    <span>הורד את <bdi>YosTranslate</bdi> (<bdi>{onlineSize}</bdi>)</span>
                  </VenomButton>

                  <GooeyOfflineButton href={OFFLINE_URL} sizeLabel={offlineSize} />
                </div>
              </motion.div>

              <motion.div className="hero-stage" style={{ scale: stageScale, y: stageY }}>
                <div className="hero-stage-aura" aria-hidden="true" />

                <div className="hero-toggle-bar">
                  <span style={{ color: 'var(--text-2)', fontSize: 14.5 }}>
                    הדמיה אינטראקטיבית של <bdi>CloudDesk Studio</bdi> על המסך
                  </span>
                  <button
                    type="button"
                    className={`tech-toggle-btn ${translated ? 'is-on' : ''}`}
                    onClick={() => setTranslated((v) => !v)}
                  >
                    <span>
                      {translated ? 'תרגום חי פעיל — לחץ להחזרה לאנגלית' : 'הצג תרגום חי על המסך'}
                    </span>
                    <kbd dir="ltr">Right Ctrl + ←</kbd>
                  </button>
                </div>

                <div className={`real-app-frame ${translated ? 'is-translated' : ''}`}>
                  <div className={`real-app-window ${translated ? 'is-rtl' : ''}`}>
                    <aside className="app-sidebar">
                      <div className="app-brand-row">
                        <span className="app-logo-dot" aria-hidden="true">C</span>
                        <bdi>CloudDesk Studio</bdi>
                      </div>
                      {NAV_ITEMS.map((item) => {
                        const Icon = item.icon;
                        return (
                          <div key={item.en} className={`app-nav-item ${item.current ? 'is-current' : ''}`}>
                            <Icon size={16} />
                            <span>{translated ? item.he : item.en}</span>
                          </div>
                        );
                      })}
                    </aside>

                    <div className="app-main">
                      <div className="app-topbar">
                        <div className="app-search-box">
                          <Search size={15} />
                          <span>
                            {translated
                              ? 'חיפוש פריסות, יומני מערכת או דומיינים...'
                              : 'Search deployments, logs, or domains...'}
                          </span>
                        </div>
                        <span className="app-action-btn">
                          {translated ? 'פרוס גרסה חדשה' : 'New Deployment'}
                        </span>
                      </div>

                      <div className="app-content">
                        <h2 className="app-page-title">
                          {translated
                            ? 'סקירת סביבת ייצור ומצב השרתים'
                            : 'Production Workspace & Service Health'}
                        </h2>

                        <div className="app-metrics">
                          <div className="app-metric-card">
                            <span className="app-metric-label">{translated ? 'בקשות יומיות' : 'Daily Requests'}</span>
                            <div className="app-metric-val tabular" dir="ltr" style={{ textAlign: 'start' }}>142,810</div>
                            <div className="app-metric-delta">{translated ? '14%+ מהשבוע שעבר' : '+14% vs last week'}</div>
                          </div>
                          <div className="app-metric-card">
                            <span className="app-metric-label">{translated ? 'זמן תגובה ממוצע' : 'Median Latency'}</span>
                            <div className="app-metric-val tabular" dir="ltr" style={{ textAlign: 'start' }}>19 ms</div>
                            <div className="app-metric-delta">{translated ? 'צמתי קצה פעילים' : 'Edge nodes active'}</div>
                          </div>
                          <div className="app-metric-card">
                            <span className="app-metric-label">{translated ? 'אחוז הצלחת בנייה' : 'Build Success'}</span>
                            <div className="app-metric-val tabular" dir="ltr" style={{ textAlign: 'start' }}>99.4%</div>
                            <div className="app-metric-delta">{translated ? 'אפס התראות קריטיות' : 'Zero critical alerts'}</div>
                          </div>
                        </div>

                        <div className="app-table">
                          {APP_ROWS.map((r) => (
                            <div key={r.en} className="app-table-row">
                              <span className="app-row-title">{translated ? r.he : r.en}</span>
                              <span className="app-row-meta">
                                <span className="app-badge">{translated ? r.stHe : r.stEn}</span>
                                <span className="app-time tabular">{translated ? r.tmHe : r.tmEn}</span>
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </motion.div>
            </div>
          </section>

          {/* ==================== Stats Band (snap-translate) ==================== */}
          <section className="stats-band" aria-label="נתוני ביצועים">
            <div className="container stats-grid">
              <CountStat target={60} suffix=" FPS" label="מעקב גלילה חי" sub="החלקת תיבות תרגום בזמן אמת" />
              <CountStat target={630} suffix=" MB" label="מודל NLLB-200 מקומי" sub="רץ ישירות על המעבד" />
              <CountStat target={0} label="קריאות ענן או API" sub="פרטיות מלאה על המחשב שלך" />
              <CountStat target={100} suffix="%" label="תמיכה מלאה באופליין" sub="פועל גם ללא חיבור לרשת" />
            </div>
          </section>

          {/* ==================== Interactive 3-Mode Demo (snap-translate #ways) ==================== */}
          <section className="section" id="ways">
            <div className="container">
              <motion.div
                className="section-head"
                initial={{ opacity: 0, y: 18 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: '-60px' }}
                transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
              >
                <h2 className="section-heading">
                  שלוש יכולות. <span className="accent">חוויה אחת חלקה.</span>
                </h2>
                <p className="section-sub">
                  עברו בין המצבים, גללו בתוך החלון או לחצו על הכפתורים המתורגמים — בדיוק כפי ש-<bdi>YosTranslate</bdi> עובד על ה-<bdi>Windows</bdi> שלכם.
                </p>
              </motion.div>

              <InteractiveWaysDemo />
            </div>
          </section>

          {/* ==================== Draggable Before / After Slider (snap-translate #ba) ==================== */}
          <section className="section" id="ba">
            <div className="container">
              <motion.div
                className="section-head"
                initial={{ opacity: 0, y: 18 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: '-60px' }}
                transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
              >
                <h2 className="section-heading">
                  אותו חלון. <span className="accent">בשפה שלך.</span>
                </h2>
                <p className="section-sub">
                  גררו את המחוון הזוהר ימינה ושמאלה: העיצוב, הטבלאות והצבעים נשארים במקום המדויק, ורק האנגלית מתחלפת לעברית.
                </p>
              </motion.div>

              <BeforeAfterSlider />
            </div>
          </section>

          {/* ==================== 3D Blender Guide GIF Showcase ==================== */}
          <section className="section" id="guide">
            <div className="container">
              <motion.div
                className="guide-panel"
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: '-60px' }}
                transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
              >
                <div>
                  <h2 className="section-heading">
                    ככה זה נראה <span className="accent">במציאות</span>
                  </h2>
                  <p className="section-sub" style={{ marginInline: 0 }}>
                    בסיום ההתקנה קופצת חלונית מעוצבת שמזכירה את הקיצור. כשהתוכנה רצה ברקע, צמד
                    מקשים אחד בצד הימני של המקלדת שולט בהכול:
                  </p>

                  <div className="guide-steps">
                    <div className="guide-step">
                      <span className="step-num tabular">1</span>
                      <div>
                        <strong>קוראים את המסך המקורי באנגלית</strong>
                        <span>החלון נשאר פעיל ונקי לפני הפעלת התרגום.</span>
                      </div>
                    </div>

                    <div className="guide-step">
                      <span className="step-num tabular">2</span>
                      <div>
                        <strong>
                          לוחצים <bdi dir="ltr">Ctrl</bdi> ימני + חץ שמאלה (<bdi dir="ltr">←</bdi>)
                        </strong>
                        <span>מקש ה-<bdi>Ctrl</bdi> הימני והחץ השמאלי מפעילים את הזיהוי המהיר.</span>
                      </div>
                    </div>

                    <div className="guide-step">
                      <span className="step-num tabular">3</span>
                      <div>
                        <strong>המסגרת הצבעונית נדלקת והמסך מתורגם</strong>
                        <span>לחיצה חוזרת מכבה מיד — או דרך הסמל &quot;ת&quot; ליד השעון.</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="gif-stage">
                  <img
                    src="/guide.gif"
                    alt="אנימציית תלת-ממד המציגה מקלדת אמיתית הלוחצת על Ctrl ימני וחץ שמאלה והמסך מתורגם מאנגלית לעברית"
                    width={780}
                    height={480}
                  />
                </div>
              </motion.div>
            </div>
          </section>

          {/* ==================== Two-Edition Download Hub ==================== */}
          <section className="section" id="download">
            <div className="container">
              <div className="section-head">
                <h2 className="section-heading">
                  בוחרים מהדורה <span className="accent">ומתקדמים בקליק</span>
                </h2>
                <p className="section-sub">
                  שני האשפים כוללים את אותו ממשק התקנה בעברית עם בחירת תיקייה, סימון וי ברירת מחדל
                  להפעלה בווינדוס ומד התקדמות מלא.
                </p>
              </div>

              <div className="download-grid">
                <article className="dl-card">
                  <div>
                    <span className="dl-tag">מומלץ למחשבים מחוברים</span>
                    <h3>אשף התקנה רגיל (אונליין)</h3>
                    <p>
                      קובץ התקנה קל ומהיר. בזמן ההתקנה האשף מוריד אוטומטית את מודל התרגום המקומי (<bdi>~630 MB</bdi>) פעם אחת — ואחר כך הכול רץ אופליין.
                    </p>

                    <ul className="dl-list">
                      <li>
                        <CheckCircle2 size={17} />
                        <span>הורדה קלה של האשף (<bdi className="tabular">{onlineSize}</bdi>)</span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>סימון וי ברירת מחדל להפעלה עם עליית <bdi>Windows</bdi></span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>סביבת <bdi>Python</bdi> עצמאית כבר בפנים</span>
                      </li>
                    </ul>
                  </div>

                  <div>
                    <VenomButton href={ONLINE_URL}>
                      <Download size={18} />
                      <span>הורד את <bdi>YosTranslate-Setup.exe</bdi></span>
                    </VenomButton>
                    <div className="dl-meta">
                      <span><bdi>YosTranslate-Setup.exe</bdi></span>
                      <span className="tabular"><bdi>Windows 10 / 11 • {onlineSize}</bdi></span>
                    </div>
                  </div>
                </article>

                <article className="dl-card is-offline">
                  <div>
                    <span className="dl-tag">חבילה מלאה ללא אינטרנט (USB)</span>
                    <h3>אשף התקנה ללא צורך באינטרנט</h3>
                    <p>
                      קובץ אחד שמכיל את האשף, את סביבת ההרצה ואת מודל <bdi>NLLB-200</bdi> המלא בפנים — מעבירים לכל מחשב ומתקינים בלי אינטרנט כלל.
                    </p>

                    <ul className="dl-list">
                      <li>
                        <CheckCircle2 size={17} />
                        <span>עובד מהשנייה הראשונה עם אפס חיבור לרשת</span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>מודל תרגום נוירלי מלא ארוז בתוך ההתקנה</span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>אידיאלי לדיסק-און-קי ולמחשבים מנותקים</span>
                      </li>
                    </ul>
                  </div>

                  <div>
                    <GooeyOfflineButton href={OFFLINE_URL} sizeLabel={offlineSize} fullWidth />
                    <div className="dl-meta">
                      <span><bdi>YosTranslate-Offline-Setup.exe</bdi></span>
                      <span className="tabular"><bdi>Windows 10 / 11 • {offlineSize}</bdi></span>
                    </div>
                  </div>
                </article>
              </div>

              <div className="dl-footer-row">
                <div className="smartscreen-copy">
                  <ShieldCheck size={20} />
                  <span>
                    בפתיחה ראשונה, אם מופיעה התראת <bdi>Windows SmartScreen</bdi> (עקב הפצה עצמאית ללא
                    תעודת תאגיד), לוחצים <strong>מידע נוסף</strong> ואז <strong>הפעל בכל זאת</strong>.
                  </span>
                </div>

                <RadialShareMenu
                  siteUrl={SITE_URL}
                  offlineUrl={OFFLINE_URL}
                  githubUrl={`https://github.com/${REPO_SLUG}`}
                />
              </div>
            </div>
          </section>

          {/* ==================== FAQ ==================== */}
          <section className="section" id="faq">
            <div className="container faq-grid">
              <div>
                <h2 className="section-heading">יש שאלות? <span className="accent">יש תשובות.</span></h2>
                <p className="section-sub" style={{ marginInline: 0 }}>
                  כל מה שחשוב לדעת על פרטיות, מהדורת האופליין וההסרה מהמחשב.
                </p>
              </div>

              <div className="faq-list">
                <details open>
                  <summary>
                    <span>האם נשלחים צילומי מסך או טקסטים לאינטרנט או ל-<bdi>API</bdi>?</span>
                  </summary>
                  <div className="faq-body">
                    לא. זיהוי הטקסט רץ במנוע ה-<bdi>OCR</bdi> המובנה של <bdi>Windows</bdi> והתרגום מתבצע מקומית על המעבד בעזרת <bdi>Meta NLLB-200</bdi>. שום מידע או מפתח <bdi>API</bdi> אינו יוצא מהמחשב.
                  </div>
                </details>

                <details>
                  <summary>
                    <span>מה ההבדל בין האשף הרגיל לאשף ללא אינטרנט?</span>
                  </summary>
                  <div className="faq-body">
                    באשף הרגיל (<bdi className="tabular">{onlineSize}</bdi>) המודל יורד בזמן ההתקנה. באשף ללא אינטרנט (<bdi className="tabular">{offlineSize}</bdi>) הכול כבר ארוז בפנים כך שאפשר להתקין על כל מחשב גם ללא חיבור רשת.
                  </div>
                </details>

                <details>
                  <summary>
                    <span>איך מפעילים, מפסיקים ומסירים את <bdi>YosTranslate</bdi>?</span>
                  </summary>
                  <div className="faq-body">
                    להפעלה וכיבוי לוחצים <strong><bdi dir="ltr">Ctrl</bdi> ימני + חץ שמאלה (<bdi dir="ltr">←</bdi>)</strong>. להסרה מלאה בוחרים &quot;הסר&quot; מהגדרות <bdi>Windows</bdi> או מקיצור ההסרה בתפריט ההתחלה.
                  </div>
                </details>
              </div>
            </div>
          </section>

          {/* ==================== Orbital Closing Section (snap-translate Section 12) ==================== */}
          <section className="orbit-end">
            <div className="container">
              <div className="orbit-stage" aria-hidden="true">
                <div className="orbit-ring" />
                <div className="orbit-ring r2" />
                <div className="orbit-ring r3" />
                <div className="orbit-core">ת</div>
              </div>

              <h2 className="section-heading">
                העולם עובד באנגלית. <span className="accent">המחשב שלך בעברית.</span>
              </h2>
              <p className="section-sub" style={{ marginBottom: 28 }}>
                אופליין, מהיר ובקליק אחד ל-<bdi>Windows 10 / 11</bdi>.
              </p>
              <VenomButton href={ONLINE_URL}>
                <Download size={18} />
                <span>הורד את <bdi>YosTranslate</bdi> עכשיו</span>
              </VenomButton>
            </div>
          </section>
        </main>

        <footer className="site-footer">
          <div className="container footer-inner">
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Keyboard size={16} color="#14f1d9" />
              <span><bdi>YosTranslate</bdi> — תרגום מסך חי אופליין ל-<bdi>Windows</bdi></span>
            </div>

            <div className="footer-links">
              <a href={`https://github.com/${REPO_SLUG}`} target="_blank" rel="noreferrer"><bdi>GitHub</bdi></a>
              <a href={`https://github.com/${REPO_SLUG}/releases/latest`} target="_blank" rel="noreferrer"><bdi>Releases</bdi></a>
              <a href="#ways">איך זה עובד</a>
              <a href="#ba">לפני ואחרי</a>
              <a href="#download">הורדה</a>
            </div>
          </div>
        </footer>
      </div>
    </MotionConfig>
  );
}
