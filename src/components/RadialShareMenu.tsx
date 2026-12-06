import { useState } from 'react';
import { Check, Copy, ExternalLink, HardDrive, Share2, X } from 'lucide-react';

interface RadialShareMenuProps {
  siteUrl: string;
  offlineUrl: string;
  githubUrl: string;
}

/**
 * Radial action menu fanning circular buttons in a spring arc with live morphing status
 * (implements custom button style #1 from user preferences).
 */
export function RadialShareMenu({ siteUrl, offlineUrl, githubUrl }: RadialShareMenuProps) {
  const [open, setOpen] = useState(false);
  const [status, setStatus] = useState<'idle' | 'copying' | 'copied'>('idle');
  const [statusLabel, setStatusLabel] = useState('שיתוף וקישורים מהירים');

  const copyText = async (text: string, label: string) => {
    setStatus('copying');
    setStatusLabel('מעתיק קישור...');
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Fallback ignored gracefully
    }
    window.setTimeout(() => {
      setStatus('copied');
      setStatusLabel(label);
      setOpen(false);
      window.setTimeout(() => {
        setStatus('idle');
        setStatusLabel('שיתוף וקישורים מהירים');
      }, 2400);
    }, 220);
  };

  return (
    <div className={`radial-shell ${open ? 'is-open' : ''}`}>
      <div className="radial-stage">
        <button
          type="button"
          className="radial-orbit-btn pos-1"
          title="העתק קישור לדף ההורדה"
          aria-label="העתק קישור לדף ההורדה"
          tabIndex={open ? 0 : -1}
          onClick={() => copyText(siteUrl, 'הקישור לאתר הועתק')}
        >
          <Copy size={17} strokeWidth={1.6} />
        </button>

        <button
          type="button"
          className="radial-orbit-btn pos-2"
          title="העתק קישור ישיר לחבילת אופליין (USB)"
          aria-label="העתק קישור לחבילת אופליין"
          tabIndex={open ? 0 : -1}
          onClick={() => copyText(offlineUrl, 'קישור ה-USB הועתק')}
        >
          <HardDrive size={17} strokeWidth={1.6} />
        </button>

        <a
          href={githubUrl}
          target="_blank"
          rel="noreferrer"
          className="radial-orbit-btn pos-3"
          title="פתח את המאגר ב-GitHub"
          aria-label="פתח את המאגר ב-GitHub"
          tabIndex={open ? 0 : -1}
          onClick={() => setOpen(false)}
        >
          <ExternalLink size={17} strokeWidth={1.6} />
        </a>

        <button
          type="button"
          className={`radial-core ${status === 'copied' ? 'is-done' : ''}`}
          aria-expanded={open}
          aria-label="תפריט פעולות ושיתוף מהיר"
          onClick={() => setOpen((v) => !v)}
        >
          {status === 'copied' ? (
            <Check size={20} strokeWidth={2.2} />
          ) : open ? (
            <X size={20} strokeWidth={1.8} />
          ) : (
            <Share2 size={19} strokeWidth={1.7} />
          )}
        </button>
      </div>

      <span className={`radial-status ${status === 'copied' ? 'is-done' : ''}`}>
        {statusLabel}
      </span>
    </div>
  );
}
