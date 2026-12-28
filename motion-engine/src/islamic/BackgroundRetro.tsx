import React from 'react';
import { AbsoluteFill } from 'remotion';
import { FilmGrain, JAKARTA, gridBg, rand } from './retro';
import type { Theme } from './themes';
import type { ArtKind } from './TopicArt';

// Floating geometric pixel stars (chhote squares + plus signs, dheere dheere upar).
const PixelStars: React.FC<{ frame: number; dark: boolean; seed: number }> = ({ frame, dark, seed }) => {
  const stars = Array.from({ length: 26 }, (_, i) => i);
  const c = dark ? 'rgba(251,191,36,0.5)' : 'rgba(17,24,39,0.28)';
  const c2 = dark ? 'rgba(255,255,255,0.35)' : 'rgba(17,24,39,0.18)';
  return (
    <svg width="1080" height="1920" style={{ position: 'absolute', inset: 0 }}>
      {stars.map((i) => {
        const x = 20 + rand(i, seed) * 1040;
        const speed = 0.25 + rand(i + 50, seed) * 0.7;
        const y = ((rand(i + 20, seed) * 2100 - frame * speed) % 2100 + 2100) % 2100 - 90;
        const s = 5 + rand(i + 70, seed) * 9;
        const plus = rand(i + 90, seed) > 0.62;
        const col = rand(i + 110, seed) > 0.5 ? c : c2;
        if (plus) {
          return <g key={i} stroke={col} strokeWidth={3} strokeLinecap="round"><path d={`M${x} ${y - s} V${y + s} M${x - s} ${y} H${x + s}`} /></g>;
        }
        return <rect key={i} x={x - s / 2} y={y - s / 2} width={s} height={s} fill={col} transform={`rotate(45 ${x} ${y})`} />;
      })}
    </svg>
  );
};

// Mode A: Dark Obsidian Grid. Mode B: Warm Editorial Off-White Grid.
export const RetroBackground: React.FC<{ dark: boolean; frame: number; fps: number; seed: number; art?: ArtKind; occasion?: string }> = ({ dark, frame, seed, occasion }) => {
  const label = (occasion || '').toUpperCase();
  return (
    <AbsoluteFill style={{ background: dark ? '#0B0B0F' : '#F5F5F7' }}>
      <AbsoluteFill style={{ ...gridBg(dark), backgroundPosition: `${(frame * 0.12) % 48}px 0` }} />
      {dark && <AbsoluteFill style={{ background: 'radial-gradient(820px 820px at 30% 12%, rgba(251,191,36,0.10), transparent 62%)' }} />}
      {dark && <AbsoluteFill style={{ background: 'radial-gradient(760px 760px at 78% 88%, rgba(16,185,129,0.09), transparent 60%)' }} />}
      {!dark && <AbsoluteFill style={{ background: 'radial-gradient(820px 820px at 72% 10%, rgba(251,191,36,0.16), transparent 60%)' }} />}
      <PixelStars frame={frame} dark={dark} seed={seed} />
      {label ? (
        <div style={{ position: 'absolute', left: 0, right: 0, bottom: 320, textAlign: 'center', fontFamily: JAKARTA, fontWeight: 700, fontSize: 22, letterSpacing: 8, color: dark ? 'rgba(255,255,255,0.28)' : 'rgba(17,24,39,0.30)' }}>
          {label}
        </div>
      ) : null}
      <FilmGrain />
    </AbsoluteFill>
  );
};
