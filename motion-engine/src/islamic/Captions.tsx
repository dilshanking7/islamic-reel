import React from 'react';
import { interpolate } from 'remotion';
import type { Palette, Theme } from './themes';
import { SANS } from './Visuals';
import { cardStyle } from './Visuals';
import { ArtKind, TopicArt } from './TopicArt';

export type Word = { w: string; start: number; end: number };
export type Chunk = { text: string; start: number; end: number; words: Word[] };

type Props = { chunks: Chunk[]; time: number; fps: number; pal: Palette; theme: Theme; art: ArtKind; label: string };

// Caption template ka hissa hai: same card/border/radius, topic logo, aur jaise-jaise shabd bole jaate hain
// unka colour badalta jaata hai (aane wala halka, bola gaya bright, abhi bola = highlight pill).
export const Captions: React.FC<Props> = ({ chunks, time, pal, theme, art, label }) => {
  const active = chunks.find((c) => time >= c.start - 0.06 && time < c.end + 0.15);
  const words: Word[] = active?.words || chunks[0]?.words || [];
  if (!words.length) return null;

  const inP = interpolate(time, [0, 0.16], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return (
    <div style={{ position: 'absolute', left: 60, right: 60, bottom: 468, opacity: inP }}>
      <div style={cardStyle(theme, pal, { padding: '24px 30px', display: 'flex', alignItems: 'center', gap: 26 })}>
        <div style={{ width: 92, height: 92, borderRadius: theme.radius * 0.6, background: pal.accent, display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 'none', boxShadow: `0 0 28px ${pal.accent}55` }}>
          <TopicArt kind={art} color={pal.bg} accent={pal.bg} size={66} />
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 22, letterSpacing: 3, color: pal.accent2, marginBottom: 10, textTransform: 'uppercase' }}>{label}</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px 14px', fontFamily: SANS, fontWeight: 800, fontSize: 52, lineHeight: 1.24, textAlign: 'left' }}>
            {words.map((wd, i) => {
              const now = time >= wd.start - 0.02 && time < wd.end + 0.02;
              const past = time >= wd.end + 0.02;
              let style: React.CSSProperties = { color: pal.fg, opacity: past || now ? 1 : 0.38, display: 'inline-block' };
              if (now) {
                if (theme.caption === 'box') style = { ...style, color: pal.bg, background: pal.accent2, borderRadius: 12, padding: '0 12px' };
                else if (theme.caption === 'underline') style = { ...style, color: pal.accent2, boxShadow: `inset 0 -10px 0 ${pal.accent}88` };
                else style = { ...style, color: pal.accent2 };
              } else if (past) {
                style = { ...style, color: pal.fg };
              }
              return <span key={i} style={style}>{wd.w}</span>;
            })}
          </div>
        </div>
      </div>
    </div>
  );
};
