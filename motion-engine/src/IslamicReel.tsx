import React, { useEffect, useState } from 'react';
import {
  AbsoluteFill, Audio, Easing, continueRender, delayRender, interpolate, staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import timeline from './data/timeline.islamic.generated.json';
import { getTheme, Palette, Theme } from './islamic/themes';
import { Background } from './islamic/Background';
import { Visual, SANS } from './islamic/Visuals';
import { Captions } from './islamic/Captions';

const T: any = timeline;

// Fonts repo ke andar (public/fonts). Network par depend nahi, aur render se pehle load hone ka wait karta hai.
const FONT_FILES: [string, string, string][] = [
  ['PoppinsLocal', 'fonts/poppins-latin-500-normal.woff2', '500'],
  ['PoppinsLocal', 'fonts/poppins-latin-600-normal.woff2', '600'],
  ['PoppinsLocal', 'fonts/poppins-latin-700-normal.woff2', '700'],
  ['PoppinsLocal', 'fonts/poppins-latin-800-normal.woff2', '800'],
  ['AmiriLocal', 'fonts/amiri-arabic-400-normal.woff2', '400'],
  ['AmiriLocal', 'fonts/amiri-arabic-700-normal.woff2', '700'],
];

const useFonts = () => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(
      FONT_FILES.map(async ([family, file, weight]) => {
        const f = new FontFace(family, `url(${staticFile(file)})`, { weight });
        await f.load();
        (document as any).fonts.add(f);
      })
    )
      .then(() => (document as any).fonts.ready)
      .then(() => continueRender(handle))
      .catch((e) => {
        console.error('font load fail', e);
        continueRender(handle);
      });
  }, [handle]);
};

const palOf = (theme: Theme, scene: any): Palette => (scene.alt ? theme.light : theme.dark);

const Badge: React.FC<{ scene: any; total: number; pal: Palette; theme: Theme; local: number; fps: number }> = ({ scene, total, pal, theme, local, fps }) => {
  const p = Math.min(1, local * fps / 10);
  return (
    <div style={{ position: 'absolute', top: 262, left: 60, right: 60, display: 'flex', alignItems: 'center', justifyContent: 'space-between', opacity: p, transform: `translateY(${(1 - p) * -16}px)` }}>
      <div style={{ display: 'inline-flex', alignItems: 'center', gap: 16, padding: '12px 26px 12px 12px', borderRadius: 999, background: pal.card, border: `1.5px solid ${pal.line}`, backdropFilter: 'blur(12px)' }}>
        <div style={{ width: 48, height: 48, borderRadius: 16, background: pal.accent, color: pal.bg, fontFamily: SANS, fontWeight: 800, fontSize: 28, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>{scene.chapter}</div>
        <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 30, color: pal.fg, letterSpacing: 0.4 }}>{scene.title}</div>
      </div>
      <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 26, color: pal.muted }}>{String(scene.chapter).padStart(2, '0')} / {String(total).padStart(2, '0')}</div>
    </div>
  );
};

const STAGE = 1.7;

const SceneLayer: React.FC<{ scene: any; total: number; theme: Theme; frame: number; fps: number; localT: number; seed: number }> = ({ scene, total, theme, frame, fps, localT, seed }) => {
  const pal = palOf(theme, scene);
  const stage = Math.floor(localT / STAGE);
  const phase = (localT % STAGE) / STAGE;
  const punch = phase < 0.18 ? 1 - phase / 0.18 : 0;
  const zoom = 1 + 0.035 * Math.sin(localT * 1.8) + punch * 0.025;
  const panX = 10 * Math.sin(localT * 0.9);
  const panY = 8 * Math.cos(localT * 1.1);
  return (
    <AbsoluteFill>
      <Background theme={theme} pal={pal} frame={frame} fps={fps} seed={seed} />
      <AbsoluteFill style={{ transform: `scale(${zoom}) translate(${panX}px, ${panY}px)` }}>
        <Badge scene={scene} total={total} pal={pal} theme={theme} local={localT} fps={fps} />
        <Visual ui={scene.ui} pal={pal} theme={theme} t={localT} fps={fps} stage={stage} chunks={scene.chunks} />
      </AbsoluteFill>
      {punch > 0 && (
        <AbsoluteFill style={{ pointerEvents: 'none', opacity: punch * 0.16, background: `linear-gradient(120deg, transparent 20%, ${pal.accent2} 50%, transparent 80%)`, transform: `translateX(${(1 - punch) * 60 - 30}px)` }} />
      )}
    </AbsoluteFill>
  );
};

