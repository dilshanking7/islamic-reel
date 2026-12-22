import React from 'react';
import { AbsoluteFill } from 'remotion';
import type { Palette, Theme } from './themes';

// Islamic geometric patterns, sirf shapes (koi insaan/jaandar ki tasveer nahi).
const Star: React.FC<{ cx: number; cy: number; r: number; stroke: string; w: number }> = ({ cx, cy, r, stroke, w }) => {
  const pts: string[] = [];
  for (let i = 0; i < 16; i++) {
    const a = (Math.PI * 2 * i) / 16 - Math.PI / 2;
    const rr = i % 2 === 0 ? r : r * 0.62;
    pts.push(`${cx + rr * Math.cos(a)},${cy + rr * Math.sin(a)}`);
  }
  return <polygon points={pts.join(' ')} fill="none" stroke={stroke} strokeWidth={w} />;
};

const PatternTile: React.FC<{ kind: Theme['pattern']; c: string }> = ({ kind, c }) => {
  const S = 220;
  switch (kind) {
    case 'star':
      return (<><Star cx={S / 2} cy={S / 2} r={90} stroke={c} w={2} /><rect x={55} y={55} width={110} height={110} fill="none" stroke={c} strokeWidth={1.5} transform={`rotate(45 ${S / 2} ${S / 2})`} /></>);
    case 'lattice':
      return (<><path d={`M0 ${S / 2} L${S / 2} 0 L${S} ${S / 2} L${S / 2} ${S} Z`} fill="none" stroke={c} strokeWidth={2} /><circle cx={S / 2} cy={S / 2} r={26} fill="none" stroke={c} strokeWidth={1.5} /></>);
    case 'dots':
      return (<>{[0, 1, 2].flatMap((i) => [0, 1, 2].map((j) => <circle key={`${i}${j}`} cx={40 + i * 70} cy={40 + j * 70} r={i === 1 && j === 1 ? 14 : 6} fill={c} />))}</>);
    case 'arches':
      return (<><path d={`M30 ${S} V110 A80 80 0 0 1 190 110 V${S}`} fill="none" stroke={c} strokeWidth={2} /><path d={`M70 ${S} V120 A40 40 0 0 1 150 120 V${S}`} fill="none" stroke={c} strokeWidth={1.5} /></>);
    case 'rings':
    default:
      return (<>{[30, 60, 90].map((r) => <circle key={r} cx={S / 2} cy={S / 2} r={r} fill="none" stroke={c} strokeWidth={1.6} />)}</>);
  }
};

const rnd = (i: number, seed: number) => {
  const x = Math.sin((i + 1) * 127.1 + seed * 311.7) * 43758.5453;
  return x - Math.floor(x);
};

export const Background: React.FC<{ theme: Theme; pal: Palette; frame: number; fps: number; seed: number }> = ({ theme, pal, frame, fps, seed }) => {
  const t = frame / fps;
  const S = 220;
  const drift = (t * 38) % S;
  const x1 = 62 + 18 * Math.sin(t * 0.9 + seed);
  const y1 = 16 + 12 * Math.cos(t * 0.8 + seed);
  const x2 = 26 + 16 * Math.cos(t * 0.75 + seed);
  const y2 = 82 + 14 * Math.sin(t * 0.85 + seed);
  const spin = (t * 22) % 360;
  const sweep = ((t * 420) % 2400) - 600;
  const sparkles = Array.from({ length: 26 }, (_, i) => {
    const bx = rnd(i * 3, seed) * 1080;
    const by = rnd(i * 3 + 1, seed) * 1920;
    const sp = 24 + rnd(i * 3 + 2, seed) * 60;
    const x = (bx + Math.sin(t * 1.4 + i) * 26 + 1080) % 1080;
    const y = (by - t * sp + 1920 * 4) % 1920;
    const r = 2.5 + rnd(i + 50, seed) * 5;
    const op = 0.3 + 0.65 * Math.abs(Math.sin(t * 3.2 + i * 1.7));
    return <circle key={i} cx={x} cy={y} r={r} fill={i % 3 === 0 ? pal.accent2 : pal.accent} opacity={op} />;
  });
  return (
    <AbsoluteFill style={{ background: `linear-gradient(165deg, ${pal.bg} 0%, ${pal.bg2} 100%)` }}>
      <AbsoluteFill style={{ background: `radial-gradient(900px 900px at ${x1}% ${y1}%, ${pal.accent}44, transparent 62%)` }} />
      <AbsoluteFill style={{ background: `radial-gradient(800px 800px at ${x2}% ${y2}%, ${pal.accent2}3A, transparent 60%)` }} />
      <svg width="1080" height="1920" style={{ position: 'absolute', inset: 0, opacity: 0.62 }}>
        <defs>
          <pattern id={`pt-${theme.id}`} width={S} height={S} patternUnits="userSpaceOnUse" patternTransform={`translate(${drift} ${drift * 0.6}) rotate(${Math.sin(t * 0.5) * 4})`}>
            <PatternTile kind={theme.pattern} c={pal.line} />
          </pattern>
          <linearGradient id="fadeY" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#fff" stopOpacity="0.9" />
            <stop offset="0.55" stopColor="#fff" stopOpacity="0.25" />
            <stop offset="1" stopColor="#fff" stopOpacity="0.6" />
          </linearGradient>
          <mask id="fadeMask"><rect width="1080" height="1920" fill="url(#fadeY)" /></mask>
          <linearGradient id={`sweep-${theme.id}`} x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stopColor={pal.accent2} stopOpacity="0" />
            <stop offset="0.5" stopColor={pal.accent2} stopOpacity="0.16" />
            <stop offset="1" stopColor={pal.accent2} stopOpacity="0" />
          </linearGradient>
        </defs>
        <rect width="1080" height="1920" fill={`url(#pt-${theme.id})`} mask="url(#fadeMask)" />
        <g transform={`translate(540 960) rotate(${spin})`} opacity="0.22">
          <Star cx={0} cy={0} r={520} stroke={pal.accent} w={3} />
          <Star cx={0} cy={0} r={380} stroke={pal.accent2} w={2} />
        </g>
        <rect x={sweep} y="0" width="320" height="1920" transform="rotate(18 540 960)" fill={`url(#sweep-${theme.id})`} />
        {sparkles}
      </svg>
    </AbsoluteFill>
  );
};
