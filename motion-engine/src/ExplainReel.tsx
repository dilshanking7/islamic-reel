import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import timeline from './data/timeline.explain.generated.json';

const FONT = "'Inter','Plus Jakarta Sans','Segoe UI',system-ui,sans-serif";

const pop = (frame: number, fps: number, delay = 0, damping = 18, mass = 0.8) =>
  spring({
    frame: Math.max(0, frame - delay * fps),
    from: 0,
    to: 1,
    fps,
    config: { damping, mass },
  });

const Chapter: React.FC<{ scene: any; local: number; fps: number }> = ({ scene, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill
      style={{
        position: 'absolute',
        top: 70,
        left: 70,
        opacity: p,
        transform: `scale(${0.88 + 0.12 * p}) translateY(${(1 - p) * -20}px)`,
      }}
    >
      <div
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 14,
          padding: '14px 24px',
          borderRadius: 999,
          background: scene.theme.card,
          border: `1px solid ${scene.theme.accent}55`,
          color: scene.theme.fg,
          fontFamily: FONT,
          fontSize: 25,
          fontWeight: 800,
          letterSpacing: 0.8,
          backdropFilter: 'blur(14px)',
        }}
      >
        <span style={{ color: scene.theme.accent2 }}>0{scene.chapter}</span>
        <span>|</span>
        <span>{scene.title.toUpperCase()}</span>
      </div>
    </AbsoluteFill>
  );
};

