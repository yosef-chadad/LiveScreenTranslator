import { useRef, useState } from 'react';
import { MoveHorizontal } from 'lucide-react';

interface ComparisonScene {
  id: string;
  label: string;
  enImg: string;
  heImg: string;
}

const SCENES: ComparisonScene[] = [
  {
    id: 'workspace',
    label: 'דשבורד אפליקציה מלאה',
    enImg: '/screen_en.png',
    heImg: '/screen_he.png',
  },
];

/**
 * Interactive draggable Before/After comparison slider (modeled after snap-translate #ba).
 * Users drag the glowing handle across the screen to compare English original vs Hebrew overlay.
 */
export function BeforeAfterSlider() {
  const [pos, setPos] = useState(52);
  const [dragging, setDragging] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  const updateFromClientX = (clientX: number) => {
    const rect = boxRef.current?.getBoundingClientRect();
    if (!rect) return;
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setPos(Math.max(6, Math.min(94, pct)));
  };

  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    setDragging(true);
    e.currentTarget.setPointerCapture(e.pointerId);
    updateFromClientX(e.clientX);
  };

  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragging) return;
    updateFromClientX(e.clientX);
  };

  const onPointerUp = () => {
    setDragging(false);
  };

  const sc = SCENES[0];

  return (
    <div className="ba-wrap">
      <div
        ref={boxRef}
        className={`ba-box ${dragging ? 'is-dragging' : ''}`}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
        role="slider"
        aria-label="מחוון השוואה בין מסך מקור באנגלית לתרגום חי בעברית"
        aria-valuemin={6}
        aria-valuemax={94}
        aria-valuenow={Math.round(pos)}
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === 'ArrowLeft') setPos((p) => Math.max(6, p - 4));
          if (e.key === 'ArrowRight') setPos((p) => Math.min(94, p + 4));
        }}
      >
        {/* Bottom layer: Hebrew Translated Screen */}
        <img
          src={sc.heImg}
          alt="תצוגת האפליקציה לאחר התרגום המקומי לעברית"
          className="ba-img"
          draggable={false}
        />

        {/* Top clipped layer: Original English Screen */}
        <div
          className="ba-top"
          style={{ clipPath: `inset(0 ${100 - pos}% 0 0)` }}
        >
          <img
            src={sc.enImg}
            alt="תצוגת האפליקציה המקורית באנגלית לפני התרגום"
            className="ba-img"
            draggable={false}
          />
        </div>

        {/* Labels */}
        <span className="ba-badge is-en">מקור (אנגלית)</span>
        <span className="ba-badge is-he">תרגום חי (עברית)</span>

        {/* Glowing Divider & Draggable Handle */}
        <div className="ba-divider" style={{ left: `${pos}%` }}>
          <div className="ba-knob">
            <MoveHorizontal size={18} strokeWidth={2} />
          </div>
        </div>
      </div>
    </div>
  );
}