const Ticker: React.FC<{ words: string[]; frame: number; pal: Palette }> = ({ words, frame, pal }) => {
  // Har shabd ek fixed-width cell mein, taaki loop bina jhatke ke ghoome.
  const CELL = 380;
  const unit = words.length * CELL;
  const x = -((frame * 4.4) % unit);
  const reps = Math.ceil(1080 / unit) + 2;
  const cells: React.ReactNode[] = [];
  for (let r = 0; r < reps; r++) {
    words.forEach((w, i) => cells.push(
      <div key={`${r}-${i}`} style={{ width: CELL, flex: 'none', textAlign: 'center' }}>
        {w}<span style={{ color: pal.accent2, margin: '0 0 0 34px' }}>{'\u2726'}</span>
      </div>
    ));
  }
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, bottom: 395, height: 62, overflow: 'hidden', background: pal.card, borderTop: `1.5px solid ${pal.line}`, borderBottom: `1.5px solid ${pal.line}` }}>
      <div style={{ position: 'absolute', top: 0, bottom: 0, left: 0, display: 'flex', alignItems: 'center', transform: `translateX(${x}px)`, fontFamily: SANS, fontWeight: 700, fontSize: 26, letterSpacing: 3, color: pal.fg }}>
        {cells}
      </div>
    </div>
  );
};

const Progress: React.FC<{ scenes: any[]; time: number; pal: Palette }> = ({ scenes, time, pal }) => (
  <div style={{ position: 'absolute', top: 214, left: 60, right: 60, display: 'flex', gap: 8 }}>
    {scenes.map((s, i) => {
      const pct = time >= s.end ? 100 : time <= s.start ? 0 : ((time - s.start) / (s.end - s.start)) * 100;
      return (
        <div key={s.id} style={{ flex: 1, height: 8, borderRadius: 4, background: pal.line, overflow: 'hidden' }}>
          <div style={{ width: `${pct}%`, height: '100%', background: pal.accent }} />
        </div>
      );
    })}
  </div>
);

export const IslamicReel: React.FC = () => {
  useFonts();
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const time = frame / fps;
  const theme = getTheme(T.theme);
  const scenes: any[] = T.scenes;
  const idx = Math.max(0, scenes.findIndex((s) => time >= s.start && time < s.end));
  const scene = scenes[idx];
  const prev = scenes[idx - 1];
  const localT = time - scene.start;
  const pal = palOf(theme, scene);

  const TR = 0.28; // transition seconds
  const p = prev ? interpolate(localT, [0, TR], [0, 1], { extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) }) : 1;
  let style: React.CSSProperties = {};
  if (p < 1) {
    switch (theme.transition) {
      case 'slide': style = { transform: `translateY(${(1 - p) * 100}%)` }; break;
      case 'zoom': style = { opacity: p, transform: `scale(${1.12 - 0.12 * p})` }; break;
      case 'blur': style = { opacity: p, filter: `blur(${(1 - p) * 26}px)` }; break;
      case 'wipe': style = { clipPath: `inset(0 ${(1 - p) * 100}% 0 0)` }; break;
    }
  }

  const dark = !scene.alt;
  return (
    <AbsoluteFill style={{ backgroundColor: pal.bg }}>
      {prev && p < 1 && (
        <SceneLayer scene={prev} total={scenes.length} theme={theme} frame={frame} fps={fps} localT={prev.end - prev.start} seed={T.seed} />
      )}
      <AbsoluteFill style={style}>
        <SceneLayer scene={scene} total={scenes.length} theme={theme} frame={frame} fps={fps} localT={localT} seed={T.seed} />
      </AbsoluteFill>

      <Progress scenes={scenes} time={time} pal={pal} />
      {scene.ui.type !== 'hook' && <Captions chunks={scene.chunks} time={time} fps={fps} pal={pal} theme={theme} dark={dark} />}
      <Ticker words={T.ticker} frame={frame} pal={pal} />

      {T.voice ? <Audio src={staticFile(T.voice)} /> : null}
      {T.music ? <Audio src={staticFile(T.music)} volume={T.musicVolume ?? 0.08} /> : null}
    </AbsoluteFill>
  );
};
