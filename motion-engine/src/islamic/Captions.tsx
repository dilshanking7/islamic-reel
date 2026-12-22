import React from 'react';
import { interpolate } from 'remotion';
import type { Palette, Theme } from './themes';
import { SANS } from './Visuals';

export type Word = { w: string; start: number; end: number };
export type Chunk = { text: string; start: number; end: number; words: Word[] };

// Word-by-word captions. Chunk (2-4 shabd) voiceover ke saath aata hai, active shabd highlight hota hai.
export const Captions: React.FC<{ chunks: Chunk[]; time: number; fps: number; pal: Palette; theme: Theme; dark: boolean }> = ({ chunks, time, fps, pal, theme, dark }) => {
  let idx = chunks.findIndex((c, i) => time >= c.start - 0.04 && (i === chunks.length - 1 ? time <= c.end + 0.35 : time < chunks[i + 1].start - 0.04));
  if (idx < 0) return null;
  const ch = chunks[idx];
  const age = Math.max(0, time - (ch.start - 0.04));
  const inP = interpolate(age, [0, 0.22], [0, 1], { extrapolateRight: 'clamp' });
  const nextStart = idx < chunks.length - 1 ? chunks[idx + 1].start - 0.04 : ch.end + 0.35;
  const outP = interpolate(time, [nextStart - 0.1, nextStart], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const vis = Math.min(inP, idx < chunks.length - 1 ? 1 : outP);

  let blur = 0;
  let scale = 1;
  let ty = 0;
  if (theme.caption === 'blur') { blur = (1 - inP) * 10; ty = (1 - inP) * 16; }
  else if (theme.caption === 'pop') { scale = 0.82 + 0.18 * Math.min(1, inP * 1.25); }
  else { ty = (1 - inP) * 22; }

  return (
    <div style={{ position: 'absolute', left: 60, right: 60, bottom: 500, display: 'flex', justifyContent: 'center', opacity: vis, filter: `blur(${blur}px)`, transform: `translateY(${ty}px) scale(${scale})` }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '6px 18px', fontFamily: SANS, fontWeight: 800, fontSize: 70, lineHeight: 1.2, textAlign: 'center', textShadow: dark ? '0 3px 26px rgba(0,0,0,0.6)' : '0 2px 18px rgba(255,255,255,0.7)' }}>
        {ch.words.map((wd, i) => {
          const active = time >= wd.start - 0.02 && time < wd.end + 0.02;
          const past = time >= wd.end + 0.02;
          let style: React.CSSProperties = { color: past || active ? pal.fg : pal.fg, opacity: past || active ? 1 : 0.5, display: 'inline-block', position: 'relative' };
          if (active) {
            if (theme.caption === 'box') style = { ...style, color: pal.bg, background: pal.accent2, borderRadius: 16, padding: '0 16px' };
            else if (theme.caption === 'underline') style = { ...style, boxShadow: `inset 0 -14px 0 ${pal.accent}88` };
            else style = { ...style, color: pal.accent2 };
          }
          return <span key={i} style={style}>{wd.w}</span>;
        })}
      </div>
    </div>
  );
};
