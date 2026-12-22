import React, { useEffect, useMemo, useState } from 'react';
import {
  AbsoluteFill, Audio, Easing, continueRender, delayRender, interpolate, staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import timeline from './data/timeline.islamic.generated.json';
import { getTheme, Palette, TEMPLATE_IDS, Theme } from './islamic/themes';
import { Background } from './islamic/Background';
import { Visual, SANS } from './islamic/Visuals';
import { Captions } from './islamic/Captions';

const T: any = timeline;
const PAGE_SEC = 1.7;
const TR = 0.14;

type Page = {
  key: string;
  start: number;
  end: number;
  themeId: string;
  alt: boolean;
  chapter: number;
  title: string;
  ui: any;
  chunks: any[];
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

const phraseOf = (chunks: any[]): string => {
  const txt = chunks.map((c) => c.text).join(' ').trim();
  return txt.length > 90 ? txt.slice(0, 87).trimEnd() + '...' : txt;
};

const derivePageUi = (scene: any, p: number, chunks: any[]): any => {
  const ui = scene.ui;
  const quote = (text: string) => ({ type: 'quote', text, by: scene.title });
  if (ui.type === 'arabic') {
    if (p === 1) return quote(ui.meaning);
    if (p === 2) return quote(ui.translit);
    return quote(ui.source);
  }
  if (ui.type === 'monogram' && p === 1) return quote(ui.tag);
  if (ui.type === 'number') return quote(p === 1 ? (ui.sub || ui.label) : ui.label);
  if (ui.type === 'list' || ui.type === 'steps') {
    const items: string[] = ui.items || [];
    return quote(items[(p - 1) % Math.max(1, items.length)] || scene.title);
  }
  if (ui.type === 'timeline') {
    const items: [string, string][] = ui.items || [];
    const [a, b] = items[(p - 1) % Math.max(1, items.length)] || [scene.title, ''];
    return quote(`${a} — ${b}`);
  }
  return quote(phraseOf(chunks) || scene.title);
};

// Har ~1.7 second par naya clean page + naya template: turant-turant page/template badalta hai,
// lekin koi continuous hila-dula/rotation/zoom illusion nahi.
const buildPages = (scenes: any[], seed: number): Page[] => {
  const pages: Page[] = [];
  scenes.forEach((scene, si) => {
    const dur = scene.end - scene.start;
    const n = Math.max(1, Math.round(dur / PAGE_SEC));
    const step = dur / n;
    for (let p = 0; p < n; p++) {
      const start = scene.start + p * step;
      const end = scene.start + (p + 1) * step;
      const chunks = (scene.chunks || []).filter((c: any) => c.end > start && c.start < end);
      const gi = pages.length;
      pages.push({
        key: `${scene.id}-${p}`,
        start,
        end,
        themeId: TEMPLATE_IDS[(si * 2 + p + (seed % TEMPLATE_IDS.length)) % TEMPLATE_IDS.length],
        alt: gi % 2 === 1,
        chapter: scene.chapter,
        title: scene.title,
        ui: p === 0 ? scene.ui : derivePageUi(scene, p, chunks.length ? chunks : scene.chunks || []),
        chunks,
      });
    }
  });
  return pages;
};

const Badge: React.FC<{ page: Page; total: number; pal: Palette; theme: Theme; local: number; fps: number }> = ({ page, total, pal, local, fps }) => {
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
      <Background theme={theme} pal={pal} frame={frame} fps={fps} seed={seed} />
      <Badge page={page} total={total} pal={pal} theme={theme} local={localT} fps={fps} />
      <Visual ui={page.ui} pal={pal} theme={theme} t={localT} fps={fps} chunks={page.chunks} />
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

  const showCaptions = !['hook', 'quote', 'arabic'].includes(page.ui.type);
  const sceneChunks: any[] = scenes[page.chapter - 1]?.chunks || [];
  return (
    <AbsoluteFill style={{ backgroundColor: pal.bg }}>
      {prev && t < 1 && <PageLayer page={prev} total={scenes.length} frame={frame} fps={fps} localT={prev.end - prev.start} seed={T.seed} />}
      <AbsoluteFill style={style}>
        <PageLayer page={page} total={scenes.length} frame={frame} fps={fps} localT={localT} seed={T.seed} />
      </AbsoluteFill>

      <Progress scenes={scenes} time={time} pal={pal} />
      {showCaptions && <Captions key={page.key} chunks={sceneChunks} time={time} fps={fps} pal={pal} theme={theme} dark={!page.alt} />}
      <Ticker words={T.ticker} frame={frame} pal={pal} />

      {T.voice ? <Audio src={staticFile(T.voice)} /> : null}
      {T.music ? <Audio src={staticFile(T.music)} volume={T.musicVolume ?? 0.08} /> : null}
    </AbsoluteFill>
  );
};
