import React from 'react';
import { interpolate, spring } from 'remotion';
import type { Palette, Theme } from './themes';

export const SANS = "'PoppinsLocal','Poppins','Segoe UI',system-ui,sans-serif";
export const ARABIC = "'AmiriLocal','Amiri','Noto Naskh Arabic','Traditional Arabic',serif";

type P = { ui: any; pal: Palette; theme: Theme; t: number; fps: number };

// t = scene ke andar seconds. delay ke baad spring-in (0 -> 1).
export const pop = (t: number, fps: number, delay = 0, damping = 18, mass = 0.8) =>
  spring({ frame: Math.max(0, (t - delay) * fps), fps, from: 0, to: 1, config: { damping, mass } });

export const cardStyle = (theme: Theme, pal: Palette, extra: React.CSSProperties = {}): React.CSSProperties => {
  const base: React.CSSProperties = { borderRadius: theme.radius, ...extra };
  if (theme.cardStyle === 'glass') {
    return { ...base, background: pal.card, border: `1.5px solid ${pal.line}`, backdropFilter: 'blur(18px)', boxShadow: '0 24px 70px rgba(0,0,0,0.22)' };
  }
  if (theme.cardStyle === 'solid') {
    return { ...base, background: pal.bg2, border: `1.5px solid ${pal.line}`, boxShadow: '0 20px 60px rgba(0,0,0,0.20)' };
  }
  return { ...base, background: 'transparent', border: `3px solid ${pal.accent}`, boxShadow: 'none' };
};

const Center: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({ children, style }) => (
  <div style={{ position: 'absolute', left: 60, right: 60, top: 330, bottom: 640, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', ...style }}>
    {children}
  </div>
);

const Check: React.FC<{ c: string; bg: string; size?: number }> = ({ c, bg, size = 64 }) => (
  <div style={{ width: size, height: size, borderRadius: size / 2.6, background: bg, display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 'none' }}>
    <svg width={size * 0.58} height={size * 0.58} viewBox="0 0 24 24" fill="none" stroke={c} strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12.5l4.5 4.5L19 7" /></svg>
  </div>
);

export const Hook: React.FC<P> = ({ ui, pal, theme, t, fps }) => {
  const words: string[] = String(ui.text).split(' ');
  const pulse = 1 + 0.03 * Math.sin(t * 3);
  return (
    <Center>
      <div style={{ width: 150, height: 150, borderRadius: 75, border: `4px solid ${pal.accent}`, display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 46, transform: `scale(${pulse * (0.7 + 0.3 * pop(t, fps, 0))})`, opacity: pop(t, fps, 0) }}>
        <svg width="84" height="84" viewBox="0 0 24 24" fill="none" stroke={pal.accent2} strokeWidth="2" strokeLinecap="round"><path d="M12 3l2.2 5.6L20 9.3l-4.4 3.9L17 19l-5-3-5 3 1.4-5.8L4 9.3l5.8-.7z" /></svg>
      </div>
      <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '8px 20px', fontFamily: SANS, fontWeight: 800, fontSize: 82, lineHeight: 1.12, color: pal.fg, textAlign: 'center' }}>
        {words.map((w, i) => {
          const p = pop(t, fps, 0.15 + i * 0.07, 16, 0.7);
          const hot = i === words.length - 1 || /\?$/.test(w);
          return <span key={i} style={{ display: 'inline-block', opacity: p, transform: `translateY(${(1 - p) * 40}px)`, color: hot ? pal.accent2 : pal.fg }}>{w}</span>;
        })}
      </div>
    </Center>
  );
};

