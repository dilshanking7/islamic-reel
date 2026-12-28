import React from 'react';
import { bouncy, JAKARTA } from './retro';

export type Word = { w: string; start: number; end: number };
export type Chunk = { text: string; start: number; end: number; words: Word[] };

const CAPTION_ACCENTS: Record<string, string> = {
  "emerald-gold": "#477B61", "teal-sand": "#287D78", "sunrise-coral": "#C46F5D",
  "violet-sand": "#77649C", "rose-gold": "#A65F72",
};

// Kinetic lower-third captions: each word enters exactly on its voice timestamp.
export const CaptionsRetro: React.FC<{ chunks: Chunk[]; time: number; fps: number; dark: boolean; label: string; paletteKey?: string }> = ({ chunks, time, fps, label, paletteKey = "emerald-gold" }) => {
  const active = chunks.find((c) => time >= c.start - 0.06 && time < c.end + 0.15);
  const words: Word[] = active?.words || [];
  if (!words.length) return null;
  const accent = CAPTION_ACCENTS[paletteKey] || CAPTION_ACCENTS["emerald-gold"];
  const enter = bouncy(Math.max(0, time - (active?.start || 0)), fps, 0);
  return (
    <div style={{ position: 'absolute', left: 76, right: 76, bottom: 190, opacity: enter, transform: `translateY(${(1 - enter) * 24}px)`, textAlign: 'center' }}>
      <div style={{ display: 'inline-flex', flexDirection: 'column', alignItems: 'center', maxWidth: '100%', padding: '22px 30px 26px', borderRadius: 30, background: 'rgba(255,253,248,0.78)', border: '1px solid rgba(66,91,73,0.10)', boxShadow: '0 18px 55px rgba(53,68,55,0.10)', backdropFilter: 'blur(20px)' }}>
        {label ? <div style={{ fontFamily: JAKARTA, fontWeight: 800, fontSize: 20, letterSpacing: 3, color: accent, textTransform: 'uppercase', marginBottom: 12 }}>{label}</div> : null}
        <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '4px 12px', fontFamily: JAKARTA, fontWeight: 750, fontSize: 47, lineHeight: 1.24, color: '#26372D' }}>
          {words.map((wd, i) => {
            const now = time >= wd.start - 0.02 && time < wd.end + 0.02;
            const past = time >= wd.end + 0.02;
            const wordP = bouncy(Math.max(0, time - wd.start + 0.045), fps, 0);
            return <span key={i} style={{
              display: 'inline-block', opacity: past || now ? 1 : 0.34,
              transform: `translateY(${(1 - wordP) * 13}px) scale(${now ? 1.055 : 1})`,
              color: now ? accent : '#26372D',
              background: now ? `${accent}18` : 'transparent',
              borderRadius: 9, padding: '0 3px',
            }}>{wd.w}</span>;
          })}
        </div>
      </div>
    </div>
  );
};
