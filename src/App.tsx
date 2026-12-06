import { useEffect, useState } from 'react';
import {
  Activity,
  BarChart3,
  CheckCircle2,
  Cpu,
  Download,
  FolderCog,
  HardDriveDownload,
  Keyboard,
  Layers,
  LayoutDashboard,
  Menu,
  Monitor,
  Search,
  Settings,
  ShieldCheck,
  Users,
  X,
} from 'lucide-react';
import { GooeyOfflineButton } from './components/GooeyOfflineButton';
import { RadialShareMenu } from './components/RadialShareMenu';
import { VenomButton } from './components/VenomButton';

const REPO_SLUG = 'yosef-chadad/LiveScreenTranslator';
const SITE_URL = 'https://live-screen-translator-alpha.vercel.app';
const ONLINE_URL = `https://github.com/${REPO_SLUG}/releases/latest/download/YosTranslate-Setup.exe`;
const OFFLINE_URL = `https://github.com/${REPO_SLUG}/releases/latest/download/YosTranslate-Offline-Setup.exe`;

interface AppScene {
  id: string;
  label: string;
  brand: string;
  searchEn: string;
  searchHe: string;
  ctaEn: string;
  ctaHe: string;
  titleEn: string;
  titleHe: string;
  nav: { en: string; he: string; current?: boolean }[];
  metrics: { labelEn: string; labelHe: string; val: string; subEn: string; subHe: string }[];
  tableTitleEn: string;
  tableTitleHe: string;
  rows: { en: string; he: string; statusEn: string; statusHe: string; timeEn: string; timeHe: string }[];
}