export const Monogram: React.FC<P> = ({ ui, pal, theme, t, fps }) => {
  const p = pop(t, fps, 0, 16, 0.9);
  const rot = interpolate(t, [0, 8], [0, 40]);
  return (
    <Center>
      <div style={{ position: 'relative', width: 420, height: 420, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: p, transform: `scale(${0.8 + 0.2 * p})` }}>
        <svg width="420" height="420" viewBox="0 0 420 420" style={{ position: 'absolute', transform: `rotate(${rot}deg)` }}>
          <circle cx="210" cy="210" r="196" fill="none" stroke={pal.line} strokeWidth="3" strokeDasharray="4 14" />
          <circle cx="210" cy="210" r="168" fill="none" stroke={pal.accent} strokeWidth="5" strokeDasharray={`${1055 * p} 1055`} strokeLinecap="round" />
        </svg>
        <div style={{ width: 300, height: 300, borderRadius: 150, background: `linear-gradient(140deg, ${pal.accent}, ${pal.accent2})`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: SANS, fontWeight: 800, fontSize: String(ui.monogram || '').length > 2 ? 92 : 120, color: pal.bg, letterSpacing: 2 }}>
          {ui.monogram}
        </div>
      </div>
      <div style={{ marginTop: 46, fontFamily: SANS, fontWeight: 800, fontSize: 62, color: pal.fg, textAlign: 'center', lineHeight: 1.15, opacity: pop(t, fps, 0.35), transform: `translateY(${(1 - pop(t, fps, 0.35)) * 30}px)` }}>{ui.name}</div>
      <div style={{ marginTop: 18, fontFamily: SANS, fontWeight: 600, fontSize: 36, color: pal.muted, opacity: pop(t, fps, 0.55) }}>{ui.tag}</div>
    </Center>
  );
};

export const NumberCard: React.FC<P> = ({ ui, pal, theme, t, fps }) => {
  const p = pop(t, fps, 0, 18, 0.9);
  const raw = parseInt(String(ui.value).replace(/[^0-9]/g, ''), 10) || 0;
  const count = raw < 1000 ? Math.round(interpolate(t, [0.1, 1.3], [0, raw], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })) : raw;
  const ring = interpolate(t, [0.1, 1.6], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const C = 2 * Math.PI * 250;
  return (
    <Center>
      <div style={{ position: 'relative', width: 600, height: 600, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: p, transform: `scale(${0.88 + 0.12 * p})` }}>
        <svg width="600" height="600" viewBox="0 0 600 600" style={{ position: 'absolute', transform: 'rotate(-90deg)' }}>
          <circle cx="300" cy="300" r="250" fill="none" stroke={pal.line} strokeWidth="16" />
          <circle cx="300" cy="300" r="250" fill="none" stroke={pal.accent} strokeWidth="16" strokeLinecap="round" strokeDasharray={C} strokeDashoffset={C * (1 - ring)} />
        </svg>
        <div style={{ textAlign: 'center', fontFamily: SANS }}>
          <div style={{ fontWeight: 800, fontSize: String(ui.value).length > 4 ? 150 : 190, color: pal.fg, lineHeight: 1 }}>
            {count}
            <span style={{ fontSize: 70, color: pal.accent2, fontWeight: 700 }}>{ui.suffix}</span>
          </div>
        </div>
      </div>
      <div style={{ marginTop: 40, fontFamily: SANS, fontWeight: 700, fontSize: 48, color: pal.fg, textAlign: 'center', opacity: pop(t, fps, 0.45) }}>{ui.label}</div>
      <div style={{ marginTop: 12, fontFamily: SANS, fontWeight: 500, fontSize: 34, color: pal.muted, textAlign: 'center', opacity: pop(t, fps, 0.6) }}>{ui.sub}</div>
    </Center>
  );
};

export const ListCard: React.FC<P> = ({ ui, pal, theme, t, fps }) => (
  <Center>
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 26 }}>
      {(ui.items as string[]).map((it, i) => {
        const p = pop(t, fps, 0.15 + i * 0.28, 17, 0.8);
        return (
          <div key={i} style={cardStyle(theme, pal, { display: 'flex', alignItems: 'center', gap: 28, padding: '34px 38px', opacity: p, transform: `translateX(${(1 - p) * (i % 2 ? -90 : 90)}px)` })}>
            <Check c={pal.bg} bg={pal.accent} />
            <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 48, color: pal.fg, lineHeight: 1.15 }}>{it}</div>
          </div>
        );
      })}
    </div>
  </Center>
);

export const Steps: React.FC<P> = ({ ui, pal, theme, t, fps }) => (
  <Center>
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 0, alignItems: 'center' }}>
      {(ui.items as string[]).map((it, i, arr) => {
        const p = pop(t, fps, 0.15 + i * 0.35, 17, 0.8);
        return (
          <React.Fragment key={i}>
            <div style={cardStyle(theme, pal, { width: '100%', display: 'flex', alignItems: 'center', gap: 30, padding: '32px 38px', opacity: p, transform: `scale(${0.92 + 0.08 * p})` })}>
              <div style={{ width: 72, height: 72, borderRadius: 36, background: pal.accent2, color: pal.bg, fontFamily: SANS, fontWeight: 800, fontSize: 40, display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 'none' }}>{i + 1}</div>
              <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 50, color: pal.fg }}>{it}</div>
            </div>
            {i < arr.length - 1 && <div style={{ width: 6, height: 34, background: pal.line, opacity: p }} />}
          </React.Fragment>
        );
      })}
    </div>
  </Center>
);

