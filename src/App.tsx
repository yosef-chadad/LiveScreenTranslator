import { useEffect, useRef, useState } from 'react';
import { MotionConfig, motion, useMotionValue, useSpring, useTransform } from 'motion/react';
import {
  ArrowLeft,
  CheckCircle2,
  Cpu,
  Download,
  HardDriveDownload,
  Keyboard,
  Layers,
  Menu,
  Monitor,
  ShieldCheck,
  WifiOff,
  X,
} from 'lucide-react';

const REPO_SLUG = 'yosef-chadad/LiveScreenTranslator';
const ONLINE_URL = `https://github.com/${REPO_SLUG}/releases/latest/download/LiveScreenTranslator-Setup.exe`;
const OFFLINE_URL = `https://github.com/${REPO_SLUG}/releases/latest/download/LiveScreenTranslator-Offline-Setup.exe`;

interface SimScene {
  id: string;
  label: string;
  appTitle: string;
  rows: { en: string; he: string; tagEn: string; tagHe: string }[];
}

const SCENES: SimScene[] = [
  {
    id: 'settings',
    label: 'הגדרות Windows',
    appTitle: 'System Settings',
    rows: [
      { en: 'Display & Brightness', he: 'תצוגה ובהירות', tagEn: 'Active', tagHe: 'פעיל' },
      { en: 'Network & Internet', he: 'רשת ואינטרנט', tagEn: 'Connected', tagHe: 'מחובר' },
      { en: 'Privacy & Security', he: 'פרטיות ואבטחה', tagEn: 'Protected', tagHe: 'מוגן' },
      { en: 'Windows Update', he: 'עדכוני Windows', tagEn: 'Up to date', tagHe: 'מעודכן' },
    ],
  },
  {
    id: 'browser',
    label: 'כתבה בדפדפן',
    appTitle: 'Tech Article — Browser',
    rows: [
      { en: 'Local neural models run on CPU', he: 'מודלים נוירליים רצים מקומית על המעבד', tagEn: 'AI', tagHe: 'בינה' },
      { en: 'Zero screenshots leave your PC', he: 'אף צילום מסך לא יוצא מהמחשב שלך', tagEn: 'Private', tagHe: 'פרטי' },
      { en: 'Smooth 60 FPS scroll tracking', he: 'מעקב גלילה חלק ב-60 פריימים לשנייה', tagEn: 'Fast', tagHe: 'מהיר' },
      { en: 'Instant disk translation cache', he: 'מטמון תרגום מיידי בדיסק המקומי', tagEn: 'Cached', tagHe: 'שמור' },
    ],
  },
  {
    id: 'workspace',
    label: 'כלי עבודה וקוד',
    appTitle: 'Developer Workspace',
    rows: [
      { en: 'Explorer & Project Files', he: 'סייר וקובצי הפרויקט', tagEn: 'Workspace', tagHe: 'סביבה' },
      { en: 'Build succeeded without errors', he: 'הבנייה הושלמה ללא שגיאות', tagEn: 'Done', tagHe: 'בוצע' },
      { en: 'Show keyboard shortcuts', he: 'הצג קיצורי מקלדת', tagEn: 'Ctrl', tagHe: 'קיצור' },
      { en: 'Check system default settings', he: 'בדוק הגדרות ברירת מחדל', tagEn: 'Default', tagHe: 'ברירה' },
    ],
  },
];

const formatMb = (bytes: number) => `${Math.round(bytes / (1024 * 1024))} MB`;