const APP_SCENES: AppScene[] = [
  {
    id: 'clouddesk',
    label: 'דשבורד שרתים וענן',
    brand: 'CloudDesk Studio',
    searchEn: 'Search deployments, logs, or domains...',
    searchHe: 'חיפוש פריסות, יומני מערכת או דומיינים...',
    ctaEn: 'New Deployment',
    ctaHe: 'פרוס גרסה חדשה',
    titleEn: 'Production Workspace & Service Health',
    titleHe: 'סקירת סביבת ייצור ומצב השרתים',
    nav: [
      { en: 'Overview', he: 'סקירה כללית', current: true },
      { en: 'Deployments', he: 'פריסות מערכת' },
      { en: 'Analytics', he: 'נתוני שימוש' },
      { en: 'Environment', he: 'משתני סביבה' },
      { en: 'Team Access', he: 'הרשאות צוות' },
      { en: 'Settings', he: 'הגדרות חשבון' },
    ],
    metrics: [
      { labelEn: 'Daily Requests', labelHe: 'בקשות יומיות', val: '142,810', subEn: '+14% vs last week', subHe: '14%+ מהשבוע שעבר' },
      { labelEn: 'Median Latency', labelHe: 'זמן תגובה ממוצע', val: '19 ms', subEn: 'Edge nodes active', subHe: 'צמתי קצה פעילים' },
      { labelEn: 'Build Success', labelHe: 'אחוז הצלחת בנייה', val: '99.4%', subEn: 'Zero critical alerts', subHe: 'אפס התראות קריטיות' },
    ],
    tableTitleEn: 'Recent Production Deployments',
    tableTitleHe: 'היסטוריית פריסות אחרונות',
    rows: [
      {
        en: 'Update offline neural OCR model path',
        he: 'עדכון נתיב מודל זיהוי הטקסט האופליין',
        statusEn: 'Ready',
        statusHe: 'מוכן',
        timeEn: '2m ago',
        timeHe: 'לפני 2 דק׳',
      },
      {
        en: 'Improve scrolling frame rate stability',
        he: 'שיפור יציבות קצב הפריימים בגלילה',
        statusEn: 'Ready',
        statusHe: 'מוכן',
        timeEn: '18m ago',
        timeHe: 'לפני 18 דק׳',
      },
      {
        en: 'Add Windows startup shortcut option',
        he: 'הוספת אפשרות הפעלה אוטומטית בווינדוס',
        statusEn: 'Verified',
        statusHe: 'מאומת',
        timeEn: '1h ago',
        timeHe: 'לפני שעה',
      },
      {
        en: 'Configure local disk translation cache',
        he: 'הגדרת מטמון תרגום מהיר בדיסק המקומי',
        statusEn: 'Active',
        statusHe: 'פעיל',
        timeEn: 'Yesterday',
        timeHe: 'אתמול',
      },
    ],
  },
  {
    id: 'docs',
    label: 'ממשק ניהול והגדרות',
    brand: 'DevConsole Pro',
    searchEn: 'Filter workspace policies or keys...',
    searchHe: 'סינון מדיניות סביבת עבודה והרשאות...',
    ctaEn: 'Save Changes',
    ctaHe: 'שמור שינויים',
    titleEn: 'System Security & Local Runtime Policy',
    titleHe: 'אבטחת מערכת ומדיניות הרצה מקומית',
    nav: [
      { en: 'Security', he: 'אבטחה וגישה', current: true },
      { en: 'Local Engine', he: 'מנוע מקומי' },
      { en: 'Keyboard Map', he: 'קיצורי מקשים' },
      { en: 'OCR Reader', he: 'סורק מסך' },
      { en: 'Storage Cache', he: 'ניהול מטמון' },
      { en: 'Diagnostics', he: 'אבחון מערכת' },
    ],
    metrics: [
      { labelEn: 'Cloud Calls', labelHe: 'פניות לענן חיצוני', val: '0', subEn: 'Strictly offline mode', subHe: 'מצב אופליין מלא' },
      { labelEn: 'Scroll Sync', labelHe: 'סנכרון גלילה', val: '60 FPS', subEn: 'Real-time tracking', subHe: 'מעקב בזמן אמת' },
      { labelEn: 'Cached Lines', labelHe: 'שורות שמורות במטמון', val: '3,420', subEn: 'Instant recall', subHe: 'שליפה מיידית' },
    ],
    tableTitleEn: 'Active System Modules',
    tableTitleHe: 'רכיבי המערכת הפעילים כעת',
    rows: [
      {
        en: 'Windows Media OCR language pack',
        he: 'חבילת זיהוי טקסט מובנית של Windows',
        statusEn: 'Loaded',
        statusHe: 'טעון',
        timeEn: 'CPU',
        timeHe: 'מעבד מקומי',
      },
      {
        en: 'Meta NLLB-200 quantized int8 weights',
        he: 'מודל תרגום נוירלי מכווץ NLLB-200',
        statusEn: 'Ready',
        statusHe: 'מוכן',
        timeEn: '630 MB',
        timeHe: 'שמור בדיסק',
      },
      {
        en: 'Click-through transparent Qt6 overlay',
        he: 'שכבת תצוגה שקופה שאינה חוסמת לחיצות',
        statusEn: 'Active',
        statusHe: 'פעיל',
        timeEn: 'DWM Safe',
        timeHe: 'ללא לכידה עצמית',
      },
      {
        en: 'Global sleep-resilient hotkey hook',
        he: 'האזנה לקיצור מקשים גם לאחר שינה',
        statusEn: 'Standby',
        statusHe: 'בהמתנה',
        timeEn: 'RCtrl + ←',
        timeHe: 'קיצור פעיל',
      },
    ],
  },
];

const NAV_ICONS = [LayoutDashboard, Layers, BarChart3, FolderCog, Users, Settings];

const formatMb = (bytes: number) => `${Math.round(bytes / (1024 * 1024))} MB`;