export const Timeline: React.FC<P> = ({ ui, pal, theme, t, fps }) => {
  const items = ui.items as [string, string][];
  const line = interpolate(t, [0.1, 0.4 + items.length * 0.4], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return (
    <Center>
      <div style={{ position: 'relative', width: '100%', paddingLeft: 120 }}>
        <div style={{ position: 'absolute', left: 52, top: 30, bottom: 30, width: 8, borderRadius: 4, background: pal.line }} />
        <div style={{ position: 'absolute', left: 52, top: 30, height: `calc(${line * 100}% - 60px)`, width: 8, borderRadius: 4, background: pal.accent }} />
        <div style={{ display: 'flex', flexDirection: 'column', gap: 36 }}>
          {items.map(([a, b], i) => {
            const p = pop(t, fps, 0.2 + i * 0.4, 17, 0.8);
            return (
              <div key={i} style={{ position: 'relative', opacity: p, transform: `translateX(${(1 - p) * 70}px)` }}>
                <div style={{ position: 'absolute', left: -92, top: 36, width: 44, height: 44, borderRadius: 22, background: pal.accent2, border: `8px solid ${pal.bg}` }} />
                <div style={cardStyle(theme, pal, { padding: '28px 36px' })}>
                  <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 70, color: pal.accent2, lineHeight: 1 }}>{a}</div>
                  <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 40, color: pal.fg, marginTop: 8 }}>{b}</div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </Center>
  );
};

export const Quote: React.FC<P> = ({ ui, pal, theme, t, fps }) => {
  const p = pop(t, fps, 0, 18, 0.9);
  return (
    <Center>
      <div style={cardStyle(theme, pal, { width: '100%', padding: '70px 56px', textAlign: 'center', opacity: p, transform: `translateY(${(1 - p) * 50}px) scale(${0.95 + 0.05 * p})` })}>
        <div style={{ fontFamily: 'Georgia,serif', fontSize: 190, lineHeight: 0.6, color: pal.accent2, height: 90 }}>“</div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 66, lineHeight: 1.2, color: pal.fg, marginTop: 10 }}>{ui.text}</div>
        <div style={{ width: 120, height: 6, borderRadius: 3, background: pal.accent, margin: '40px auto 26px' }} />
        <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 34, color: pal.muted }}>{ui.by}</div>
      </div>
    </Center>
  );
};

// Arabic text exact (bank.json se), koi per-letter/rotate/blur effect nahi. Sirf card fade-in.
export const ArabicCard: React.FC<P> = ({ ui, pal, theme, t, fps }) => {
  const p = pop(t, fps, 0, 18, 0.9);
  const n = String(ui.arabic).length;
  const size = n > 55 ? 64 : n > 32 ? 78 : 104;
  return (
    <Center>
      <div style={cardStyle(theme, pal, { width: '100%', padding: '56px 44px 44px', textAlign: 'center', opacity: p, transform: `translateY(${(1 - p) * 40}px)` })}>
        <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 28, letterSpacing: 4, color: pal.accent2, marginBottom: 26 }}>DUA</div>
        <div dir="rtl" lang="ar" style={{ fontFamily: ARABIC, fontWeight: 700, fontSize: size, lineHeight: 1.85, color: pal.fg, unicodeBidi: 'isolate' }}>{ui.arabic}</div>
        <div style={{ width: 120, height: 5, borderRadius: 3, background: pal.accent, margin: '30px auto' }} />
        <div style={{ fontFamily: SANS, fontWeight: 600, fontSize: 34, lineHeight: 1.3, color: pal.accent, opacity: pop(t, fps, 0.5), fontStyle: 'italic' }}>{ui.translit}</div>
        <div style={{ fontFamily: SANS, fontWeight: 500, fontSize: 36, lineHeight: 1.3, color: pal.muted, marginTop: 20, opacity: pop(t, fps, 0.8) }}>{ui.meaning}</div>
        <div style={{ display: 'inline-block', marginTop: 30, padding: '12px 30px', borderRadius: 999, background: pal.accent2, color: pal.bg, fontFamily: SANS, fontWeight: 700, fontSize: 30, opacity: pop(t, fps, 1.1) }}>{ui.source}</div>
      </div>
    </Center>
  );
};

