import React from 'react';
import { GOLD, INK } from '../retro';

const st = (c: string, w = 3.5) => ({ fill: 'none', stroke: c, strokeWidth: w, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const });

export const MosqueSvg: React.FC<{ size?: number; color?: string; accent?: string }> = ({ size = 120, color = INK, accent = GOLD }) => (
  <svg width={size} height={size} viewBox="0 0 120 120" aria-hidden="true">
    <path d="M14 104 V62 Q30 46 46 62 V104 M74 104 V62 Q90 46 106 62 V104" {...st(color, 3)} />
    <path d="M46 104 V40 Q60 22 74 40 V104" {...st(color, 3.5)} />
    <path d="M60 22 V10 M54 16 L60 8 L66 16" {...st(accent, 3)} />
    <path d="M54 104 V82 Q60 74 66 82 V104" {...st(accent, 2.5)} />
    <path d="M8 104 H112" {...st(color, 3)} />
  </svg>
);

export const LanternSvg: React.FC<{ size?: number; color?: string; accent?: string }> = ({ size = 120, color = INK, accent = GOLD }) => (
  <svg width={size} height={size} viewBox="0 0 120 120" aria-hidden="true">
    <path d="M60 10 V24 M42 24 H78" {...st(color, 3)} />
    <path d="M38 34 L82 34 L76 96 L44 96 Z" {...st(color, 3.5)} />
    <path d="M50 34 L52 96 M70 34 L68 96" {...st(color, 2.5)} />
    <path d="M60 52 Q70 66 60 82 Q50 66 60 52 Z" {...st(accent, 3)} />
    <path d="M44 96 H76 M52 104 H68 M60 96 V104" {...st(color, 3)} />
  </svg>
);

// Geometric jod (divider): dono taraf Star8, beech mein zigzag band. Plain circle nahi.
export const GeometricDivider: React.FC<{ width?: number; color?: string; accent?: string }> = ({ width = 560, color = INK, accent = GOLD }) => (
  <svg width={width} height={44} viewBox="0 0 560 44" aria-hidden="true">
    <path d="M40 22 H200 M360 22 H520" {...st(color, 2.5)} />
    <path d="M212 22 L224 12 L236 22 L248 32 L260 22 L272 12 L284 22 L296 32 L308 22 L320 12 L332 22 L344 32 L348 22" {...st(accent, 2.5)} />
    {[[20, 22], [540, 22]].map(([x, y], i) => (
      <polygon
        key={i}
        points={Array.from({ length: 16 }, (_, k) => {
          const a = (Math.PI * 2 * k) / 16 - Math.PI / 2;
          const r = k % 2 === 0 ? 14 : 9;
          return `${x + r * Math.cos(a)},${y + r * Math.sin(a)}`;
        }).join(' ')}
        fill="none"
        stroke={accent}
        strokeWidth={2}
      />
    ))}
  </svg>
);

export const CheckSquare: React.FC<{ size?: number; color?: string; bg?: string }> = ({ size = 56, color = '#FFFFFF', bg = '#10B981' }) => (
  <div style={{ width: size, height: size, borderRadius: 14, background: bg, display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 'none', border: '2.5px solid #065F46', boxShadow: '0 4px 0 #065F46' }}>
    <svg width={size * 0.6} height={size * 0.6} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12.5l4.5 4.5L19 7" /></svg>
  </div>
);
