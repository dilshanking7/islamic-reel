import React from 'react';
import { AbsoluteFill } from 'remotion';
import type { Palette, Theme } from './themes';
import { ArtKind, TopicArt } from './TopicArt';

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

export const Background: React.FC<{ theme: Theme; pal: Palette; frame: number; fps: number; seed: number; art?: ArtKind }> = ({ theme, pal, art }) => {
  const S = 220;
  return (
    <AbsoluteFill style={{ background: `linear-gradient(165deg, ${pal.bg} 0%, ${pal.bg2} 100%)` }}>
      <AbsoluteFill style={{ background: `radial-gradient(900px 900px at 62% 16%, ${pal.accent}40, transparent 62%)` }} />
      <AbsoluteFill style={{ background: `radial-gradient(800px 800px at 26% 82%, ${pal.accent2}32, transparent 60%)` }} />
      <svg width="1080" height="1920" style={{ position: 'absolute', inset: 0, opacity: 0.62 }}>
        <defs>
          <pattern id={`pt-${theme.id}`} width={S} height={S} patternUnits="userSpaceOnUse">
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
        <g transform="translate(540 960)" opacity="0.20">
          <Star cx={0} cy={0} r={520} stroke={pal.accent} w={3} />
          <Star cx={0} cy={0} r={380} stroke={pal.accent2} w={2} />
        </g>
      </svg>
      {art && (
        <>
          <div style={{ position: 'absolute', left: 180, top: 520, opacity: 0.14, pointerEvents: 'none' }}>
            <TopicArt kind={art} color={pal.accent} accent={pal.accent2} size={720} />
          </div>
          <div style={{ position: 'absolute', right: 70, top: 300, opacity: 0.35, pointerEvents: 'none' }}>
            <TopicArt kind={art} color={pal.accent2} accent={pal.accent} size={110} />
          </div>
        </>
      )}
    </AbsoluteFill>
  );
};
