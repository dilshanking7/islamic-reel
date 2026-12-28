import React from 'react';
import { interpolate } from 'remotion';
import { JAKARTA, SERIF, GOLD, EMERALD, bouncy } from './retro';

export type Word = { w: string; start: number; end: number };
export type Chunk = { text: string; start: number; end: number; words: Word[] };

// Top-left word-synced captions: bold Jakarta + italic Instrument Serif mix,
// boli gayi words par gold/emerald highlight.
export const CaptionsRetro: React.FC<{ chunks: Chunk[]; time: number; fps: number; dark: boolean; label: string }> = ({ chunks, time, fps, dark, label }) => {
  const active = chunks.find((c) => time >= c.start - 0.06 && time < c.end + 0.15);
  const words: Word[] = active?.words || chunks[0]?.words || [];
  if (!words.length) return null;

  const p = bouncy(time * fps, fps, 0);
  const showLabel = interpolate(time, [0, 0.2], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return (
    <div style={{ position: 'absolute', left: 60, right: 240, top: 330, opacity: p, transform: `translateY(${(1 - p) * 40}px)` }}>
      <div style={{ fontFamily: JAKARTA, fontWeight: 800, fontSize: 24, letterSpacing: 4, color: dark ? GOLD : '#92400E', textTransform: 'uppercase', marginBottom: 16, opacity: showLabel }}>
        {label}
      </div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px 14px', fontFamily: JAKARTA, fontWeight: 800, fontSize: 56, lineHeight: 1.22, color: dark ? '#F9FAFB' : '#111827', textShadow: dark ? '0 3px 14px rgba(0,0,0,0.6)' : '0 2px 0 rgba(255,255,255,0.7)' }}>
        {words.map((wd, i) => {
          const now = time >= wd.start - 0.02 && time < wd.end + 0.02;
          const past = time >= wd.end + 0.02;
          const serif = i % 3 === 2;
          let style: React.CSSProperties = {
            display: 'inline-block',
            opacity: past || now ? 1 : 0.34,
            fontFamily: serif ? SERIF : JAKARTA,
            fontStyle: serif ? 'italic' : 'normal',
            fontWeight: serif ? 400 : 800,
            transform: now ? 'scale(1.06)' : 'scale(1)',
          };
          if (now) style = { ...style, color: serif ? GOLD : EMERALD };
          else if (past) style = { ...style, color: dark ? '#F9FAFB' : '#111827' };
          return <span key={i} style={style}>{wd.w}</span>;
        })}
      </div>
    </div>
  );
};

// Top-right persistent floating status pill: 01/05 + occasion tag.
export const StatusPill: React.FC<{ index: number; total: number; occasion: string; dark: boolean; t: number; fps: number }> = ({ index, total, occasion, dark, t, fps }) => {
  const p = bouncy(t * fps, fps, 0.1);
  return (
    <div style={{ position: 'absolute', top: 66, right: 60, opacity: p, transform: `scale(${0.7 + 0.3 * p})`, transformOrigin: 'top right' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 14, padding: '12px 24px 12px 16px', borderRadius: 999, background: dark ? 'rgba(11,11,15,0.82)' : '#FFFFFF', border: `2.5px solid ${dark ? 'rgba(255,255,255,0.25)' : '#111827'}`, boxShadow: dark ? '0 5px 0 rgba(0,0,0,0.5)' : '0 5px 0 #111827' }}>
        <div style={{ padding: '4px 14px', borderRadius: 999, background: dark ? GOLD : '#111827', color: dark ? '#1F2937' : '#F9FAFB', fontFamily: JAKARTA, fontWeight: 800, fontSize: 24, letterSpacing: 1 }}>
          {String(index).padStart(2, '0')}/{String(total).padStart(2, '0')}
        </div>
        <div style={{ fontFamily: JAKARTA, fontWeight: 700, fontSize: 22, letterSpacing: 2.5, color: dark ? '#E5E7EB' : '#111827', textTransform: 'uppercase' }}>
          {occasion}
        </div>
      </div>
    </div>
  );
};