const Progress: React.FC<{ frame: number; scenes: any[]; theme: any }> = ({ frame, scenes, theme }) => {
  const current = Math.max(0, scenes.findIndex((s) => frame >= s.startFrame && frame < s.endFrame));
  const pct = ((current + 1) / scenes.length) * 100;
  return (
    <AbsoluteFill
      style={{
        position: 'absolute',
        left: 70,
        right: 70,
        bottom: 200,
        display: 'flex',
        alignItems: 'center',
        gap: 18,
      }}
    >
      <div style={{ color: theme.fg, fontSize: 24, fontWeight: 900, fontFamily: FONT }}>
        {String(current + 1).padStart(2, '0')}/{String(scenes.length).padStart(2, '0')}
      </div>
      <AbsoluteFill style={{ height: 12, borderRadius: 999, background: theme.card, overflow: 'hidden' }}>
        <AbsoluteFill
          style={{
            width: `${pct}%`,
            height: '100%',
            borderRadius: 999,
            background: `linear-gradient(90deg, ${theme.accent}, ${theme.accent2})`,
          }}
        />
      </AbsoluteFill>
      <div style={{ display: 'flex', gap: 8, flex: 1 }}>
        {scenes.map((s, i) => (
          <div key={s.id} style={{ flex: 1, height: 8, borderRadius: 999, background: theme.card, overflow: 'hidden' }}>
            <AbsoluteFill
              style={{
                width: i < current ? '100%' : i === current ? `${interpolate(frame, [s.startFrame, s.endFrame], [0, 100], { extrapolateRight: 'clamp' })}%` : '0%',
                height: '100%',
                background: i <= current ? theme.accent : 'transparent',
              }}
            />
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Nav: React.FC<{ theme: any }> = ({ theme }) => (
  <AbsoluteFill
    style={{
      position: 'absolute',
      left: 0,
      right: 0,
      bottom: 80,
      height: 64,
      alignItems: 'center',
      justifyContent: 'center',
      background: theme.card,
      borderTop: `1px solid ${theme.accent}44`,
      backdropFilter: 'blur(12px)',
    }}
  >
    <div style={{ color: theme.fg, fontFamily: FONT, fontSize: 24, fontWeight: 800, letterSpacing: 1.5 }}>
      ECC  <span style={{ color: theme.accent2 }}>✦</span> OPEN SOURCE  <span style={{ color: theme.accent2 }}>✦</span> ONE COMMAND
    </div>
  </AbsoluteFill>
);

const Toolkit: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 16, 0.9);
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: p, transform: `scale(${0.92 + 0.08 * p})` }}>
      <div style={{ display: 'flex', gap: 28 }}>
        {[
          { label: 'GitHub', color: theme.accent, glyph: 'GH' },
          { label: 'Claude Code', color: theme.accent2, glyph: 'CC' },
        ].map((item, i) => {
          const ip = spring({
            frame: Math.max(0, local - (0.3 + i * 0.25) * fps),
            from: 0,
            to: 1,
            fps,
            config: { damping: 18, mass: 0.8 },
          });
          return (
            <div
              key={item.label}
              style={{
                width: 380,
                padding: 34,
                borderRadius: 32,
                background: theme.card,
                border: `1px solid ${item.color}77`,
                backdropFilter: 'blur(18px)',
                opacity: ip,
                transform: `translateY(${(1 - ip) * 50}px) scale(${0.94 + 0.06 * ip})`,
              }}
            >
              <div style={{ width: 76, height: 76, borderRadius: 24, background: item.color, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#0B0F19', fontSize: 30, fontWeight: 900 }}>
                {item.glyph}
              </div>
              <div style={{ fontSize: 42, fontWeight: 900, color: theme.fg, marginTop: 24 }}>{item.label}</div>
            </div>
          );
        })}
      </div>
      <div style={{ display: 'flex', gap: 16, marginTop: 40 }}>
        {ui.items.map((item: string, i: number) => {
          const ip = spring({
            frame: Math.max(0, local - (0.9 + i * 0.15) * fps),
            from: 0,
            to: 1,
            fps,
            config: { damping: 18, mass: 0.8 },
          });
          return (
            <div
              key={item}
              style={{
                padding: '16px 24px',
                borderRadius: 999,
                background: theme.card,
                border: `1px solid ${theme.accent}55`,
                color: theme.fg,
                fontSize: 26,
                fontWeight: 800,
                opacity: ip,
                transform: `scale(${0.9 + 0.1 * ip})`,
              }}
            >
              {item}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const Stars: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  const target = parseInt(ui.value.replace(/[^0-9]/g, ''), 10) || 0;
  const value = Math.round(interpolate(local, [0, 2.2 * fps], [0, target], { extrapolateRight: 'clamp' })).toLocaleString('en-IN');
  const progress = interpolate(local, [0, 2.2 * fps], [0, 1], { extrapolateRight: 'clamp' });
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: p, transform: `scale(${0.94 + 0.06 * p})` }}>
      <div style={{ textAlign: 'center' }}>
        <div style={{ fontSize: 24, color: theme.muted, fontWeight: 800, letterSpacing: 2 }}>GITHUB STARS</div>
        <div style={{ fontSize: 150, fontWeight: 900, color: theme.fg, lineHeight: 1, marginTop: 16 }}>{value}</div>
        <div style={{ fontSize: 36, color: theme.muted, marginTop: 12 }}>{ui.label}</div>
      </div>
      <svg width="820" height="260" viewBox="0 0 820 260" style={{ marginTop: 30 }}>
        <path
          d="M0 210 L120 190 L240 180 L360 130 L480 120 L600 70 L820 20"
          fill="none"
          stroke={theme.accent}
          strokeWidth="12"
          strokeLinecap="round"
          pathLength="1"
          strokeDasharray="1"
          strokeDashoffset={1 - progress}
        />
        <circle cx="820" cy="20" r="16" fill={theme.accent2} />
      </svg>
      <div style={{ fontSize: 28, color: theme.muted, marginTop: 10 }}>{ui.caption}</div>
    </AbsoluteFill>
  );
};

const Inside: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: p, transform: `translateY(${(1 - p) * 40}px)` }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 24, width: 900 }}>
        {ui.items.map((item: [string, string], i: number) => {
          const ip = spring({
            frame: Math.max(0, local - (0.35 + i * 0.25) * fps),
            from: 0,
            to: 1,
            fps,
            config: { damping: 18, mass: 0.8 },
          });
          return (
            <div
              key={item[1]}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '34px 44px',
                borderRadius: 30,
                background: theme.card,
                border: `1px solid ${theme.accent}66`,
                backdropFilter: 'blur(18px)',
                opacity: ip,
                transform: `translateX(${(1 - ip) * 70}px)`,
              }}
            >
              <div style={{ fontSize: 76, fontWeight: 900, color: theme.accent2 }}>{item[0]}</div>
              <div style={{ fontSize: 38, fontWeight: 800, color: theme.fg }}>{item[1]}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const Team: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: p, transform: `scale(${0.94 + 0.06 * p})` }}>
      <div style={{ display: 'flex', gap: 26 }}>
        {ui.members.map((member: string, i: number) => {
          const ip = spring({
            frame: Math.max(0, local - (0.35 + i * 0.25) * fps),
            from: 0,
            to: 1,
            fps,
            config: { damping: 18, mass: 0.8 },
          });
          return (
            <div
              key={member}
              style={{
                width: 280,
                padding: 32,
                borderRadius: 30,
                background: theme.card,
                border: `1px solid ${theme.accent}66`,
                backdropFilter: 'blur(18px)',
                textAlign: 'center',
                opacity: ip,
                transform: `translateY(${(1 - ip) * 60}px) scale(${0.94 + 0.06 * ip})`,
              }}
            >
              <div style={{ width: 92, height: 92, margin: '0 auto', borderRadius: 30, background: `linear-gradient(135deg, ${theme.accent}, ${theme.accent2})`, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#0B0F19', fontSize: 36, fontWeight: 900 }}>
                {member[0]}
              </div>
              <div style={{ fontSize: 34, fontWeight: 900, color: theme.fg, marginTop: 20 }}>{member}</div>
            </div>
          );
        })}
      </div>
      <div style={{ fontSize: 34, color: theme.muted, marginTop: 36, textAlign: 'center' }}>{ui.caption}</div>
    </AbsoluteFill>
  );
};

const Creator: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 16, 0.9);
  const rotate = interpolate(local, [0, 300], [-8, 8], { extrapolateRight: 'clamp' });
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: p, transform: `scale(${0.92 + 0.08 * p})` }}>
      <div style={{ textAlign: 'center' }}>
        <svg width="360" height="340" viewBox="0 0 360 340" style={{ transform: `rotate(${rotate}deg)`, filter: `drop-shadow(0 20px 40px ${theme.accent}55)` }}>
          <path d="M180 40 L260 90 L260 200 Q260 270 180 300 Q100 270 100 200 L100 90 Z" fill={theme.accent2} stroke={theme.accent2} strokeWidth="8" />
          <path d="M100 110 H50 V220 Q50 270 100 280" fill="none" stroke={theme.accent2} strokeWidth="16" strokeLinecap="round" />
          <path d="M260 110 H310 V220 Q310 270 260 280" fill="none" stroke={theme.accent2} strokeWidth="16" strokeLinecap="round" />
          <path d="M180 110 V260 M140 170 H220" stroke={theme.accent2} strokeWidth="12" strokeLinecap="round" />
        </svg>
        <div style={{ fontSize: 40, fontWeight: 900, color: theme.fg, marginTop: 10 }}>{ui.badge}</div>
        <div style={{ fontSize: 34, color: theme.muted, marginTop: 14 }}>{ui.caption}</div>
      </div>
    </AbsoluteFill>
  );
};

