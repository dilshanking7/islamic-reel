import React, { useEffect, useMemo, useState } from 'react';
import { AbsoluteFill, Audio, Easing, continueRender, delayRender, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import timeline from './data/timeline.islamic.generated.json';
import { getTheme, TEMPLATE_IDS, Theme } from './islamic/themes';
import type { Palette } from './islamic/themes';
import { artFor, ArtKind, topicThemeFor } from './islamic/TopicArt';
import { RetroBackground } from './islamic/BackgroundRetro';
import { CaptionsRetro, StatusPill } from './islamic/CaptionsRetro';
import { JAKARTA, GOLD, EMERALD, INK } from './islamic/retro';
import { RetroScene } from './islamic/scenes';

const T: any = timeline;
const PAGE_SEC = 2.0;
const TR = 0.14;

type Page = {
  key: string;
  start: number;
  end: number;
  chapter: number;
  title: string;
  dark: boolean;
  kind: number;
  stamp?: string;
  ui: any;
};

const FONT_FILES: { family: string; file: string; weight: string; style?: string }[] = [
  { family: 'PoppinsLocal', file: 'fonts/poppins-latin-500-normal.woff2', weight: '500' },
  { family: 'PoppinsLocal', file: 'fonts/poppins-latin-600-normal.woff2', weight: '600' },
  { family: 'PoppinsLocal', file: 'fonts/poppins-latin-700-normal.woff2', weight: '700' },
  { family: 'PoppinsLocal', file: 'fonts/poppins-latin-800-normal.woff2', weight: '800' },
  { family: 'AmiriLocal', file: 'fonts/amiri-arabic-400-normal.woff2', weight: '400' },
  { family: 'AmiriLocal', file: 'fonts/amiri-arabic-700-normal.woff2', weight: '700' },
  { family: 'JakartaLocal', file: 'fonts/pjs-jakarta-latin-variable.woff2', weight: '400 800' },
  { family: 'InstrumentLocal', file: 'fonts/instrument-serif-latin-normal.woff2', weight: '400' },
  { family: 'InstrumentLocal', file: 'fonts/instrument-serif-latin-italic.woff2', weight: '400', style: 'italic' },
];

const useFonts = () => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(
      FONT_FILES.map(async ({ family, file, weight, style }) => {
        const f = new FontFace(family, `url(${staticFile(file)})`, { weight, style: style || 'normal' });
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

const stampFor = (type: string): string | undefined => {
  if (type === 'hook') return 'JAANTE HAIN?';
  if (type === 'arabic') return 'KHAS DUA';
  if (type === 'monogram') return 'TAARUF';
  if (type === 'cta') return 'FOLLOW KARO';
  return undefined;
};

// Layout kind per scene: ui.type ke hisaab se, lekin consecutive repeat kabhi nahi.
const baseKind = (type: string): number =>
  ({ hook: 0, monogram: 0, list: 1, steps: 1, quote: 2, arabic: 2, number: 3, timeline: 4, question: 5, cta: 5, topic: 0 } as Record<string, number>)[type] ?? 0;
const altKind = (type: string): number =>
  ({ hook: 2, monogram: 0, list: 4, steps: 1, quote: 2, arabic: 2, number: 3, timeline: 4, question: 5, cta: 0, topic: 2 } as Record<string, number>)[type] ?? 0;

// Har beat (boli gayi line) ka apna layout, apna stamp aur apna caption.
// Beat ke andar ~2s par clean topic-focus page badalta hai, lekin layout/kind wahi rehta hai.
const buildPages = (scenes: any[], seed: number): Page[] => {
  const pages: Page[] = [];
  let prevKind = -1;
  scenes.forEach((scene, si) => {
    const themeId = topicThemeFor(scene, si, seed, TEMPLATE_IDS);
    const dark = (T.canvasMode || "dark") === "dark" ? si % 2 === 0 : si % 2 !== 0;
    const ui = scene.ui;
    const layoutIds = ["HeroStampHook", "BentoUnlockGrid", "SpotlightRevealCard", "AnimatedCounterMetric", "SplitComparisonTimeline", "InteractiveCtaPrompt"];
    let kind = layoutIds.indexOf(scene.scene_type);
    if (kind < 0) kind = baseKind(ui.type);
    if (kind === prevKind && ui.type !== "arabic") kind = altKind(ui.type);
    prevKind = kind;
    const stamp = stampFor(ui.type);
    const dur = scene.end - scene.start;
    const n = Math.max(1, Math.round(dur / PAGE_SEC));
    const step = dur / n;
    for (let p = 0; p < n; p++) {
      let pageUi: any;
      if (p === 0) {
        if (ui.type === 'hook') pageUi = { type: 'topic', title: scene.title, sub: shortTag(scene.say, 3), text: ui.text };
        else if (ui.type === 'quote') pageUi = { type: 'topic', title: scene.title, sub: shortTag(ui.text || '', 3), text: ui.text, by: ui.by };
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
        chapter: scene.chapter,
        title: scene.title,
        dark,
        kind,
        stamp,
        ui: pageUi,
      });
    }
  });
  return pages;
};

const retroPal = (dark: boolean, paletteKey: string): Palette => {
  const palettes: Record<string, [string, string]> = {
    "emerald-gold": ["#34D399", "#F5C451"], "teal-sand": ["#2DD4BF", "#F2C879"],
    "sunrise-coral": ["#FB7185", "#FDBA74"], "violet-sand": ["#A78BFA", "#F5D0A9"],
    "rose-gold": ["#F472B6", "#E9B872"],
  };
  const [accent, accent2] = palettes[paletteKey] || palettes["emerald-gold"];
  return {
    bg: dark ? "#0B0B0F" : "#F5F5F7", bg2: dark ? "#111118" : "#FFFFFF",
    fg: dark ? "#F9FAFB" : "#111827", muted: dark ? "#9CA3AF" : "#4B5563",
    accent, accent2, card: dark ? "rgba(255,255,255,0.06)" : "#FFFFFF",
    line: dark ? "rgba(255,255,255,0.25)" : INK,
  };
};

const PageLayer: React.FC<{ page: Page; frame: number; fps: number; seed: number; localT: number; accentPalette: string }> = ({ page, frame, fps, seed, localT, accentPalette }) => {
  const art: ArtKind = artFor({ title: page.title, ui: page.ui, say: '' });
  return (
    <AbsoluteFill>
      <RetroBackground dark={page.dark} frame={frame} fps={fps} seed={seed} art={art} />
      <RetroScene kind={page.kind} ui={page.ui} pal={retroPal(page.dark, accentPalette)} theme={getTheme(T.theme || 'noir-calligraphy')} t={localT} fps={fps} dark={page.dark} stage={0} art={art} stamp={page.stamp} sceneIndex={page.chapter - 1} />
    </AbsoluteFill>
  );
};

const Ticker: React.FC<{ words: string[]; frame: number; dark: boolean }> = ({ words, frame, dark }) => {
  const CELL = 380;
  const unit = Math.max(1, words.length) * CELL;
  const x = -((frame * 2.6) % unit);
  const reps = Math.ceil(1080 / unit) + 2;
  const cells: React.ReactNode[] = [];
  for (let r = 0; r < reps; r++) {
    words.forEach((w, i) => cells.push(
      <div key={`${r}-${i}`} style={{ width: CELL, flex: 'none', textAlign: 'center' }}>
        {w}<span style={{ color: dark ? GOLD : INK, margin: '0 0 0 34px' }}>{'\u2726'}</span>
      </div>
    ));
  }
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, bottom: 395, height: 62, overflow: 'hidden', background: dark ? 'rgba(255,255,255,0.05)' : '#FFFFFF', borderTop: `2.5px solid ${dark ? 'rgba(255,255,255,0.25)' : INK}`, borderBottom: `2.5px solid ${dark ? 'rgba(255,255,255,0.25)' : INK}` }}>
      <div style={{ position: 'absolute', top: 0, bottom: 0, left: 0, display: 'flex', alignItems: 'center', transform: `translateX(${x}px)`, fontFamily: JAKARTA, fontWeight: 800, fontSize: 26, letterSpacing: 3, color: dark ? '#F9FAFB' : INK }}>
        {cells}
      </div>
    </div>
  );
};

