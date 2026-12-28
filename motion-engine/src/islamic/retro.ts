import React from 'react';
import { spring, useCurrentFrame } from 'remotion';
import type { Palette, Theme } from './themes';
import type { ArtKind } from './TopicArt';

export const JAKARTA = "'JakartaLocal','Plus Jakarta Sans','PoppinsLocal',system-ui,sans-serif";
export const SERIF = "'InstrumentLocal','Instrument Serif',Georgia,serif";
export const ARABIC = "'AmiriLocal','Amiri','Noto Naskh Arabic','Traditional Arabic',serif";

export const INK = '#111827';
export const PAPER = '#F5F5F7';
export const OBSIDIAN = '#0B0B0F';
export const GOLD = '#FBBF24';
export const EMERALD = '#10B981';

export type SceneProps = {
  ui: any;
  pal: Palette;
  theme: Theme;
  t: number;
  fps: number;
  dark: boolean;
  stage?: number;
  art?: ArtKind;
  stamp?: string;
  sceneIndex: number;
};

// Har jagah ek hi bouncy physics: damping 13, stiffness 165.
export const bouncy = (t: number, fps: number, delay = 0) =>
  spring({ frame: Math.max(0, Math.round((t - delay) * fps)), fps, from: 0, to: 1, config: { damping: 13, stiffness: 165 } });

export const gridBg = (dark: boolean): React.CSSProperties => {
  const c = dark ? 'rgba(255,255,255,0.045)' : 'rgba(17,24,39,0.055)';
  return {
    backgroundImage: `linear-gradient(${c} 1px, transparent 1px), linear-gradient(90deg, ${c} 1px, transparent 1px)`,
    backgroundSize: '48px 48px',
  };
};

export const neoCard = (dark: boolean, extra: React.CSSProperties = {}): React.CSSProperties =>
  dark
    ? { background: 'rgba(255,255,255,0.05)', border: '2.5px solid rgba(255,255,255,0.22)', boxShadow: '0 6px 0 rgba(0,0,0,0.5)', borderRadius: 26, ...extra }
    : { background: '#FFFFFF', border: `2.5px solid ${INK}`, boxShadow: `0 6px 0 ${INK}`, borderRadius: 26, ...extra };

// Scene content ka common stage: captions upar, ticker neeche, dono se door.
export const Stage: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({ children, style }) => (
  <div style={{ position: 'absolute', left: 60, right: 60, top: 560, bottom: 660, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', ...style }}>
    {children}
  </div>
);

// 8-point Islamic star (plain circle node kabhi nahi).
export const Star8: React.FC<{ size?: number; color: string; fill?: string; strokeWidth?: number }> = ({ size = 44, color, fill = 'none', strokeWidth = 2.5 }) => {
  const pts: string[] = [];
  for (let i = 0; i < 16; i++) {
    const a = (Math.PI * 2 * i) / 16 - Math.PI / 2;
    const r = i % 2 === 0 ? 18 : 11.5;
    pts.push(`${20 + r * Math.cos(a)},${20 + r * Math.sin(a)}`);
  }
  return (
    <svg width={size} height={size} viewBox="0 0 40 40">
      <polygon points={pts.join(' ')} fill={fill} stroke={color} strokeWidth={strokeWidth} strokeLinejoin="round" />
    </svg>
  );
};

// Angled retro stamp badge, card ke corner par.
export const Stamp: React.FC<{ text: string; t: number; fps: number; dark: boolean; delay?: number; accent?: string }> = ({ text, t, fps, dark, delay = 0.22, accent }) => {
  const p = bouncy(t, fps, delay);
  const c = accent || (dark ? GOLD : INK);
  return (
    <div
      style={{
        position: 'absolute', top: -26, right: -18, zIndex: 3,
        transform: `rotate(9deg) scale(${0.5 + 0.5 * p})`, opacity: p, transformOrigin: 'center',
        padding: '12px 24px', borderRadius: 14, border: `3px double ${c}`, background: dark ? 'rgba(11,11,15,0.88)' : PAPER,
        fontFamily: JAKARTA, fontWeight: 800, fontSize: 27, letterSpacing: 2.5, color: c, whiteSpace: 'nowrap',
        boxShadow: dark ? `0 4px 0 rgba(0,0,0,0.5)` : `0 4px 0 ${INK}`,
      }}
    >
      {text}
    </div>
  );
};

// Subtle SVG film grain overlay (poore frame par).
export const FilmGrain: React.FC<{ opacity?: number }> = ({ opacity = 0.055 }) => {
  const frame = useCurrentFrame();
  const flicker = 0.8 + 0.2 * (Math.sin(frame * 1.7) * 0.5 + 0.5);
  return (
    <svg width="1080" height="1920" style={{ position: 'absolute', inset: 0, pointerEvents: 'none', mixBlendMode: 'overlay', opacity: opacity * flicker }}>
      <filter id="filmGrainF">
        <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" stitchTiles="stitch" />
      </filter>
      <rect width="1080" height="1920" filter="url(#filmGrainF)" />
    </svg>
  );
};

export const rand = (i: number, seed = 0): number => {
  const x = Math.sin(i * 127.1 + seed * 311.7 + 74.7) * 43758.5453;
  return x - Math.floor(x);
};
