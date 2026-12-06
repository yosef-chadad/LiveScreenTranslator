import { Keyboard, MousePointerClick, ScrollText } from "lucide-react";

const INNOVATIONS = [
  {
    num: "01",
    tag: "Right Ctrl + ←",
    title: "קיצור מקשים מיידי",
    desc: "לחיצה אחת מדליקה מסגרת דקה סביב המסך ומתרגמת ישירות מעל הכותרות, התפריטים והשורות — בלי להעתיק ובלי לעבור חלון.",
    icon: Keyboard,
    beamClass: "",
  },
  {
    num: "02",
    tag: "60 FPS FFT",
    title: "מעקב גלילה חלק בזמן אמת",
    desc: "בזמן גלילה בדף ארוך או בקוד, מנוע המעקב מזהה את התזוזה ומחליק איתכם את שכבת העברית כדי שהטקסט יישאר צמוד למקום.",
    icon: ScrollText,
    beamClass: "card-beam-ring--blue",
  },
  {
    num: "03",
    tag: "Click-Through",
    title: "שכבה שקופה ללחיצות",
    desc: "שכבת התרגום מעבירה לחיצות עכבר ומקלדת ישירות לחלון שמתחתיה, כך שאפשר ללחוץ על כפתורים מתורגמים בלי לכבות כלום.",
    icon: MousePointerClick,
    beamClass: "",
  },
];

/**
 * Three side-by-side frosted-glass innovation cards, each framed with an
 * orbiting glowing light beam instead of clicking through tabs.
 */
export function InteractiveWaysDemo() {
  return (
    <div className="ways-cards-grid">
      {INNOVATIONS.map((item) => {
        const Icon = item.icon;
        return (
          <article key={item.num} className="way-card corner-accent">
            <span
              className={`card-beam-ring ${item.beamClass}`}
              aria-hidden="true"
            />
            <div className="way-card-top">
              <span className="way-icon-box">
                <Icon size={18} />
              </span>
              <span className="way-num">{item.num}</span>
            </div>
            <h3>{item.title}</h3>
            <p>{item.desc}</p>
            <div className="way-card-foot">
              <span className="way-tag" dir="ltr">
                {item.tag}
              </span>
            </div>
          </article>
        );
      })}
    </div>
  );
}
