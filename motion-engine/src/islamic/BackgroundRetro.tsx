import React from 'react';
import { AbsoluteFill } from 'remotion';
import type { ArtKind } from './TopicArt';

const BACKGROUNDS: Record<string, { base: string; glow: string; accent: string }> = {
  "emerald-gold": { base: "#F1F4EA", glow: "#D7E8D8", accent: "#E9D7B7" },
  "teal-sand": { base: "#EEF4F1", glow: "#CFE8E1", accent: "#F1DFC2" },
  "sunrise-coral": { base: "#F8F0E9", glow: "#F5D8CC", accent: "#E9C8A7" },
  "violet-sand": { base: "#F2EFF6", glow: "#DDD4EA", accent: "#F0DFC8" },
  "rose-gold": { base: "#F7EFF0", glow: "#EBD5D8", accent: "#EAD9BE" },
};

// Clean editorial pastel canvas: no grids, graph lines, pixel noise or dark/light split.
export const RetroBackground: React.FC<{ dark: boolean; frame: number; fps: number; seed: number; art?: ArtKind; occasion?: string; paletteKey?: string }> = ({ paletteKey = "emerald-gold" }) => {
  const p = BACKGROUNDS[paletteKey] || BACKGROUNDS["emerald-gold"];
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: p.base }}>
      <AbsoluteFill style={{ background: `radial-gradient(760px 700px at 18% 18%, ${p.glow} 0%, transparent 72%), radial-gradient(760px 820px at 88% 78%, ${p.accent} 0%, transparent 70%), linear-gradient(145deg, ${p.base} 0%, #F8F5EF 52%, ${p.glow} 100%)` }} />
      <div style={{ position: 'absolute', width: 620, height: 620, borderRadius: '50%', top: -260, right: -170, background: p.glow, opacity: 0.32, filter: 'blur(70px)' }} />
      <div style={{ position: 'absolute', width: 520, height: 520, borderRadius: '50%', bottom: -240, left: -170, background: p.accent, opacity: 0.28, filter: 'blur(75px)' }} />
    </AbsoluteFill>
  );
};