export const Question: React.FC<P> = ({ ui, pal, theme, t, fps }) => {
  const p = pop(t, fps, 0, 18, 0.9);
  const typed = Math.floor(interpolate(t, [0.5, 1.8], [0, 14], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }));
  const placeholder = 'Comment karo...'.slice(0, typed);
  return (
    <Center>
      <div style={cardStyle(theme, pal, { width: '100%', padding: '56px 48px', opacity: p, transform: `scale(${0.94 + 0.06 * p})` })}>
        <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 28, letterSpacing: 4, color: pal.accent2 }}>SAWAAL</div>
        <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 62, lineHeight: 1.22, color: pal.fg, marginTop: 20 }}>{ui.text}</div>
        <div style={{ marginTop: 44, display: 'flex', alignItems: 'center', gap: 18, padding: '22px 28px', borderRadius: 999, background: pal.card, border: `2px solid ${pal.line}` }}>
          <div style={{ width: 52, height: 52, borderRadius: 26, background: pal.accent, flex: 'none' }} />
          <div style={{ flex: 1, fontFamily: SANS, fontWeight: 500, fontSize: 34, color: pal.muted }}>{placeholder}{Math.floor(t / 0.45) % 2 === 0 ? '|' : ''}</div>
          <div style={{ padding: '14px 28px', borderRadius: 999, background: pal.accent2, color: pal.bg, fontFamily: SANS, fontWeight: 800, fontSize: 30 }}>Post</div>
        </div>
      </div>
    </Center>
  );
};

const Icon: React.FC<{ kind: string; c: string }> = ({ kind, c }) => (
  <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke={c} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
    {kind === 'save' && <path d="M6 3h12v18l-6-4-6 4z" />}
    {kind === 'share' && <><path d="M4 12v7a1 1 0 001 1h14a1 1 0 001-1v-7" /><path d="M12 15V3" /><path d="M7.5 7.5L12 3l4.5 4.5" /></>}
    {kind === 'follow' && <><circle cx="9" cy="8" r="4" /><path d="M2.5 20a6.5 6.5 0 0113 0" /><path d="M19 8v6M16 11h6" /></>}
  </svg>
);

export const Cta: React.FC<P> = ({ ui, pal, theme, t, fps }) => {
  const p = pop(t, fps, 0, 16, 0.9);
  const items: [string, string][] = [['save', 'Save karo'], ['share', 'Share karo'], ['follow', 'Follow karo']];
  return (
    <Center>
      <div style={{ fontFamily: SANS, fontWeight: 800, fontSize: 84, color: pal.fg, textAlign: 'center', lineHeight: 1.1, opacity: p, transform: `scale(${0.9 + 0.1 * p})` }}>{ui.title}</div>
      <div style={{ display: 'flex', gap: 22, marginTop: 56 }}>
        {items.map(([k, label], i) => {
          const ip = pop(t, fps, 0.3 + i * 0.2, 14, 0.8);
          const beat = 1 + 0.04 * Math.sin(t * 5 + i);
          return (
            <div key={k} style={cardStyle(theme, pal, { width: 290, padding: '34px 10px', textAlign: 'center', opacity: ip, transform: `translateY(${(1 - ip) * 60}px) scale(${beat})` })}>
              <div style={{ display: 'flex', justifyContent: 'center' }}><Icon kind={k} c={pal.accent2} /></div>
              <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 34, color: pal.fg, marginTop: 14 }}>{label}</div>
            </div>
          );
        })}
      </div>
      <div style={{ marginTop: 56, padding: '18px 44px', borderRadius: 999, background: pal.accent, color: pal.bg, fontFamily: SANS, fontWeight: 800, fontSize: 40, opacity: pop(t, fps, 1.0) }}>{ui.handle}</div>
    </Center>
  );
};

export const Visual: React.FC<P> = (props) => {
  switch (props.ui.type) {
    case 'hook': return <Hook {...props} />;
    case 'monogram': return <Monogram {...props} />;
    case 'number': return <NumberCard {...props} />;
    case 'list': return <ListCard {...props} />;
    case 'steps': return <Steps {...props} />;
    case 'timeline': return <Timeline {...props} />;
    case 'quote': return <Quote {...props} />;
    case 'arabic': return <ArabicCard {...props} />;
    case 'question': return <Question {...props} />;
    case 'cta': return <Cta {...props} />;
    default: return <Quote {...props} ui={{ text: String(props.ui.text || ''), by: '' }} />;
  }
};