const Terminal: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  const typed = Math.min(ui.command.length, Math.floor(interpolate(local, [0, 2.4 * fps], [0, ui.command.length], { extrapolateRight: 'clamp' })));
  const cursor = Math.floor(local / 0.45) % 2 === 0;
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: p, transform: `scale(${0.95 + 0.05 * p})` }}>
      <div style={{ width: 940, borderRadius: 34, overflow: 'hidden', background: '#080B12', border: `1px solid ${theme.accent}66`, boxShadow: `0 30px 90px rgba(0,0,0,0.45)` }}>
        <div style={{ height: 70, display: 'flex', alignItems: 'center', gap: 10, padding: '0 24px', background: '#111827' }}>
          <span style={{ width: 16, height: 16, borderRadius: 999, background: '#FF5F57' }} />
          <span style={{ width: 16, height: 16, borderRadius: 999, background: '#FEBC2E' }} />
          <span style={{ width: 16, height: 16, borderRadius: 999, background: '#28C840' }} />
        </div>
        <div style={{ padding: 40, fontFamily: "ui-monospace,SFMono-Regular,Menlo,monospace", fontSize: 40, color: theme.fg, lineHeight: 1.5 }}>
          <span style={{ color: theme.accent2 }}>$ </span>
          {ui.command.slice(0, typed)}
          {cursor ? <span style={{ color: theme.accent2 }}>_</span> : null}
        </div>
      </div>
      <div style={{ fontSize: 38, color: theme.muted, marginTop: 36 }}>{ui.caption}</div>
    </AbsoluteFill>
  );
};