export default function App() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [translated, setTranslated] = useState(true);
  const [sceneIdx, setSceneIdx] = useState(0);
  const [onlineSize, setOnlineSize] = useState('~75 MB');
  const [offlineSize, setOfflineSize] = useState('~639 MB');
  const [releaseReady, setReleaseReady] = useState(true);

  const stageRef = useRef<HTMLDivElement>(null);

  // Interactive Apple-style spring tilt on the floating desktop window
  const dragX = useMotionValue(0);
  const dragY = useMotionValue(0);
  const springX = useSpring(dragX, { damping: 24, stiffness: 260 });
  const springY = useSpring(dragY, { damping: 24, stiffness: 260 });
  const rotateY = useTransform(springX, [-120, 120], [-8, 8]);
  const rotateX = useTransform(springY, [-120, 120], [8, -8]);

  useEffect(() => {
    fetch(`https://api.github.com/repos/${REPO_SLUG}/releases/latest`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!data?.assets) {
          setReleaseReady(false);
          return;
        }
        const onAsset = data.assets.find((a: { name: string; size: number }) => a.name === 'LiveScreenTranslator-Setup.exe');
        const offAsset = data.assets.find((a: { name: string; size: number }) => a.name === 'LiveScreenTranslator-Offline-Setup.exe');
        if (onAsset?.size) setOnlineSize(formatMb(onAsset.size));
        if (offAsset?.size) setOfflineSize(formatMb(offAsset.size));
        setReleaseReady(Boolean(onAsset || offAsset));
      })
      .catch(() => {
        // Keep friendly fallback labels if GitHub API is unreachable
      });
  }, []);

  const currentScene = SCENES[sceneIdx];

  return (
    <MotionConfig reducedMotion="user">
      <div className="page-root">
        {/* ==================== Translucent Sticky Header ==================== */}
        <header className="site-header">
          <div className="container">
            <div className="header-bar">
              <a href="#" className="brand" aria-label="LiveScreenTranslator">
                <span className="brand-mark" aria-hidden="true">
                  ת
                </span>
                <span className="brand-text">
                  <span>LiveScreenTranslator</span>
                  <small>תרגום מסך חי • אופליין ופרטי</small>
                </span>
              </a>

              <nav className="nav-links" aria-label="ניווט ראשי">
                <a href="#solutions">איך זה עובד</a>
                <a href="#guide">קיצור המקשים</a>
                <a href="#download">גרסאות להורדה</a>
                <a href="#faq">שאלות נפוצות</a>
              </nav>

              <a className="header-cta" href="#download">
                <Download size={16} />
                הורדה ל-Windows
              </a>

              <button
                type="button"
                className="mobile-toggle"
                aria-label={menuOpen ? 'סגור תפריט' : 'פתח תפריט'}
                aria-expanded={menuOpen}
                onClick={() => setMenuOpen((v) => !v)}
              >
                {menuOpen ? <X size={19} /> : <Menu size={19} />}
              </button>
            </div>

            {menuOpen && (
              <motion.nav
                className="mobile-drawer"
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ type: 'spring', bounce: 0, duration: 0.3 }}
                aria-label="תפריט נייד"
              >
                <a href="#solutions" onClick={() => setMenuOpen(false)}>
                  איך זה עובד
                </a>
                <a href="#guide" onClick={() => setMenuOpen(false)}>
                  קיצור המקשים
                </a>
                <a href="#download" onClick={() => setMenuOpen(false)}>
                  גרסאות להורדה
                </a>
                <a href="#faq" onClick={() => setMenuOpen(false)}>
                  שאלות נפוצות
                </a>
              </motion.nav>
            )}
          </div>
        </header>

        <main>
          {/* ==================== Hero + Live Interactive Simulator ==================== */}
          <section className="hero">
            <div className="container hero-grid">
              <div>
                <h1 className="hero-title">
                  תרגום מסך חי.{' '}
                  <span className="accent-turquoise">ללא אינטרנט.</span>
                </h1>
                <p className="hero-lead">
                  תוכנת Windows נקייה עם אשף התקנה בעברית שמתרגמת כל טקסט באנגלית על המסך ישירות לעברית בזמן אמת.
                  עובדת מקומית לחלוטין על המחשב שלך — ללא שליחת צילומי מסך, ללא חשבון וללא מפתח API.
                </p>

                <div className="hero-actions">
                  <a className="btn btn-turquoise" href={ONLINE_URL}>
                    <Download size={18} />
                    הורד אשף התקנה ({onlineSize})
                  </a>
                  <a className="btn btn-blue" href={OFFLINE_URL}>
                    <WifiOff size={18} />
                    אשף התקנה ללא אינטרנט ({offlineSize})
                  </a>
                </div>

                <div className="hero-subnotes">
                  <div className="hero-note is-turquoise">
                    <strong>אשף התקנה רגיל</strong>
                    קובץ קל להתקנה במחשבים מחוברים — מוריד את המודל המקומי אוטומטית בזמן ההתקנה.
                  </div>
                  <div className="hero-note is-blue">
                    <strong>אשף מלא ללא אינטרנט (USB)</strong>
                    קובץ אחד שמכיל את התוכנה והמודל בפנים — מעבירים לכל מחשב ומתקינים בלי רשת כלל.
                  </div>
                </div>
              </div>

              <div className="stage-wrap" ref={stageRef}>
                <div className="stage-glow" aria-hidden="true" />
                <div className="stage-orbit" aria-hidden="true" />
                <div className="stage-orbit outer" aria-hidden="true" />

                <motion.div
                  className={`sim-window ${translated ? 'is-active' : ''}`}
                  style={{ rotateX, rotateY, x: springX, y: springY }}
                  drag
                  dragConstraints={{ left: -24, right: 24, top: -18, bottom: 18 }}
                  dragElastic={0.28}
                  dragSnapToOrigin
                  transition={{ type: 'spring', bounce: 0.18, duration: 0.45 }}
                  whileTap={{ scale: 0.985 }}
                >
                  <div className="sim-border-glow" aria-hidden="true" />
                  <div className="sim-inner">
                    <div className="sim-topbar">
                      <div className="sim-dots" aria-hidden="true">
                        <i className={translated ? 'on' : ''} />
                        <i />
                        <i />
                      </div>
                      <span className="sim-app-label">{currentScene.appTitle}</span>
                      <span className="sim-status-pill">{translated ? 'תרגום פעיל' : 'אנגלית מקורית'}</span>
                    </div>

                    <div className="sim-body">
                      {currentScene.rows.map((row, idx) => (
                        <motion.div
                          key={currentScene.id + idx}
                          className="sim-row"
                          layout
                          transition={{ type: 'spring', bounce: 0, duration: 0.34 }}
                        >
                          <span className="sim-row-main" dir={translated ? 'rtl' : 'ltr'}>
                            {translated ? row.he : row.en}
                          </span>
                          <span className="sim-row-tag">{translated ? row.tagHe : row.tagEn}</span>
                        </motion.div>
                      ))}
                    </div>
                  </div>
                </motion.div>

                <div className="sim-controls">
                  <button
                    type="button"
                    className="hotkey-trigger"
                    onClick={() => setTranslated((v) => !v)}
                  >
                    <span>לחץ להדמיה:</span>
                    <span className="kbd-chip" dir="ltr">
                      Right Ctrl + ←
                    </span>
                  </button>

                  <div className="scene-tabs" role="tablist" aria-label="סצנות הדגמה">
                    {SCENES.map((sc, idx) => (
                      <button
                        key={sc.id}
                        type="button"
                        role="tab"
                        aria-selected={idx === sceneIdx}
                        className={`scene-tab ${idx === sceneIdx ? 'is-active' : ''}`}
                        onClick={() => setSceneIdx(idx)}
                      >
                        {sc.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </section>

          {/* ==================== Solutions Split (lifeailabs.com/#solutions style) ==================== */}
          <section className="section solutions-sec" id="solutions">
            <div className="container solutions-grid">
              <div className="solutions-text">
                <h2 className="section-heading">
                  אותה מהירות.
                  <br />
                  <span className="mute">על כל חלון במחשב.</span>
                </h2>
                <p className="section-sub">
                  במקום להעתיק טקסטים לדפדפן או להעלות צילומי מסך לענן, LiveScreenTranslator מזהה את
                  הטקסט ישירות על המסך, מתרגם אותו במעבד המקומי ומניח את העברית במקום המדויק עם צבע
                  רקע תואם — בלי לחסום לחיצות או גלילה.
                </p>
                <div className="hero-actions" style={{ marginTop: 28 }}>
                  <a className="btn btn-turquoise" href="#download">
                    מעבר להורדת האשף
                    <ArrowLeft size={17} />
                  </a>
                </div>
              </div>

              <ul className="solutions-list">
                <li>
                  <span className="sol-icon" aria-hidden="true">
                    <Monitor size={22} />
                  </span>
                  <div>
                    <h3>אשף התקנה מסודר בעברית</h3>
                    <p>
                      ללא חילוץ תיקיות וללא קובצי הפעלה ידניים: פותחים את האשף, בוחרים תיקיית התקנה
                      במערכת עם סימון ברירת מחדל להפעלה אוטומטית ב-Windows, ועוקבים אחרי ההתקדמות עד לסיום.
                    </p>
                  </div>
                </li>

                <li>
                  <span className="sol-icon" aria-hidden="true">
                    <Cpu size={22} />
                  </span>
                  <div>
                    <h3>בינה מלאכותית מקומית (NLLB-200 + Windows OCR)</h3>
                    <p>
                      מנוע התרגום הנוירלי Meta NLLB-200 (int8) ומנוע זיהוי הטקסט המובנה של Windows
                      רצים ישירות על המעבד שלך. אין צורך בשרת חיצוני, מפתח API או חיבור רשת.
                    </p>
                  </div>
                </li>

                <li>
                  <span className="sol-icon" aria-hidden="true">
                    <Layers size={22} />
                  </span>
                  <div>
                    <h3>שכבה שקופה ללחיצות ומעקב גלילה חלק</h3>
                    <p>
                      אפשר לגלול, להקליד וללחוץ על כפתורים כרגיל בזמן שהתרגום מוצג — התרגומים מחליקים
                      יחד עם התוכן ב-60 פריימים לשנייה ומוחרגים מלכידת מסך כדי למנוע כפילויות.
                    </p>
                  </div>
                </li>

                <li>
                  <span className="sol-icon" aria-hidden="true">
                    <HardDriveDownload size={22} />
                  </span>
                  <div>
                    <h3>מהדורת אופליין מלאה לכל מחשב</h3>
                    <p>
                      צריך להתקין במחשב מנותק מאינטרנט? מורידים את החבילה המלאה שמכילה בתוכה את Python,
                      הספריות ומודל התרגום המוכן — ומתקינים בקליק בכל מקום.
                    </p>
                  </div>
                </li>
              </ul>
            </div>
          </section>

          {/* ==================== Shortcut & Animated Guide Showcase ==================== */}
          <section className="section" id="guide">
            <div className="container">
              <div className="guide-shell">
                <div>
                  <h2 className="section-heading">
                    לחיצה אחת להפעלה.
                    <br />
                    <span className="mute">לחיצה אחת לכיבוי.</span>
                  </h2>
                  <p className="section-sub">
                    בסיום ההתקנה נפתחת אוטומטית חלונית הדרכה ברורה שמראה בדיוק על מה ללחוץ. בכל רגע
                    שהתוכנה רצה ברקע, צמד מקשים אחד מפעיל ומפסיק את התרגום:
                  </p>

                  <div className="guide-steps">
                    <div className="guide-step">
                      <span className="guide-step-badge">1</span>
                      <div>
                        <strong>מוצאים את הצד הימני של המקלדת</strong>
                        <span>מחזיקים את מקש Ctrl הימני ולוחצים על מקש חץ שמאלה (←).</span>
                      </div>
                    </div>

                    <div className="guide-step">
                      <span className="guide-step-badge">2</span>
                      <div>
                        <strong>המסגרת הטורקיז-כחולה נדלקת והמסך מתורגם</strong>
                        <span>התוכנה מזהה את כל השורות באנגלית ומציגה מעליהן עברית טבעית.</span>
                      </div>
                    </div>

                    <div className="guide-step">
                      <span className="guide-step-badge">3</span>
                      <div>
                        <strong>לחיצה נוספת מכבה מיידית</strong>
                        <span>אפשר גם ללחוץ על לשונית ה-X בצד שמאל או דרך הסמל &quot;ת&quot; ליד השעון.</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="gif-frame">
                  <img
                    src="/guide.gif"
                    alt="אנימציית הדרכה המציגה לחיצה על מקש Ctrl הימני וחץ שמאלה להפעלה וכיבוי של התרגום"
                    width={580}
                    height={264}
                  />
                </div>
              </div>
            </div>
          </section>

          {/* ==================== Two-Edition Download Comparison ==================== */}
          <section className="section" id="download">
            <div className="container">
              <h2 className="section-heading">
                בוחרים את מהדורת ההתקנה המתאימה
              </h2>
              <p className="section-sub">
                שתי המהדורות פותחות את אותו אשף התקנה מעוצב בעברית ומתקינות בדיוק את אותה תוכנה. ההבדל
                היחיד הוא האם מודל הבינה המלאכותית יורד בזמן ההתקנה או כבר ארוז מראש בתוך הקובץ.
              </p>

              <div className="download-grid">
                <article className="dl-card is-primary">
                  <div>
                    <div className="dl-card-head">
                      <span className="dl-pill turquoise">מומלץ לרוב המשתמשים</span>
                      <Download size={22} color="#14d8c4" aria-hidden="true" />
                    </div>
                    <h3>אשף התקנה רגיל (אונליין)</h3>
                    <p>
                      קובץ התקנה קל ומהיר להורדה. במהלך שלב ההתקנה האשף מוריד אוטומטית את מודל
                      התרגום המקומי (~630 MB) פעם אחת בלבד — ולאחר מכן התוכנה עובדת אופליין לתמיד.
                    </p>

                    <ul className="dl-points">
                      <li>
                        <CheckCircle2 size={17} />
                        <span>הורדה מהירה של האשף ({onlineSize})</span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>התקנה אוטומטית עם מד התקדמות חי באחוזים</span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>סימון ברירת מחדל להפעלה עם עליית Windows</span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>כולל סביבת Python עצמאית — ללא התקנות מוקדמות</span>
                      </li>
                    </ul>
                  </div>

                  <div>
                    <a className="btn btn-turquoise" style={{ width: '100%' }} href={ONLINE_URL}>
                      <Download size={18} />
                      הורד אשף התקנה רגיל ({onlineSize})
                    </a>
                    <div className="dl-meta">
                      <span>LiveScreenTranslator-Setup.exe</span>
                      <span>Windows 10 / 11 (64-bit)</span>
                    </div>
                  </div>
                </article>

                <article className="dl-card is-offline">
                  <div>
                    <div className="dl-card-head">
                      <span className="dl-pill blue">חבילה עצמאית להעברה (USB)</span>
                      <WifiOff size={22} color="#58abff" aria-hidden="true" />
                    </div>
                    <h3>אשף התקנה ללא צורך באינטרנט</h3>
                    <p>
                      קובץ התקנה אחד שכולל בפנים הכול: את האשף, את סביבת ההרצה, את כל הספריות ואת
                      מודל התרגום המלא. מעתיקים לדיסק-און-קי ומתקינים על כל מחשב גם ללא חיבור לרשת כלל.
                    </p>

                    <ul className="dl-points">
                      <li>
                        <CheckCircle2 size={17} />
                        <span>אפס צורך באינטרנט בזמן ההתקנה או השימוש</span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>מכיל את מודל NLLB-200 המלא בתוך הקובץ עצמו</span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>מתאים למחשבים מאובטחים, מנותקים או להתקנה במספר מחשבים</span>
                      </li>
                      <li>
                        <CheckCircle2 size={17} />
                        <span>אותו אשף התקנה נוח + מדריך הגיף בסיום</span>
                      </li>
                    </ul>
                  </div>

                  <div>
                    <a className="btn btn-blue" style={{ width: '100%' }} href={OFFLINE_URL}>
                      <HardDriveDownload size={18} />
                      הורד חבילה מלאה ללא אינטרנט ({offlineSize})
                    </a>
                    <div className="dl-meta">
                      <span>LiveScreenTranslator-Offline-Setup.exe</span>
                      <span>Windows 10 / 11 (64-bit)</span>
                    </div>
                  </div>
                </article>
              </div>

              <div className="smartscreen-note">
                <ShieldCheck size={22} />
                <div>
                  <strong>הערה לפני פתיחת הקובץ:</strong> מאחר שהתוכנה מופצת כפרויקט עצמאי ללא תעודת
                  חתימה תאגידית בתשלום, ייתכן ש-Windows SmartScreen יציג התראה בהפעלה הראשונה. לוחצים על{' '}
                  <strong>&quot;מידע נוסף&quot; (More info)</strong> ואז על{' '}
                  <strong>&quot;הפעל בכל זאת&quot; (Run anyway)</strong>.
                  {!releaseReady && ' קובצי השחרור נבנים כעת ויהיו זמינים להורדה מייד עם סיום ה-Release.'}
                </div>
              </div>
            </div>
          </section>

          {/* ==================== FAQ Section ==================== */}
          <section className="section" id="faq">
            <div className="container faq-wrap">
              <div>
                <h2 className="section-heading">
                  יש שאלות?
                  <br />
                  <span className="mute">יש תשובות.</span>
                </h2>
                <p className="section-sub">
                  כל הפרטים החשובים על הפרטיות, האופליין, קיצורי המקשים והסרת התוכנה.
                </p>
              </div>

              <div className="faq-list">
                <details open>
                  <summary>האם התוכנה שולחת צילומי מסך או טקסטים לאינטרנט / API?</summary>
                  <div className="faq-answer">
                    לא. גרסה זו מבוססת 100% על הרצה מקומית במחשב שלך: זיהוי הטקסט מתבצע דרך מנוע ה-OCR
                    המובנה של Windows, והתרגום מתבצע מקומית על המעבד בעזרת מודל Meta NLLB-200. אף
                    מפתח API או שרת חיצוני אינם מעורבים בתרגום.
                  </div>
                </details>

                <details>
                  <summary>מה ההבדל בין שני כפתורי ההורדה באתר?</summary>
                  <div className="faq-answer">
                    בכפתור הראשון יורד אשף התקנה קל ({onlineSize}) שמושך את מודל השפה מהרשת בזמן
                    ההתקנה. בכפתור השני (&quot;אשף התקנה ללא צורך באינטרנט&quot;) יורד קובץ אחד שלם ({offlineSize})
                    שמכיל בתוכו את כל הקבצים ואת המודל מראש — כך שאפשר להעתיק אותו לכונן נייד ולהתקין
                    במחשבים שאין בהם חיבור אינטרנט בכלל.
                  </div>
                </details>

                <details>
                  <summary>צריך להתקין Python או ספריות בנפרד לפני ההתקנה?</summary>
                  <div className="faq-answer">
                    ממש לא. האשף כבר כולל בתוכו סביבת Python עצמאית ומסודרת עם כל הספריות הדרושות, כך
                    שהתוכנה לא מתנגשת עם שום דבר במחשב ולא דורשת הכנה מוקדמת.
                  </div>
                </details>

                <details>
                  <summary>איך מפעילים ומכבים את התרגום, ואיך מסירים את התוכנה אם רוצים?</summary>
                  <div className="faq-answer">
                    להפעלה וכיבוי לוחצים על צמד המקשים <strong>Ctrl ימני + חץ שמאלה (←)</strong>. להסרה
                    מלאה ונקייה מהמחשב, פשוט נכנסים להגדרות Windows ← אפליקציות מותקנות (או לקיצור
                    &quot;הסר את LiveScreenTranslator&quot; בתפריט ההתחלה) והתוכנה תוסר לחלוטין כולל
                    ההפעלה האוטומטית והמודל.
                  </div>
                </details>
              </div>
            </div>
          </section>
        </main>

        {/* ==================== Footer ==================== */}
        <footer className="site-footer">
          <div className="container footer-inner">
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Keyboard size={17} color="#14d8c4" />
              <span>LiveScreenTranslator • תרגום מסך חי אופליין ל-Windows</span>
            </div>

            <div className="footer-links">
              <a href={`https://github.com/${REPO_SLUG}`} target="_blank" rel="noreferrer">
                GitHub
              </a>
              <a href={`https://github.com/${REPO_SLUG}/releases/latest`} target="_blank" rel="noreferrer">
                Releases
              </a>
              <a href="#download">הורדה</a>
              <a href="#guide">מדריך</a>
            </div>
          </div>
        </footer>
      </div>
    </MotionConfig>
  );
}