const Progress: React.FC<{ scenes: any[]; time: number; dark: boolean }> = ({ scenes, time, dark }) => (
  <div style={{ position: 'absolute', top: 214, left: 60, right: 60, display: 'flex', gap: 8 }}>
    {scenes.map((s) => {
      const pct = time >= s.end ? 100 : time <= s.start ? 0 : ((time - s.start) / (s.end - s.start)) * 100;
      return (
        <div key={s.id} style={{ flex: 1, height: 8, borderRadius: 4, background: dark ? 'rgba(255,255,255,0.14)' : 'rgba(17,24,39,0.14)', overflow: 'hidden' }}>
          <div style={{ width: `${pct}%`, height: '100%', background: dark ? GOLD : INK }} />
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
  const theme = getTheme(T.theme || 'noir-calligraphy');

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
  const occasion = String(T.occasion || (T.ticker && T.ticker[0]) || 'Islamic Facts').slice(0, 16);
  return (
    <AbsoluteFill style={{ backgroundColor: page.dark ? '#0B0B0F' : '#F5F5F7' }}>
      {prev && t < 1 && <PageLayer page={prev} frame={frame} fps={fps} seed={T.seed} localT={prev.end - prev.start} accentPalette={T.accentPalette || "emerald-gold"} />}
      <AbsoluteFill style={style}>
        <PageLayer page={page} frame={frame} fps={fps} seed={T.seed} localT={localT} accentPalette={T.accentPalette || "emerald-gold"} />
      </AbsoluteFill>

      <Progress scenes={scenes} time={time} dark={page.dark} />
      <CaptionsRetro key={scene?.id} chunks={sceneChunks} time={time} fps={fps} dark={page.dark} label={scene?.title || ''} />
      <StatusPill index={page.chapter} total={scenes.length} occasion={occasion} dark={page.dark} t={localT} fps={fps} />
      <Ticker words={T.ticker || []} frame={frame} dark={page.dark} />

      {T.voice ? <Audio src={staticFile(T.voice)} /> : null}
      {T.music ? <Audio src={staticFile(T.music)} volume={T.musicVolume ?? 0.08} /> : null}
    </AbsoluteFill>
  );
};
