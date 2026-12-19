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
import timeline from './data/timeline.generated.json';

const FONT = "'Inter','Plus Jakarta Sans','Segoe UI',system-ui,sans-serif";

const pop = (frame: number, fps: number, delay = 0, damping = 18, mass = 0.8) =>
  spring({
    frame: Math.max(0, frame - delay * fps),
    from: 0,
    to: 1,
    fps,
    config: { damping, mass },
  });

const KeywordText: React.FC<{ text: string; keywords: string[]; theme: any }> = ({ text, keywords, theme }) => {
  const escaped = keywords.map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  const regex = new RegExp(`(${escaped.join('|')})`, 'gi');
  const pieces = text.split(regex);
  return (
    <>
      {pieces.map((piece, i) => {
        const hit = keywords.some((k) => k.toLowerCase() === piece.toLowerCase());
        return hit ? (
          <span key={i} style={{ color: theme.accent, fontStyle: 'italic' }}>
            {piece}
          </span>
        ) : (
          <span key={i}>{piece}</span>
        );
      })}
    </>
  );
};

const Caption: React.FC<{ phrase: any; theme: any; frame: number }> = ({ phrase, theme, frame }) => {
  if (frame < phrase.startFrame || frame >= phrase.endFrame) return null;
  const p = spring({
    frame: Math.max(0, frame - phrase.startFrame),
    from: 0,
    to: 1,
    fps: 60,
    config: { damping: 20, mass: 0.7 },
  });
  const light = ['#F4F6FA', '#F6EBDD'].includes(theme.bg);
  return (
    <AbsoluteFill
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        bottom: 300,
        alignItems: 'center',
        justifyContent: 'flex-start',
        opacity: p,
        transform: `translateY(${(1 - p) * 30}px)`,
      }}
    >
      <div
        style={{
          maxWidth: 920,
          padding: '22px 34px',
          borderRadius: 24,
          background: theme.card,
          border: `1px solid ${theme.accent}44`,
          backdropFilter: 'blur(14px)',
          color: theme.fg,
          fontFamily: FONT,
          fontSize: 54,
          lineHeight: 1.18,
          fontWeight: 700,
          textAlign: 'center',
          textShadow: light ? '0 2px 18px rgba(0,0,0,0.12)' : '0 2px 24px rgba(0,0,0,0.45)',
        }}
      >
        <KeywordText text={phrase.text} keywords={phrase.keywords || []} theme={theme} />
      </div>
    </AbsoluteFill>
  );
};

const Ticker: React.FC<{ frame: number; theme: any }> = ({ frame, theme }) => {
  const words = ['SABR', 'TAWAKKUL', 'DUA', 'SUKOON'];
  const text = words.join('   ✦   ');
  const loop = 1200;
  const x = -((frame % loop) * 1.15);
  return (
    <AbsoluteFill
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        bottom: 190,
        height: 64,
        overflow: 'hidden',
        background: theme.card,
        borderTop: `1px solid ${theme.accent}44`,
        borderBottom: `1px solid ${theme.accent}44`,
        backdropFilter: 'blur(12px)',
      }}
    >
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: 0,
          bottom: 0,
          display: 'flex',
          alignItems: 'center',
          gap: 34,
          whiteSpace: 'nowrap',
          color: theme.fg,
          fontFamily: FONT,
          fontSize: 27,
          fontWeight: 800,
          letterSpacing: 1.6,
          transform: `translateX(${x}px)`,
        }}
      >
        <span>{text}</span>
        <span>{text}</span>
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
        bottom: 90,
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

