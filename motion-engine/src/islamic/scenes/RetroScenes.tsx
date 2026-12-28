import React from 'react';
import { interpolate } from 'remotion';
import { ARABIC, JAKARTA, SERIF, Stage, Stamp, Star8, bouncy, neoCard, GOLD, EMERALD, INK, PAPER } from '../retro';
import type { SceneProps } from '../retro';
import { GeometricDivider } from './Ornaments';
import { TopicArt } from '../TopicArt';

// 1) HeroStampHook: tilted manuscript/browser card + angled retro stamp badge.
export const HeroStampHook: React.FC<SceneProps> = ({ ui, t, fps, dark, stamp, art, pal }) => {
  const card = bouncy(t, fps, 0);
  const words: string[] = String(ui.text || ui.title || '').split(' ').filter(Boolean);
  return (
    <Stage>
      <div style={{ position: 'relative', width: 860, opacity: card, transform: `translateY(${(1 - card) * 90}px) rotate(${(1 - card) * -7 + 1.5}deg)`, transformOrigin: 'center' }}>
        {stamp ? <Stamp text={stamp} t={t} fps={fps} dark={dark} /> : null}
        <div style={neoCard(dark, { padding: '58px 52px 50px', transform: 'rotate(-1.5deg)' })}>
          <div style={{ display: 'flex', gap: 12, marginBottom: 34, alignItems: 'center' }}>
            {[0, 1, 2].map((i) => (
              <div key={i} style={{ width: 22, height: 22, borderRadius: 11, border: '2.5px solid rgba(128,128,128,0.6)', background: i === 0 ? GOLD : 'transparent' }} />
            ))}
            <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 10 }}>
              <Star8 size={34} color={pal.accent} />
              <div style={{ fontFamily: JAKARTA, fontWeight: 800, fontSize: 24, letterSpacing: 3, color: pal.fg }}>{String(art || 'ilm').toUpperCase()}</div>
            </div>
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px 16px' }}>
            {words.map((w, i) => {
              const p = bouncy(t, fps, 0.1 + i * 0.055);
              const hot = /\?$/.test(w) || i === words.length - 1;
              return (
                <span key={i} style={{ display: 'inline-block', opacity: p, transform: `translateY(${(1 - p) * 40}px)`, fontFamily: i % 3 === 2 ? SERIF : JAKARTA, fontStyle: i % 3 === 2 ? 'italic' : 'normal', fontWeight: i % 3 === 2 ? 400 : 800, fontSize: 64, lineHeight: 1.18, color: hot ? (pal.accent) : pal.fg, background: hot && !dark ? GOLD : undefined, padding: hot && !dark ? '0 12px' : 0, borderRadius: 10, boxShadow: hot && !dark ? '0 4px 0 rgba(0,0,0,0.35)' : undefined }}>
                  {w}
                </span>
              );
            })}
          </div>
          <div style={{ marginTop: 18, display: 'flex', justifyContent: 'center' }}>
            <TopicArt kind={art || 'dua'} color={pal.fg} accent={pal.accent} size={112} />
          </div>
          <div style={{ marginTop: 16, display: 'flex', justifyContent: 'center' }}>
            <GeometricDivider width={620} color={pal.line} accent={pal.accent} />
          </div>
        </div>
      </div>
    </Stage>
  );
};

