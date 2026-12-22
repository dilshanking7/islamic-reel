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

export const Background: React.FC<{ theme: Theme; pal: Palette; frame: number; fps: number; seed: number }> = ({ theme, pal, frame, fps, seed }) => {
  const t = frame / fps;
  const S = 220;
  const drift = (t * 14) % S;
  const x1 = 70 + 8 * Math.sin(t * 0.35 + seed);
  const y1 = 12 + 4 * Math.cos(t * 0.3 + seed);
  const x2 = 18 + 6 * Math.cos(t * 0.28 + seed);
  const y2 = 88 + 5 * Math.sin(t * 0.33 + seed);
  return (
    <AbsoluteFill style={{ background: `linear-gradient(165deg, ${pal.bg} 0%, ${pal.bg2} 100%)` }}>
      <AbsoluteFill style={{ background: `radial-gradient(900px 900px at ${x1}% ${y1}%, ${pal.accent}33, transparent 62%)` }} />
      <AbsoluteFill style={{ background: `radial-gradient(800px 800px at ${x2}% ${y2}%, ${pal.accent2}2E, transparent 60%)` }} />
      <svg width="1080" height="1920" style={{ position: 'absolute', inset: 0, opacity: 0.55 }}>
        <defs>
          <pattern id={`pt-${theme.id}`} width={S} height={S} patternUnits="userSpaceOnUse" patternTransform={`translate(${drift} ${drift * 0.6})`}>
            <PatternTile kind={theme.pattern} c={pal.line} />
          </pattern>
          <linearGradient id="fadeY" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#fff" stopOpacity="0.9" />
            <stop offset="0.55" stopColor="#fff" stopOpacity="0.25" />
            <stop offset="1" stopColor="#fff" stopOpacity="0.6" />
          </linearGradient>
          <mask id="fadeMask"><rect width="1080" height="1920" fill="url(#fadeY)" /></mask>
        </defs>
        <rect width="1080" height="1920" fill={`url(#pt-${theme.id})`} mask="url(#fadeMask)" />
      </svg>
    </AbsoluteFill>
  );
};