export default function App() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [translated, setTranslated] = useState(false);
  const [sceneIdx, setSceneIdx] = useState(0);
  const [onlineSize, setOnlineSize] = useState('75 MB');
  const [offlineSize, setOfflineSize] = useState('639 MB');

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

  const scene = APP_SCENES[sceneIdx];

  return (
    <div className="page-root">
      {/* ==================== Quiet Translucent Apple Header ==================== */}
      <header className="site-header">
        <div className="container header-inner">
          <a href="#" className="brand" aria-label="YosTranslate">
            <span className="brand-mark" aria-hidden="true">
              ת
            </span>
            <bdi>YosTranslate</bdi>
          </a>

          <nav className="nav-links" aria-label="ניווט ראשי">
            <a href="#preview">הדמיה חיה</a>
            <a href="#how">איך זה עובד</a>
            <a href="#guide">גיף הדרכה</a>
            <a href="#download">גרסאות להורדה</a>
            <a href="#faq">שאלות נפוצות</a>
          </nav>

          <a className="nav-cta" href="#download">
            <Download size={16} strokeWidth={1.6} />
            <span>הורדה למחשב</span>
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
          <div className="container">
            <nav className="mobile-drawer" aria-label="תפריט נייד">
              <a href="#preview" onClick={() => setMenuOpen(false)}>
                הדמיה חיה
              </a>
              <a href="#how" onClick={() => setMenuOpen(false)}>
                איך זה עובד
              </a>
              <a href="#guide" onClick={() => setMenuOpen(false)}>
                גיף הדרכה
              </a>
              <a href="#download" onClick={() => setMenuOpen(false)}>
                גרסאות להורדה
              </a>
              <a href="#faq" onClick={() => setMenuOpen(false)}>
                שאלות נפוצות
              </a>
            </nav>
          </div>
        )}
      </header>

      <main>
        {/* ==================== Hero + 3D Turquoise/Blue Cluster + Live App Showcase ==================== */}
        <section className="hero" id="preview">
          <div className="container">
            <div className="hero-top">
              <div>
                <h1 className="hero-title">
                  תרגום מסך חי לעברית על כל תוכנה ואתר
                </h1>
                <p className="hero-lead">
                  פותחים כל חלון באנגלית, לוחצים על צמד מקשים אחד, ורואים את כל הממשק מתרגם את עצמו
                  במקום לעברית טבעית. <bdi>YosTranslate</bdi> רץ מקומית על המעבד ב-<bdi>Windows</bdi>,
                  בלי לשלוח צילומי מסך לענן, בלי מפתח <bdi>API</bdi> ובלי תלות באינטרנט.
                </p>

                <div className="hero-actions">
                  <VenomButton href={ONLINE_URL}>
                    <Download size={18} strokeWidth={1.7} />
                    <span>הורד את <bdi>YosTranslate</bdi> (<bdi>{onlineSize}</bdi>)</span>
                  </VenomButton>

                  <GooeyOfflineButton href={OFFLINE_URL} sizeLabel={offlineSize} />
                </div>
              </div>

              {/* Sculpted 3D Turquoise-Blue Orb + 3D Keycaps */}
              <div className="hero-3d-cluster" aria-hidden="true">
                <div className="orb-3d">
                  <div className="orb-ring" />
                </div>

                <div className="keycaps-3d">
                  <div className="keycap-3d is-turquoise">
                    <bdi>Ctrl</bdi>
                    <small>ימני</small>
                  </div>
                  <span style={{ color: '#64748b', fontWeight: 600 }}>+</span>
                  <div className="keycap-3d is-blue">
                    <bdi>←</bdi>
                    <small>שמאלה</small>
                  </div>
                </div>
              </div>
            </div>

            {/* Interactive Real Application Preview */}
            <div className="app-showcase-wrap">
              <div className="app-toolbar-bar">
                <div className="scene-switch" role="tablist" aria-label="סצנות אפליקציה">
                  {APP_SCENES.map((sc, idx) => (
                    <button
                      key={sc.id}
                      type="button"
                      role="tab"
                      aria-selected={idx === sceneIdx}
                      className={`scene-btn ${idx === sceneIdx ? 'is-active' : ''}`}
                      onClick={() => setSceneIdx(idx)}
                    >
                      {sc.label}
                    </button>
                  ))}
                </div>

                <button
                  type="button"
                  className={`hotkey-pill-btn ${translated ? 'is-on' : ''}`}
                  onClick={() => setTranslated((v) => !v)}
                >
                  <span>
                    {translated
                      ? 'התרגום פעיל עכשיו — לחץ להחזרה לאנגלית'
                      : 'המסך באנגלית — לחץ להדמיית התרגום החי'}
                  </span>
                  <span className="mini-kbd" dir="ltr">
                    Right Ctrl + ←
                  </span>
                </button>
              </div>

              <div className={`real-app-frame ${translated ? 'is-translated' : ''}`}>
                <div className={`real-app-window ${translated ? 'is-rtl' : ''}`}>
                  <aside className="app-sidebar">
                    <div className="app-brand-row">
                      <span className="app-logo-dot" aria-hidden="true">
                        C
                      </span>
                      <bdi>{scene.brand}</bdi>
                    </div>

                    {scene.nav.map((item, idx) => {
                      const Icon = NAV_ICONS[idx % NAV_ICONS.length];
                      return (
                        <div
                          key={item.en}
                          className={`app-nav-item ${item.current ? 'is-current' : ''}`}
                        >
                          <Icon size={16} strokeWidth={1.5} />
                          <span>{translated ? item.he : item.en}</span>
                        </div>
                      );
                    })}
                  </aside>

                  <div className="app-main">
                    <div className="app-topbar">
                      <div className="app-search-box">
                        <Search size={15} strokeWidth={1.6} />
                        <span>{translated ? scene.searchHe : scene.searchEn}</span>
                      </div>
                      <span className="app-action-btn">
                        {translated ? scene.ctaHe : scene.ctaEn}
                      </span>
                    </div>

                    <div className="app-content">
                      <h2 className="app-page-title">
                        {translated ? scene.titleHe : scene.titleEn}
                      </h2>

                      <div className="app-metrics">
                        {scene.metrics.map((m) => (
                          <div key={m.labelEn} className="app-metric-card">
                            <span className="app-metric-label">
                              {translated ? m.labelHe : m.labelEn}
                            </span>
                            <div className="app-metric-val tabular" dir="ltr" style={{ textAlign: 'start' }}>
                              {m.val}
                            </div>
                            <div className="app-metric-delta">
                              {translated ? m.subHe : m.subEn}
                            </div>
                          </div>
                        ))}
                      </div>

                      <div className="app-table">
                        {scene.rows.map((r) => (
                          <div key={r.en} className="app-table-row">
                            <span className="app-row-title">{translated ? r.he : r.en}</span>
                            <span className="app-row-meta">
                              <span className="app-badge">
                                {translated ? r.statusHe : r.statusEn}
                              </span>
                              <span className="app-time tabular">
                                {translated ? r.timeHe : r.timeEn}
                              </span>
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ==================== Varied Bento Grid (Inspired by User's App Layout) ==================== */}
        <section className="section" id="how">
          <div className="container">
            <h2 className="section-heading">תרגום שקט שעובד מתחת לפני השטח</h2>
            <p className="section-sub">
              במקום לגזור ולהדביק משפטים לדפדפן, <bdi>YosTranslate</bdi> עובד כשכבה שקופה מעל
              המסך: אתם ממשיכים ללחוץ, לגלול ולהקליד כרגיל בזמן שכל האנגלית הופכת לעברית מסודרת.
            </p>

            <div className="bento-grid">
              <article className="bento-card bento-wide">
                <div>
                  <div className="bento-head">
                    <div className="bento-title-row">
                      <Cpu size={20} strokeWidth={1.5} />
                      <h3>שלושה שלבים מקומיים בשבריר שנייה</h3>
                    </div>
                    <span className="bento-pill">ללא ענן</span>
                  </div>
                  <p>
                    כל התהליך מתבצע ישירות בתוך הזיכרון והמעבד של המחשב שלך. אף צילום מסך ואף מילה
                    לא יוצאים מהמחשב החוצה.
                  </p>
                </div>

                <div className="pipeline-list">
                  <div className="pipeline-item">
                    <strong>1. לכידת מסך ומעקב גלילה חלק</strong>
                    <span>
                      <bdi>mss + 60 FPS</bdi>
                    </span>
                  </div>
                  <div className="pipeline-item">
                    <strong>2. זיהוי שורות טקסט וצבע רקע תואם</strong>
                    <span>
                      <bdi>Windows Media OCR</bdi>
                    </span>
                  </div>
                  <div className="pipeline-item">
                    <strong>3. תרגום נוירלי מקומי לעברית + מטמון</strong>
                    <span>
                      <bdi>NLLB-200 int8</bdi>
                    </span>
                  </div>
                </div>
              </article>

              <article className="bento-card bento-side">
                <div>
                  <div className="bento-head">
                    <div className="bento-title-row">
                      <Layers size={20} strokeWidth={1.5} />
                      <h3>שכבה שקופה ללחיצות</h3>
                    </div>
                    <span className="bento-pill">
                      <bdi>Click-through</bdi>
                    </span>
                  </div>
                  <p>
                    תיבות העברית יושבות בדיוק מעל הטקסט המקורי ומותאמות לצבע הרקע של החלון. בזכות
                    הגדרות המערכת של <bdi>Windows</bdi>, העכבר והמקלדת ממשיכים לעבור דרכן לחלון
                    שמתחת ללא הפרעה, והשכבה עצמה מוחרגת מלכידה כדי שהמנוע לא יקרא את עצמו.
                  </p>
                </div>

                <div className="pipeline-item">
                  <strong>מעקב גלילה אנכי בזמן אמת</strong>
                  <span>
                    <bdi>1px FFT</bdi>
                  </span>
                </div>
              </article>

              <article className="bento-card bento-half">
                <div className="bento-head">
                  <div className="bento-title-row">
                    <Monitor size={20} strokeWidth={1.5} />
                    <h3>אשף התקנה מסודר בעברית מלאה</h3>
                  </div>
                  <span className="bento-pill">התקנה בקליק</span>
                </div>
                <p>
                  שוכחים מחילוץ תיקיות והרצת קובצי <bdi>bat</bdi>. האשף נפתח עם מסך ברוכים הבאים,
                  תיקיית התקנה מומלצת במערכת, סימון וי ברירת מחדל להפעלה אוטומטית עם הדלקת המחשב,
                  ומד התקדמות מלא עד להפעלת הכלי ברקע.
                </p>
              </article>

              <article className="bento-card bento-half">
                <div className="bento-head">
                  <div className="bento-title-row">
                    <Activity size={20} strokeWidth={1.5} />
                    <h3>מהדורת אופליין עצמאית לכל מחשב</h3>
                  </div>
                  <span className="bento-pill">מוכן ל-<bdi>USB</bdi></span>
                </div>
                <p>
                  רוצים להתקין על מחשב מנותק מאינטרנט או לקחת את התוכנה איתכם על כונן נייד?
                  מהדורת האופליין אורזת את סביבת <bdi>Python</bdi>, כל הספריות ואת מודל התרגום
                  המלא בתוך קובץ התקנה יחיד.
                </p>
              </article>
            </div>
          </div>
        </section>

        {/* ==================== Real 3D Blender Guide GIF ==================== */}
        <section className="section" id="guide">
          <div className="container">
            <div className="guide-panel">
              <div>
                <h2 className="section-heading">ככה מפעילים ומפסיקים בכל רגע</h2>
                <p className="section-sub">
                  מיד בסיום ההתקנה קופצת חלונית הדרכה שמזכירה את צירוף המקשים. כשהתוכנה רצה
                  ברקע ליד השעון, התהליך נראה בדיוק כך:
                </p>

                <div className="guide-steps">
                  <div className="guide-step">
                    <span className="step-num tabular">1</span>
                    <div>
                      <strong>קוראים את המסך כרגיל באנגלית</strong>
                      <span>המחשב פועל כרגיל, והאנגלית מופיעה בחלון שלפניכם.</span>
                    </div>
                  </div>

                  <div className="guide-step">
                    <span className="step-num tabular">2</span>
                    <div>
                      <strong>
                        לוחצים <bdi dir="ltr">Ctrl</bdi> ימני + חץ שמאלה (<bdi dir="ltr">←</bdi>)
                      </strong>
                      <span>שני המקשים נמצאים בצד הימני התחתון של המקלדת.</span>
                    </div>
                  </div>

                  <div className="guide-step">
                    <span className="step-num tabular">3</span>
                    <div>
                      <strong>המסגרת נדלקת והמסך מתורגם לעברית</strong>
                      <span>לחיצה חוזרת על אותם מקשים מכבה את התרגום ומחזירה לאנגלית מיד.</span>
                    </div>
                  </div>
                </div>
              </div>

              <div className="gif-stage">
                <img
                  src="/guide.gif"
                  alt="הדמיה תלת-ממדית של מקלדת אמיתית הלוחצת על Ctrl ימני וחץ שמאלה מול מסך שנדלקת סביבו מסגרת צבעונית ומתרגם מאנגלית לעברית"
                  width={780}
                  height={480}
                />
              </div>
            </div>
          </div>
        </section>

        {/* ==================== Two-Edition Download Hub ==================== */}
        <section className="section" id="download">
          <div className="container">
            <h2 className="section-heading">בחרו את אשף ההתקנה שמתאים לכם</h2>
            <p className="section-sub">
              שני הקבצים מתקינים בדיוק את אותה תוכנת <bdi>YosTranslate</bdi> עם אותו אשף עברי
              ואותה חלונית מדריך. ההבדל הוא רק האם המודל יורד בזמן ההתקנה או כבר ארוז בפנים.
            </p>

            <div className="download-grid">
              <article className="dl-card">
                <div>
                  <span className="dl-tag">מומלץ למחשבים מחוברים</span>
                  <h3>אשף התקנה רגיל (אונליין)</h3>
                  <p>
                    קובץ התקנה קל ומהיר להורדה. במהלך ההתקנה האשף מושך באופן חד-פעמי את מודל
                    התרגום המקומי (<bdi>~630 MB</bdi>), ולאחר מכן התוכנה עובדת אופליין לתמיד.
                  </p>

                  <ul className="dl-list">
                    <li>
                      <CheckCircle2 size={17} strokeWidth={1.6} />
                      <span>
                        הורדה קלה של קובץ ההתקנה (<bdi className="tabular">{onlineSize}</bdi>)
                      </span>
                    </li>
                    <li>
                      <CheckCircle2 size={17} strokeWidth={1.6} />
                      <span>סימון וי ברירת מחדל להפעלה אוטומטית בווינדוס</span>
                    </li>
                    <li>
                      <CheckCircle2 size={17} strokeWidth={1.6} />
                      <span>מד התקדמות חי באחוזים עד להפעלה ברקע</span>
                    </li>
                    <li>
                      <CheckCircle2 size={17} strokeWidth={1.6} />
                      <span>ללא צורך בהתקנת <bdi>Python</bdi> מראש</span>
                    </li>
                  </ul>
                </div>

                <div>
                  <VenomButton href={ONLINE_URL}>
                    <Download size={18} strokeWidth={1.7} />
                    <span>הורד את <bdi>YosTranslate-Setup.exe</bdi></span>
                  </VenomButton>
                  <div className="dl-meta">
                    <span>
                      <bdi>YosTranslate-Setup.exe</bdi>
                    </span>
                    <span className="tabular">
                      <bdi>Windows 10 / 11 • {onlineSize}</bdi>
                    </span>
                  </div>
                </div>
              </article>

              <article className="dl-card is-offline">
                <div>
                  <span className="dl-tag">חבילה עצמאית להעברה לכל מחשב</span>
                  <h3>אשף התקנה ללא צורך באינטרנט</h3>
                  <p>
                    קובץ אחד שמכיל בתוכו הכול: את האשף, את מנוע ההרצה ואת מודל הבינה המלאכותית.
                    שומרים על כונן <bdi>USB</bdi> ומתקינים על כל מחשב בלי חיבור רשת כלל.
                  </p>

                  <ul className="dl-list">
                    <li>
                      <CheckCircle2 size={17} strokeWidth={1.6} />
                      <span>עובד מההתקנה ועד השימוש עם אפס אינטרנט</span>
                    </li>
                    <li>
                      <CheckCircle2 size={17} strokeWidth={1.6} />
                      <span>מודל <bdi>NLLB-200</bdi> המלא ארוז כבר בתוך הקובץ</span>
                    </li>
                    <li>
                      <CheckCircle2 size={17} strokeWidth={1.6} />
                      <span>מתאים למחשבים מנותקים, עמדות עבודה או התקנות חוזרות</span>
                    </li>
                    <li>
                      <CheckCircle2 size={17} strokeWidth={1.6} />
                      <span>כולל את אותו אשף בעברית ומדריך שימוש מונפש</span>
                    </li>
                  </ul>
                </div>

                <div>
                  <GooeyOfflineButton href={OFFLINE_URL} sizeLabel={offlineSize} fullWidth />
                  <div className="dl-meta">
                    <span>
                      <bdi>YosTranslate-Offline-Setup.exe</bdi>
                    </span>
                    <span className="tabular">
                      <bdi>Windows 10 / 11 • {offlineSize}</bdi>
                    </span>
                  </div>
                </div>
              </article>
            </div>

            <div className="dl-footer-row">
              <div className="smartscreen-copy">
                <ShieldCheck size={20} strokeWidth={1.6} />
                <span>
                  בפתיחה ראשונה של קובץ ההתקנה, אם מופיעה התראת <bdi>Windows SmartScreen</bdi>{' '}
                  (מכיוון שהתוכנה מופצת עצמאית ללא תעודת תאגיד), בוחרים <strong>מידע נוסף</strong>{' '}
                  ולאחר מכן <strong>הפעל בכל זאת</strong>.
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
              <h2 className="section-heading">שאלות נפוצות</h2>
              <p className="section-sub">
                תשובות קצרות על פרטיות, התקנה ללא רשת, קיצור המקשים והסרה מסודרת מהמחשב.
              </p>
            </div>

            <div className="faq-list">
              <details open>
                <summary>
                  <span>האם התוכנה שולחת צילומי מסך או טקסטים לשרת חיצוני או ל-<bdi>API</bdi>?</span>
                </summary>
                <div className="faq-body">
                  לא. כל זיהוי הטקסט רץ מקומית במנוע ה-<bdi>OCR</bdi> של <bdi>Windows</bdi>, והתרגום
                  מתבצע על המעבד במחשב בעזרת מודל <bdi>Meta NLLB-200</bdi>. שום מידע או מפתח{' '}
                  <bdi>API</bdi> אינו מעורב או נשלח החוצה.
                </div>
              </details>

              <details>
                <summary>
                  <span>מה ההבדל בין שני כפתורי ההורדה בדף?</span>
                </summary>
                <div className="faq-body">
                  הכפתור הראשון מוריד אשף קל (<bdi className="tabular">{onlineSize}</bdi>) שמושך את
                  מודל התרגום פעם אחת בזמן ההתקנה. הכפתור השני מוריד קובץ אופליין מלא (
                  <bdi className="tabular">{offlineSize}</bdi>) שמכיל כבר את כל הרכיבים והמודל בפנים
                  כדי שתוכלו להעביר אותו לכל מחשב ולהתקין בלי אינטרנט.
                </div>
              </details>

              <details>
                <summary>
                  <span>איך מפעילים, מפסיקים ומסירים את <bdi>YosTranslate</bdi> מהמחשב?</span>
                </summary>
                <div className="faq-body">
                  להפעלה או הפסקה לוחצים בכל רגע על <strong><bdi dir="ltr">Ctrl</bdi> ימני + חץ שמאלה (<bdi dir="ltr">←</bdi>)</strong>.
                  להסרה מלאה נכנסים להגדרות <bdi>Windows</bdi> ← אפליקציות מותקנות ובוחרים הסר —
                  התוכנה, ההפעלה האוטומטית והמודל יוסרו בצורה נקייה.
                </div>
              </details>
            </div>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <Keyboard size={16} strokeWidth={1.6} />
            <span>
              <bdi>YosTranslate</bdi> — מתרגם מסך חי אופליין ל-<bdi>Windows</bdi>
            </span>
          </div>

          <div className="footer-links">
            <a href={`https://github.com/${REPO_SLUG}`} target="_blank" rel="noreferrer">
              <bdi>GitHub</bdi>
            </a>
            <a href={`https://github.com/${REPO_SLUG}/releases/latest`} target="_blank" rel="noreferrer">
              <bdi>Releases</bdi>
            </a>
            <a href="#guide">מדריך שימוש</a>
            <a href="#download">הורדה</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