const Tools: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: p, transform: `scale(${0.95 + 0.05 * p})` }}>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 270px)', gap: 22, justifyContent: 'center' }}>
        {ui.tools.map((tool: string, i: number) => {
          const ip = spring({
            frame: Math.max(0, local - (0.3 + i * 0.12) * fps),
            from: 0,
            to: 1,
            fps,
            config: { damping: 18, mass: 0.8 },
          });
          return (
            <div
              key={tool}
              style={{
                width: 270,
                padding: 30,
                borderRadius: 28,
                background: theme.card,
                border: `1px solid ${theme.accent}66`,
                backdropFilter: 'blur(18px)',
                fontSize: 32,
                fontWeight: 900,
                color: theme.fg,
                textAlign: 'center',
                opacity: ip,
                transform: `translateY(${(1 - ip) * 50}px) scale(${0.94 + 0.06 * ip})`,
              }}
            >
              {tool}
            </div>
          );
        })}
      </div>
      <div style={{ fontSize: 34, color: theme.muted, marginTop: 34 }}>{ui.caption}</div>
    </AbsoluteFill>
  );
};

const Cta: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 16, 0.9);
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', opacity: p, transform: `scale(${0.92 + 0.08 * p})` }}>
      <div style={{ textAlign: 'center' }}>
        <div style={{ fontSize: 110, fontWeight: 900, color: theme.fg, lineHeight: 1.1 }}>Link Chahiye?</div>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: 16, marginTop: 40, padding: '22px 26px', borderRadius: 999, background: theme.card, border: `1px solid ${theme.accent}66`, backdropFilter: 'blur(18px)', width: 760 }}>
          <span style={{ flex: 1, color: theme.muted, fontSize: 34, textAlign: 'left' }}>{ui.placeholder}</span>
          <span style={{ padding: '16px 30px', borderRadius: 999, background: `linear-gradient(135deg, ${theme.accent}, ${theme.accent2})`, color: '#0B0F19', fontSize: 30, fontWeight: 900 }}>Post</span>
        </div>
        <div style={{ fontSize: 44, color: theme.accent2, marginTop: 36, fontWeight: 900 }}>{ui.caption}</div>
      </div>
    </AbsoluteFill>
  );
};

const Visual: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  switch (ui.type) {
    case 'toolkit':
      return <Toolkit ui={ui} theme={theme} local={local} fps={fps} />;
    case 'stars':
      return <Stars ui={ui} theme={theme} local={local} fps={fps} />;
    case 'inside':
      return <Inside ui={ui} theme={theme} local={local} fps={fps} />;
    case 'team':
      return <Team ui={ui} theme={theme} local={local} fps={fps} />;
    case 'creator':
      return <Creator ui={ui} theme={theme} local={local} fps={fps} />;
    case 'terminal':
      return <Terminal ui={ui} theme={theme} local={local} fps={fps} />;
    case 'tools':
      return <Tools ui={ui} theme={theme} local={local} fps={fps} />;
    case 'cta':
      return <Cta ui={ui} theme={theme} local={local} fps={fps} />;
    default:
      return null;
  }
};

const SceneShell: React.FC<{ scene: any; local: number }> = ({ scene, local }) => {
  const { fps } = useVideoConfig();
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill style={{ opacity: p, transform: `scale(${0.98 + 0.02 * p})` }}>
      <Chapter scene={scene} local={local} fps={fps} />
      <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center' }}>
        <Visual ui={scene.ui} theme={scene.theme} local={local} fps={fps} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const ExplainReel: React.FC = () => {
  const frame = useCurrentFrame();
  const scenes = timeline.scenes;
  const idx = Math.max(0, scenes.findIndex((s) => frame >= s.startFrame && frame < s.endFrame));
  const scene = scenes[idx];
  const local = frame - scene.startFrame;
  const transitionFrames = 12;
  const t = interpolate(local, [0, transitionFrames], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.quad),
  });
  const prev = scenes[idx - 1];

  return (
    <AbsoluteFill style={{ backgroundColor: scene.theme.bg }}>
      {prev && <AbsoluteFill style={{ backgroundColor: prev.theme.bg, opacity: 1 - t }} />}
      <AbsoluteFill
        style={{
          opacity: t,
          transform: `translateY(${interpolate(t, [0, 1], [70, 0])}px)`,
          filter: `blur(${interpolate(t, [0, 1], [10, 0])}px)`,
        }}
      >
        <SceneShell scene={scene} local={local} />
      </AbsoluteFill>

      {scenes.flatMap((s) =>
        s.phrases.map((p: any) => (
          <Audio
            key={`${s.id}-${p.index}`}
            src={staticFile(p.file)}
            start={p.start}
            durationInSeconds={p.end - p.start}
          />
        ))
      )}

      <Progress frame={frame} scenes={scenes} theme={scene.theme} />
      <Nav theme={scene.theme} />
    </AbsoluteFill>
  );
};