const ChapterPill: React.FC<{ scene: any; local: number; fps: number }> = ({ scene, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill
      style={{
        position: 'absolute',
        top: 70,
        left: 70,
        opacity: p,
        transform: `scale(${0.85 + 0.15 * p}) translateY(${(1 - p) * -20}px)`,
      }}
    >
      <div
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 12,
          padding: '14px 22px',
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

const Geometric: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 16, 0.9);
  const rot = interpolate(local, [0, 300], [0, 180], { extrapolateRight: 'clamp' });
  return (
    <AbsoluteFill
      style={{
        alignItems: 'center',
        justifyContent: 'center',
        opacity: p,
        transform: `scale(${0.85 + 0.15 * p}) translateY(${(1 - p) * 40}px)`,
      }}
    >
      <div style={{ position: 'relative', width: 760, height: 760, alignItems: 'center', justifyContent: 'center' }}>
        <svg
          style={{ position: 'absolute', width: 760, height: 760, transform: `rotate(${rot}deg)`, opacity: 0.9 }}
          viewBox="0 0 200 200"
        >
          <g stroke={theme.accent} strokeWidth="1.2" fill="none" opacity="0.85">
            <circle cx="100" cy="100" r="84" />
            <rect x="44" y="44" width="112" height="112" rx="8" />
            <rect x="44" y="44" width="112" height="112" rx="8" transform="rotate(45 100 100)" />
            <path d="M100 20 L111 78 L180 100 L111 122 L100 180 L89 122 L20 100 L89 78 Z" />
          </g>
        </svg>
        <div
          style={{
            position: 'relative',
            width: 540,
            padding: '44px 40px',
            borderRadius: 36,
            background: theme.card,
            border: `1px solid ${theme.accent}66`,
            backdropFilter: 'blur(18px)',
            textAlign: 'center',
            boxShadow: `0 30px 90px rgba(0,0,0,0.35)`,
          }}
        >
          <div style={{ fontSize: 88, fontWeight: 900, color: theme.fg, letterSpacing: 2 }}>{ui.title}</div>
          <div style={{ fontSize: 29, color: theme.muted, marginTop: 12 }}>{ui.subtitle}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Reference: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill
      style={{
        alignItems: 'center',
        justifyContent: 'center',
        opacity: p,
        transform: `translateY(${(1 - p) * 50}px) scale(${0.95 + 0.05 * p})`,
      }}
    >
      <div
        style={{
          width: 900,
          padding: '48px 52px',
          borderRadius: 38,
          background: theme.card,
          border: `1px solid ${theme.accent}66`,
          backdropFilter: 'blur(20px)',
          boxShadow: `0 30px 90px rgba(0,0,0,0.28)`,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
          <div
            style={{
              width: 68,
              height: 68,
              borderRadius: 20,
              background: `linear-gradient(135deg, ${theme.accent}, ${theme.accent2})`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#fff',
              fontSize: 34,
              fontWeight: 900,
            }}
          >
            {ui.title === 'QURAN' ? 'Q' : 'H'}
          </div>
          <div>
            <div style={{ fontSize: 42, fontWeight: 900, color: theme.fg }}>{ui.title}</div>
            <div style={{ fontSize: 24, color: theme.muted }}>{ui.subtitle}</div>
          </div>
        </div>
        <div style={{ marginTop: 34, display: 'grid', gap: 14 }}>
          {ui.lines.map((line: string, i: number) => (
            <div key={line} style={{ display: 'flex', alignItems: 'center', gap: 14, fontSize: 28, color: theme.fg }}>
              <span style={{ width: 10, height: 10, borderRadius: 999, background: theme.accent2 }} />
              {line}
            </div>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Counter: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  const num = Math.round(
    interpolate(local, [0, 2.5 * fps], [ui.from ?? 0, ui.to ?? 100], { extrapolateRight: 'clamp' })
  );
  const progress = interpolate(local, [0, 2.5 * fps], [0, 1], { extrapolateRight: 'clamp' });
  const dash = 2 * Math.PI * 220;
  return (
    <AbsoluteFill
      style={{
        alignItems: 'center',
        justifyContent: 'center',
        opacity: p,
        transform: `scale(${0.9 + 0.1 * p})`,
      }}
    >
      <div style={{ position: 'relative', width: 520, height: 520, alignItems: 'center', justifyContent: 'center' }}>
        <svg width="520" height="520" style={{ transform: 'rotate(-90deg)' }}>
          <circle cx="260" cy="260" r="220" fill="none" stroke={`${theme.accent}33`} strokeWidth="18" />
          <circle
            cx="260"
            cy="260"
            r="220"
            fill="none"
            stroke={theme.accent}
            strokeWidth="18"
            strokeLinecap="round"
            strokeDasharray={dash}
            strokeDashoffset={dash * (1 - progress)}
          />
        </svg>
        <div style={{ position: 'absolute', textAlign: 'center' }}>
          <div style={{ fontSize: 118, fontWeight: 900, color: theme.fg }}>
            {String(num).padStart(2, '0')}
            {ui.suffix}
          </div>
          <div style={{ fontSize: 32, color: theme.muted, fontWeight: 800 }}>{ui.title}</div>
          <div style={{ fontSize: 24, color: theme.muted }}>{ui.subtitle}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Checklist: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill
      style={{
        alignItems: 'center',
        justifyContent: 'center',
        opacity: p,
        transform: `translateY(${(1 - p) * 40}px)`,
      }}
    >
      <div
        style={{
          width: 900,
          padding: '44px 48px',
          borderRadius: 36,
          background: theme.card,
          border: `1px solid ${theme.accent}66`,
          backdropFilter: 'blur(18px)',
        }}
      >
        <div style={{ fontSize: 52, fontWeight: 900, color: theme.fg }}>{ui.title}</div>
        <div style={{ display: 'grid', gap: 16, marginTop: 28 }}>
          {ui.items.map((item: string, i: number) => {
            const ip = spring({
              frame: Math.max(0, local - (0.4 + i * 0.35) * fps),
              from: 0,
              to: 1,
              fps,
              config: { damping: 18, mass: 0.8 },
            });
            return (
              <div
                key={item}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 18,
                  opacity: ip,
                  transform: `translateX(${(1 - ip) * 50}px)`,
                }}
              >
                <div
                  style={{
                    width: 48,
                    height: 48,
                    borderRadius: 16,
                    background: `linear-gradient(135deg, ${theme.accent}, ${theme.accent2})`,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#fff',
                    fontSize: 24,
                    fontWeight: 900,
                  }}
                >
                  {ip > 0.5 ? '✓' : String(i + 1).padStart(2, '0')}
                </div>
                <div style={{ fontSize: 34, color: theme.fg, fontWeight: 700 }}>{item}</div>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Steps: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill
      style={{
        alignItems: 'center',
        justifyContent: 'center',
        opacity: p,
        transform: `translateY(${(1 - p) * 40}px)`,
      }}
    >
      <div style={{ display: 'flex', gap: 24, alignItems: 'stretch' }}>
        {ui.steps.map((step: string, i: number) => {
          const ip = spring({
            frame: Math.max(0, local - (0.35 + i * 0.35) * fps),
            from: 0,
            to: 1,
            fps,
            config: { damping: 18, mass: 0.8 },
          });
          return (
            <div
              key={step}
              style={{
                width: 270,
                minHeight: 330,
                padding: 30,
                borderRadius: 30,
                background: theme.card,
                border: `1px solid ${theme.accent}66`,
                backdropFilter: 'blur(18px)',
                opacity: ip,
                transform: `translateY(${(1 - ip) * 60}px) scale(${0.94 + 0.06 * ip})`,
              }}
            >
              <div style={{ fontSize: 44, fontWeight: 900, color: theme.accent2 }}>0{i + 1}</div>
              <div style={{ fontSize: 34, fontWeight: 900, color: theme.fg, marginTop: 28 }}>{step}</div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const Cta: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  const p = pop(local, fps, 0, 16, 0.9);
  return (
    <AbsoluteFill
      style={{
        alignItems: 'center',
        justifyContent: 'center',
        opacity: p,
        transform: `scale(${0.9 + 0.1 * p})`,
      }}
    >
      <div
        style={{
          width: 900,
          padding: '64px 56px',
          borderRadius: 44,
          background: theme.card,
          border: `1px solid ${theme.accent}66`,
          backdropFilter: 'blur(20px)',
          textAlign: 'center',
          boxShadow: `0 30px 90px rgba(0,0,0,0.28)`,
        }}
      >
        <div style={{ fontSize: 92, fontWeight: 900, color: theme.fg, letterSpacing: 2 }}>{ui.title}</div>
        <div style={{ fontSize: 34, color: theme.muted, marginTop: 18 }}>{ui.subtitle}</div>
      </div>
    </AbsoluteFill>
  );
};

const UiScene: React.FC<{ ui: any; theme: any; local: number; fps: number }> = ({ ui, theme, local, fps }) => {
  switch (ui.type) {
    case 'geometric':
      return <Geometric ui={ui} theme={theme} local={local} fps={fps} />;
    case 'reference':
      return <Reference ui={ui} theme={theme} local={local} fps={fps} />;
    case 'counter':
      return <Counter ui={ui} theme={theme} local={local} fps={fps} />;
    case 'checklist':
      return <Checklist ui={ui} theme={theme} local={local} fps={fps} />;
    case 'steps':
      return <Steps ui={ui} theme={theme} local={local} fps={fps} />;
    case 'cta':
      return <Cta ui={ui} theme={theme} local={local} fps={fps} />;
    default:
      return <Reference ui={ui} theme={theme} local={local} fps={fps} />;
  }
};

const SceneShell: React.FC<{ scene: any; local: number }> = ({ scene, local }) => {
  const { fps } = useVideoConfig();
  const p = pop(local, fps, 0, 18, 0.9);
  return (
    <AbsoluteFill style={{ opacity: p, transform: `scale(${0.98 + 0.02 * p})` }}>
      <ChapterPill scene={scene} local={local} fps={fps} />
      <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center' }}>
        <UiScene ui={scene.ui} theme={scene.theme} local={local} fps={fps} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const MotionReel: React.FC = () => {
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

      <Caption
        phrase={
          scene.phrases.find((p: any) => frame >= p.startFrame && frame < p.endFrame) ||
          scene.phrases[scene.phrases.length - 1]
        }
        theme={scene.theme}
        frame={frame}
      />
      <Ticker frame={frame} theme={scene.theme} />
      <Progress frame={frame} scenes={scenes} theme={scene.theme} />
    </AbsoluteFill>
  );
};