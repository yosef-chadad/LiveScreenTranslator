import { useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { Check, Keyboard, MousePointerClick, ScrollText } from 'lucide-react';

const MODES = [
  {
    id: 0,
    num: '01',
    title: 'קיצור מקשים מיידי',
    heading: 'לוחצים פעם אחת. כל המסך מתרגם.',
    desc: 'לחיצה על Right Ctrl + חץ שמאלה מפעילה את מסגרת הטורקיז-כחול והופכת מיד את כל הכותרות, התפריטים והשורות לעברית.',
    icon: Keyboard,
  },
  {
    id: 1,
    num: '02',
    title: 'מעקב גלילה 60 FPS',
    heading: 'גוללים חופשי. התרגום מחליק איתכם.',
    desc: 'בזמן גלילה בדף ארוך, מנוע ה-1px FFT מחשב את התזוזה ומחליק את תיבות העברית בזמן אמת — גללו בתוך ההדגמה למטה.',
    icon: ScrollText,
  },
  {
    id: 2,
    num: '03',
    title: 'שכבה שקופה ללחיצות',
    heading: 'לוחצים דרכו. שום דבר לא נחסם.',
    desc: 'חלון התרגום מוגדר כשקוף לאירועי עכבר ומקלדת (Click-through), כך שאפשר ללחוץ על כפתורים מתורגמים כאילו היו טבעיים.',
    icon: MousePointerClick,
  },
];

const SCROLL_ROWS = [
  { en: 'System Default Settings', he: 'הגדרות ברירת מחדל של המערכת' },
  { en: 'Privacy & Local Processing', he: 'פרטיות ועיבוד מקומי במחשב' },
  { en: 'Automatic Windows Startup', he: 'הפעלה אוטומטית בעליית Windows' },
  { en: 'Hardware Accelerated Capture', he: 'לכידת מסך מהירה ללא עומס מעבד' },
  { en: 'Neural Model NLLB-200 Int8', he: 'מודל תרגום נוירלי מקומי NLLB-200' },
  { en: 'Persistent Disk Line Cache', he: 'מטמון תרגום מיידי בדיסק המקומי' },
  { en: 'Multi-Column Contrast Match', he: 'התאמת צבע רקע וניגודיות אוטומטית' },
];

export function InteractiveWaysDemo() {
  const [tab, setTab] = useState(0);
  const [translated, setTranslated] = useState(true);
  const [clickedBtn, setClickedBtn] = useState<string | null>(null);

  const activeMode = MODES[tab];

  return (
    <div className="ways-shell">
      <div className="ways-tabs" role="tablist" aria-label="יכולות YosTranslate">
        {MODES.map((m) => {
          const Icon = m.icon;
          const isOn = tab === m.id;
          return (
            <button
              key={m.id}
              type="button"
              role="tab"
              aria-selected={isOn}
              className={`ways-tab ${isOn ? 'is-on' : ''}`}
              onClick={() => setTab(m.id)}
            >
              <span className="ways-num">{m.num}</span>
              <Icon size={16} />
              <span>{m.title}</span>
              {isOn && (
                <motion.span
                  layoutId="ways-tab-indicator"
                  className="ways-tab-bar"
                  transition={{ type: 'spring', bounce: 0.15, duration: 0.35 }}
                />
              )}
            </button>
          );
        })}
      </div>

      <div className="ways-body">
        <AnimatePresence mode="wait">
          <motion.div
            key={tab}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
            className="ways-grid"
          >
            <div className="ways-copy">
              <h3>{activeMode.heading}</h3>
              <p>{activeMode.desc}</p>

              <div className="ways-action-bar">
                <button
                  type="button"
                  className={`tech-toggle-btn ${translated ? 'is-on' : ''}`}
                  onClick={() => setTranslated((v) => !v)}
                >
                  <span>{translated ? 'תרגום מופעל — לחץ לכיבוי' : 'לחץ להפעלת הדמיה'}</span>
                  <kbd dir="ltr">Right Ctrl + ←</kbd>
                </button>
              </div>
            </div>

            <div className={`ways-sim ${translated ? 'is-glow' : ''}`}>
              <div className="ways-sim-inner">
                <div className="ways-sim-head">
                  <span>{tab === 1 ? 'חלון ניתן לגלילה (גללו בפנים)' : 'CloudDesk Workspace'}</span>
                  <span className="ways-status">{translated ? 'תרגום פעיל' : 'אנגלית מקורית'}</span>
                </div>

                <div className={`ways-sim-content ${tab === 1 ? 'is-scrollable' : ''}`}>
                  {SCROLL_ROWS.slice(0, tab === 1 ? 7 : 4).map((r) => (
                    <div key={r.en} className="ways-sim-row">
                      <span dir={translated ? 'rtl' : 'ltr'}>{translated ? r.he : r.en}</span>
                      {tab === 2 ? (
                        <button
                          type="button"
                          className={`click-through-btn ${clickedBtn === r.en ? 'is-ok' : ''}`}
                          onClick={() => {
                            setClickedBtn(r.en);
                            setTimeout(() => setClickedBtn(null), 1200);
                          }}
                        >
                          {clickedBtn === r.en ? (
                            <>
                              <Check size={13} />
                              <span>נלחץ</span>
                            </>
                          ) : (
                            <span>{translated ? 'הפעל' : 'Apply'}</span>
                          )}
                        </button>
                      ) : (
                        <span className="ways-chip">{translated ? 'פעיל' : 'Active'}</span>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