// 2) BentoUnlockGrid: 2x2 bento grid, items ek-ek karke unlock, green checkmark.
export const BentoUnlockGrid: React.FC<SceneProps> = ({ ui, t, fps, dark, stage = 0, pal }) => {
  const items: string[] = ui.items || [];
  const focus = stage % Math.max(1, items.length);
  return (
    <Stage>
      <div style={{ width: '100%', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 26 }}>
        {items.slice(0, 4).map((it, i) => {
          const p = bouncy(t, fps, 0.08 + i * 0.18);
          const on = i === focus;
          return (
            <div key={i} style={neoCard(dark, { gridRow: i === 0 ? 'span 2' : undefined, padding: 34, minHeight: i === 0 ? 300 : 137, display: 'flex', flexDirection: i === 0 ? 'column' : 'row', alignItems: i === 0 ? 'flex-start' : 'center', gap: 22, justifyContent: 'center', opacity: p, transform: `scale(${0.85 + 0.15 * p})`, borderColor: on ? pal.accent : undefined, background: on && !dark ? '#FFFBEB' : undefined })}>
              <div style={{ transform: on ? 'rotate(-6deg)' : 'rotate(0deg)' }}>
                {on ? (
                  <div style={{ width: 60, height: 60, borderRadius: 16, background: pal.accent2, border: `2.5px solid ${INK}`, boxShadow: `0 5px 0 ${INK}`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <svg width={34} height={34} viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12.5l4.5 4.5L19 7" /></svg>
                  </div>
                ) : (
                  <Star8 size={60} color={pal.accent} fill={dark ? 'rgba(251,191,36,0.14)' : '#FFFBEB'} />
                )}
              </div>
              <div style={{ fontFamily: JAKARTA, fontWeight: 800, fontSize: i === 0 ? 46 : 36, lineHeight: 1.2, color: on ? (pal.accent) : pal.fg }}>{it}</div>
            </div>
          );
        })}
      </div>
    </Stage>
  );
};

// 3) SpotlightRevealCard: animated curtains + spotlight revealing arabic/quote card.
export const SpotlightRevealCard: React.FC<SceneProps> = ({ ui, t, fps, dark, stamp, pal, art }) => {
  const p = bouncy(t, fps, 0.15);
  // Curtains start closed for one frame, then move OUTWARD. The old direction
  // moved both panels inward and left the central content hidden in the video.
  const left = interpolate(t, [0, 0.55], [0, -105], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const right = interpolate(t, [0, 0.55], [0, 105], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const isArabic = !!ui.arabic;
  return (
    <Stage>
      <div style={{ position: 'relative', width: 900, height: 700, overflow: 'hidden', borderRadius: 30, border: '1px solid rgba(77,102,83,0.14)', boxShadow: '0 18px 50px rgba(47,67,52,0.10)' }}>
        <div style={{ position: 'absolute', inset: 0, background: `radial-gradient(560px 480px at 50% 34%, ${dark ? 'rgba(251,191,36,0.20)' : 'rgba(251,191,36,0.30)'}, transparent 70%)` }} />
        <div style={{ position: 'absolute', top: -6, bottom: -6, left: 0, width: '54%', transform: `translateX(${left}%)`, background: dark ? '#111827' : INK, borderRight: '1px solid rgba(255,255,255,0.36)', zIndex: 2 }} />
        <div style={{ position: 'absolute', top: -6, bottom: -6, right: 0, width: '54%', transform: `translateX(${right}%)`, background: dark ? '#111827' : INK, borderLeft: '1px solid rgba(255,255,255,0.36)', zIndex: 2 }} />
        <div style={{ position: 'absolute', left: 40, right: 40, top: 70, bottom: 60, opacity: p, transform: `scale(${0.86 + 0.14 * p})`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center', padding: '0 44px' }}>
          {stamp ? <div style={{ position: 'absolute', top: 8, right: 8, transform: 'rotate(8deg)', padding: '8px 18px', border: `3px double ${pal.accent}`, borderRadius: 12, fontFamily: JAKARTA, fontWeight: 800, fontSize: 22, letterSpacing: 2, color: pal.accent, background: dark ? 'rgba(11,11,15,0.8)' : PAPER }}>{stamp}</div> : null}
          {isArabic ? (
            <>
              <div dir="rtl" lang="ar" style={{ fontFamily: ARABIC, fontWeight: 700, fontSize: String(ui.arabic).length > 55 ? 56 : 70, lineHeight: 1.85, color: pal.fg, unicodeBidi: 'isolate' }}>{ui.arabic}</div>
              <div style={{ width: 120, height: 4, background: pal.accent, margin: '26px 0', borderRadius: 2 }} />
              <div style={{ fontFamily: SERIF, fontStyle: 'italic', fontSize: 38, lineHeight: 1.3, color: pal.accent }}>{ui.translit}</div>
              <div style={{ fontFamily: JAKARTA, fontWeight: 600, fontSize: 32, lineHeight: 1.35, color: pal.muted, marginTop: 18 }}>{ui.meaning}</div>
              <div style={{ marginTop: 26, padding: '10px 26px', borderRadius: 999, background: pal.accent, color: dark ? '#1F2937' : '#F9FAFB', fontFamily: JAKARTA, fontWeight: 800, fontSize: 26, letterSpacing: 1.5 }}>{ui.source}</div>
            </>
          ) : (
            <>
              <TopicArt kind={art || 'minar'} color={pal.fg} accent={pal.accent} size={190} />
              <div style={{ fontFamily: SERIF, fontStyle: 'italic', fontSize: 48, lineHeight: 1.25, color: pal.fg, marginTop: 18 }}>“{ui.text || ui.title || ''}”</div>
              <div style={{ width: 120, height: 4, background: pal.accent, margin: '30px 0 16px', borderRadius: 2 }} />
              <div style={{ fontFamily: JAKARTA, fontWeight: 700, fontSize: 30, letterSpacing: 2, color: pal.accent }}>{ui.by || ''}</div>
            </>
          )}
        </div>
      </div>
    </Stage>
  );
};

// 4) AnimatedCounterMetric: slot-machine rolling counter in a glowing frame.
export const AnimatedCounterMetric: React.FC<SceneProps> = ({ ui, t, fps, dark, stamp, pal }) => {
  const frame = bouncy(t, fps, 0);
  const raw = parseInt(String(ui.value ?? '').replace(/[^0-9]/g, ''), 10) || 0;
  const shown = raw < 1000 ? Math.round(interpolate(t, [0.08, 0.95], [0, raw], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })) : raw;
  const val = String(shown);
  return (
    <Stage>
      <div style={{ position: 'relative', opacity: frame, transform: `scale(${0.9 + 0.1 * frame})` }}>
        {stamp ? <Stamp text={stamp} t={t} fps={fps} dark={dark} /> : null}
        <div style={{ padding: 22, borderRadius: 34, background: dark ? 'rgba(251,191,36,0.08)' : 'rgba(251,191,36,0.16)', border: `2.5px solid ${pal.accent}`, boxShadow: dark ? '0 0 70px rgba(251,191,36,0.35), 0 6px 0 rgba(0,0,0,0.5)' : `0 0 70px rgba(251,191,36,0.45), 0 6px 0 ${INK}` }}>
          <div style={{ display: 'flex', gap: 14, justifyContent: 'center' }}>
            {val.split('').map((d, i) => (
              <div key={i} style={{ width: 118, height: 164, borderRadius: 20, background: dark ? '#0B0B0F' : INK, border: `2.5px solid rgba(251,191,36,0.5)`, boxShadow: 'inset 0 10px 30px rgba(0,0,0,0.55)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: JAKARTA, fontWeight: 800, fontSize: 104, color: GOLD, overflow: 'hidden' }}>
                {d}
              </div>
            ))}
            {ui.suffix ? <div style={{ alignSelf: 'flex-end', paddingBottom: 12, fontFamily: JAKARTA, fontWeight: 800, fontSize: 62, color: pal.accent }}>{ui.suffix}</div> : null}
          </div>
        </div>
      </div>
      <div style={{ marginTop: 48, fontFamily: JAKARTA, fontWeight: 800, fontSize: 54, color: pal.fg, textAlign: 'center', opacity: bouncy(t, fps, 0.5) }}>{ui.label}</div>
      <div style={{ marginTop: 14, fontFamily: SERIF, fontStyle: 'italic', fontSize: 36, color: pal.muted, textAlign: 'center', opacity: bouncy(t, fps, 0.65) }}>{ui.sub}</div>
    </Stage>
  );
};

// 5) SplitComparisonTimeline: before/after ya era/location card, Islamic SVG ornaments.
export const SplitComparisonTimeline: React.FC<SceneProps> = ({ ui, t, fps, dark, sceneIndex, pal, art }) => {
  const items = (ui.items || []) as [string, string][];
  const a = items[0] || ['', ''];
  const b = items[1] || items[0] || ['', ''];
  const pa = bouncy(t, fps, 0.05);
  const pb = bouncy(t, fps, 0.3);
  const isEra = /1[0-9]{3}|2[0-9]{3}|CE|AH/i.test(`${a[0]}${b[0]}`);
  return (
    <Stage>
      <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 30 }}>
        {[[a, pa, -70], [b, pb, 70]].map((pair, idx) => {
          const [x, p, dx] = pair as [[string, string], number, number];
          return (
            <div key={idx} style={neoCard(dark, { width: '100%', padding: '36px 40px', display: 'flex', alignItems: 'center', gap: 32, opacity: p, transform: `translateX(${(1 - p) * dx}px)`, background: idx === 0 && !dark ? '#FFFBEB' : undefined })}>
              <div style={{ flex: 'none', width: 132, height: 132, borderRadius: 28, border: `2.5px solid ${dark ? 'rgba(255,255,255,0.25)' : INK}`, background: dark ? 'rgba(251,191,36,0.07)' : '#FFFBEB', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 5px 0 rgba(0,0,0,0.35)' }}>
                <TopicArt kind={art || 'minar'} color={pal.accent} accent={dark ? '#F9FAFB' : '#B45309'} size={96} />
              </div>
              <div>
                <div style={{ fontFamily: JAKARTA, fontWeight: 800, fontSize: 62, lineHeight: 1, color: pal.accent }}>{x[0]}</div>
                <div style={{ fontFamily: SERIF, fontStyle: 'italic', fontSize: 38, lineHeight: 1.25, color: pal.fg, marginTop: 12 }}>{x[1]}</div>
              </div>
            </div>
          );
        })}
        <div style={{ display: 'flex', justifyContent: 'center', opacity: pb }}>
          <GeometricDivider width={560} color={pal.line} accent={pal.accent} />
        </div>
        <div style={{ textAlign: 'center', fontFamily: JAKARTA, fontWeight: 700, fontSize: 28, letterSpacing: 4, color: dark ? 'rgba(255,255,255,0.6)' : '#4B5563', opacity: bouncy(t, fps, 0.55) }}>
          {isEra ? 'TAREEKH' : 'MUKAALMA'} — {String(sceneIndex + 1).padStart(2, '0')}
        </div>
      </div>
    </Stage>
  );
};

// 6) InteractiveCtaPrompt: social comment/save mockup typing "AMEEN" / "DUA" + cursor click.
export const InteractiveCtaPrompt: React.FC<SceneProps> = ({ ui, t, fps, dark, sceneIndex, pal }) => {
  const isQuestion = ui.type === 'question';
  const mode = isQuestion ? 'YOUR ANSWER' : 'FOLLOW';
  const p = bouncy(t, fps, 0);
  const typed = mode.slice(0, Math.max(0, Math.floor(interpolate(t, [0.3, 1.2], [0, mode.length], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }))));
  const click = bouncy(t, fps, 1.4);
  return (
    <Stage>
      <div style={{ width: '100%', opacity: p, transform: `translateY(${(1 - p) * 60}px)` }}>
        <div style={{ fontFamily: JAKARTA, fontWeight: 800, fontSize: 74, textAlign: 'center', color: pal.fg, marginBottom: 44, lineHeight: 1.12 }}>{ui.title || ui.text || 'Kya aap jaante hain?'}</div>
        <div style={neoCard(dark, { padding: '40px 38px' })}>
          <div style={{ display: 'flex', gap: 16, marginBottom: 34 }}>
            <div style={{ width: 56, height: 56, borderRadius: 28, background: pal.accent, border: '1px solid rgba(77,102,83,0.14)' }} />
            <div style={{ flex: 1, display: 'flex', alignItems: 'center', gap: 12, padding: '18px 26px', borderRadius: 999, border: `2.5px solid ${dark ? 'rgba(255,255,255,0.3)' : INK}`, background: dark ? 'rgba(255,255,255,0.05)' : PAPER }}>
              <span style={{ fontFamily: JAKARTA, fontWeight: 700, fontSize: 30, color: pal.fg, letterSpacing: 2 }}>{typed}</span>
              <span style={{ width: 4, height: 40, background: pal.accent, opacity: Math.floor(t / 0.28) % 2 === 0 ? 1 : 0 }} />
              <div style={{ marginLeft: 'auto', transform: `scale(${click})`, padding: '12px 30px', borderRadius: 999, background: pal.accent, color: dark ? '#1F2937' : '#fff', fontFamily: JAKARTA, fontWeight: 800, fontSize: 30, boxShadow: `0 4px 0 ${dark ? '#B45309' : '#065F46'}` }}>{isQuestion ? 'Comment' : 'Follow'}</div>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 40, borderTop: `2.5px solid ${dark ? 'rgba(255,255,255,0.15)' : 'rgba(17,24,39,0.15)'}`, paddingTop: 30, justifyContent: 'space-around' }}>
            {(isQuestion ? ['Comment karo', 'Share karo', 'Save karo'] : ['Save karo', 'Share karo', 'Follow karo']).map((lbl, i) => (
              <div key={lbl} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12, opacity: bouncy(t, fps, 0.5 + i * 0.14), transform: `scale(${bouncy(t, fps, 1.35 + i * 0.06)})` }}>
                <svg width={52} height={52} viewBox="0 0 24 24" fill="none" stroke={pal.accent} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                  {i === 0 && <path d="M6 3h12v18l-6-4-6 4z" />}
                  {i === 1 && <><path d="M4 12v7a1 1 0 001 1h14a1 1 0 001-1v-7" /><path d="M12 15V3" /><path d="M7.5 7.5L12 3l4.5 4.5" /></>}
                  {i === 2 && <><circle cx="9" cy="8" r="4" /><path d="M2.5 20a6.5 6.5 0 0113 0" /><path d="M19 8v6M16 11h6" /></>}
                </svg>
                <div style={{ fontFamily: JAKARTA, fontWeight: 700, fontSize: 27, color: pal.fg }}>{lbl}</div>
              </div>
            ))}
          </div>
        </div>
        <div style={{ marginTop: 36, textAlign: 'center', fontFamily: JAKARTA, fontWeight: 700, fontSize: 30, letterSpacing: 2, color: pal.accent, opacity: bouncy(t, fps, 0.8) }}>{ui.handle || ''}</div>
      </div>
    </Stage>
  );
};
