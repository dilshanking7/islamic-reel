import React, { useEffect, useMemo, useState } from 'react';
import {
  AbsoluteFill, Audio, Easing, continueRender, delayRender, interpolate, staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import timeline from './data/timeline.islamic.generated.json';
import { getTheme, Palette, TEMPLATE_IDS, Theme } from './islamic/themes';
import { Background } from './islamic/Background';
import { Visual, SANS } from './islamic/Visuals';
import { Captions } from './islamic/Captions';
import { ArtKind, artFor, topicThemeFor } from './islamic/TopicArt';

const T: any = timeline;
const PAGE_SEC = 2.0;
const TR = 0.14;

type Page = {
  key: string;
  start: number;
  end: number;
  themeId: string;
  alt: boolean;
  art: ArtKind;
  chapter: number;
  title: string;
  ui: any;
};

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

const palOf = (theme: Theme, alt: boolean): Palette => (alt ? theme.light : theme.dark);
const shortTag = (s: string, max = 3) => s.replace(/[.,!?:"'’]/g, '').split(/\s+/).filter(Boolean).slice(0, max).join(' ');

// Har beat (boli gayi line) ka apna topic, apna template, apna background-emblem aur apni caption.
// Beat ke andar ~2s par clean topic-focus page badalta hai, lekin topic/theme/art wahi rehta hai.
const buildPages = (scenes: any[], seed: number): Page[] => {
  const pages: Page[] = [];
  scenes.forEach((scene, si) => {
    const art = artFor(scene);
    const themeId = topicThemeFor(scene, si, seed, TEMPLATE_IDS);
    const alt = pages.length % 2 === 1;
    const ui = scene.ui;
    const dur = scene.end - scene.start;
    const n = Math.max(1, Math.round(dur / PAGE_SEC));
    const step = dur / n;
    for (let p = 0; p < n; p++) {
      let pageUi: any;
      if (p === 0) {
        if (ui.type === 'hook') pageUi = { type: 'topic', title: scene.title, sub: shortTag(scene.say, 3) };
        else if (ui.type === 'quote') pageUi = { type: 'topic', title: scene.title, sub: shortTag(ui.text || '', 3) };
        else pageUi = ui;
      } else {
        let sub = shortTag(scene.say.split(/[.,!?]/)[p] || scene.say, 3);
        if (ui.type === 'arabic') sub = ui.source || '';
        else if (ui.type === 'list' || ui.type === 'steps') sub = shortTag((ui.items || [])[(p - 1) % Math.max(1, (ui.items || []).length)] || '', 3);
        else if (ui.type === 'timeline') sub = (ui.items || [])[(p - 1) % Math.max(1, (ui.items || []).length)]?.[0] || '';
        pageUi = { type: 'topic', title: scene.title, sub };
      }
      pages.push({
        key: `${scene.id}-${p}`,
        start: scene.start + p * step,
        end: scene.start + (p + 1) * step,
        themeId,
        alt,
        art,
        chapter: scene.chapter,
        title: scene.title,
        ui: pageUi,
      });
    }
  });
  return pages;
};

const Badge: React.FC<{ page: Page; total: number; pal: Palette; local: number; fps: number }> = ({ page, total, pal, local, fps }) => {
  const p = Math.min(1, (local * fps) / 7);
  return (
    <div style={{ position: 'absolute', top: 262, left: 60, right: 60, display: 'flex', alignItems: 'center', justifyContent: 'space-between', opacity: p }}>
      <div style={{ display: 'inline-flex', alignItems: 'center', gap: 16, padding: '12px 26px 12px 12px', borderRadius: 999, background: pal.card, border: `1.5px solid ${pal.line}`, backdropFilter: 'blur(12px)' }}>
        <div style={{ width: 48, height: 48, borderRadius: 16, background: pal.accent, color: pal.bg, fontFamily: SANS, fontWeight: 800, fontSize: 28, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>{page.chapter}</div>
        <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 30, color: pal.fg, letterSpacing: 0.4 }}>{page.title}</div>
      </div>
      <div style={{ fontFamily: SANS, fontWeight: 700, fontSize: 26, color: pal.muted }}>{String(page.chapter).padStart(2, '0')} / {String(total).padStart(2, '0')}</div>
    </div>
  );
};

const PageLayer: React.FC<{ page: Page; total: number; frame: number; fps: number; localT: number; seed: number }> = ({ page, total, frame, fps, localT, seed }) => {
  const theme = getTheme(page.themeId);
  const pal = palOf(theme, page.alt);
  return (
    <AbsoluteFill>
      <Background theme={theme} pal={pal} frame={frame} fps={fps} seed={seed} art={page.art} />
      <Badge page={page} total={total} pal={pal} local={localT} fps={fps} />
      <Visual ui={page.ui} pal={pal} theme={theme} t={localT} fps={fps} art={page.art} />
    </AbsoluteFill>
  );
};

const Ticker: React.FC<{ words: string[]; frame: number; pal: Palette }> = ({ words, frame, pal }) => {
  const CELL = 380;
  const unit = words.length * CELL;
  const x = -((frame * 2.6) % unit);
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
    {scenes.map((s) => {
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
  const scenes: any[] = T.scenes;
  const pages = useMemo(() => buildPages(scenes, T.seed || 0), [scenes, T.seed]);
  const idx = Math.max(0, pages.findIndex((p) => time >= p.start && time < p.end));
  const page = pages[idx];
  const prev = pages[idx - 1];
  const localT = time - page.start;
  const theme = getTheme(page.themeId);
  const pal = palOf(theme, page.alt);

  const t = prev ? interpolate(localT, [0, TR], [0, 1], { extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) }) : 1;
  let style: React.CSSProperties = {};
  if (t < 1) {
    switch (theme.transition) {
      case 'slide': style = { transform: `translateY(${(1 - t) * 100}%)` }; break;
      case 'zoom': style = { opacity: t }; break;
      case 'blur': style = { opacity: t, filter: `blur(${(1 - t) * 12}px)` }; break;
      case 'wipe': style = { clipPath: `inset(0 ${(1 - t) * 100}% 0 0)` }; break;
    }
  }

  const scene = scenes[page.chapter - 1];
  const sceneChunks: any[] = scene?.chunks || [];
  return (
    <AbsoluteFill style={{ backgroundColor: pal.bg }}>
      {prev && t < 1 && <PageLayer page={prev} total={scenes.length} frame={frame} fps={fps} localT={prev.end - prev.start} seed={T.seed} />}
      <AbsoluteFill style={style}>
        <PageLayer page={page} total={scenes.length} frame={frame} fps={fps} localT={localT} seed={T.seed} />
      </AbsoluteFill>

      <Progress scenes={scenes} time={time} pal={pal} />
      <Captions key={scene?.id} chunks={sceneChunks} time={time} fps={fps} pal={pal} theme={theme} art={page.art} label={scene?.title || ''} />
      <Ticker words={T.ticker} frame={frame} pal={pal} />

      {T.voice ? <Audio src={staticFile(T.voice)} /> : null}
      {T.music ? <Audio src={staticFile(T.music)} volume={T.musicVolume ?? 0.08} /> : null}
    </AbsoluteFill>
  );
};
