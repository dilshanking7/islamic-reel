import React from 'react';

export type ArtKind = 'dua' | 'dargah' | 'taj' | 'minar' | 'gateway' | 'book' | 'music' | 'shield' | 'crescent' | 'lantern' | 'mosque' | 'cta' | 'science' | 'globe' | 'woman' | 'manuscript' | 'nature' | 'language' | 'medicine';

export const artFor = (scene: any): ArtKind => {
  const src = `${scene.title || ''} ${scene.ui?.type || ''} ${scene.ui?.name || ''} ${scene.ui?.tag || ''} ${scene.ui?.label || ''} ${scene.ui?.text || ''} ${scene.ui?.title || ''} ${scene.say || ''}`.toLowerCase();
  if (scene.ui?.type === 'cta') return 'cta';
  if (/microscope|medicine|doctor|hospital|surgery|anatomy|ibn sina|avicenna/.test(src)) return 'medicine';
  if (/astronomy|planet|star|observatory|al biruni|al-biruni|telescope|orbit|al-jazari|engineering|mechanical|automata|water clock|optics|camera obscura|ibn al-haytham|mathematics|algebra|algorithm|geometry/.test(src)) return 'science';
  if (/mathematics|algebra|algorithm|number|calculation|geometry|al khwarizmi/.test(src)) return 'science';
  if (/woman|women|female|fatima al fihri|female scholar|muslim woman/.test(src)) return 'woman';
  if (/manuscript|library|paper|book|translation|house of wisdom|bayt al hikma/.test(src)) return 'manuscript';
  if (/language|word|alphabet|linguistic|calligraphy|script|poetry/.test(src)) return 'language';
  if (/ocean|earth|nature|animal|plant|water|environment|climate|forest/.test(src)) return 'nature';
  if (/world|map|trade|travel|route|civilization|empire|country|continent/.test(src)) return 'globe';
  if (scene.ui?.type === 'arabic' || /dua|quran|ayat|rabbana|rabbi|hasbunallah|istighfar|tawbah/.test(src)) return 'dua';
  if (/taj|agra|mumtaz|shah jahan|marble|marmar/.test(src)) return 'taj';
  if (/qutb|minar|mehrauli|aibak|iltutmish/.test(src)) return 'minar';
  if (/fatehpur|buland|darwaza|akbar|panch mahal/.test(src)) return 'gateway';
  if (/amir khusrau|khusrau|qawwali|mausiki|sitar|tabla|sur/.test(src)) return 'music';
  if (/azad|ilm|shiksha|kitab|aalim|education|vidya/.test(src)) return 'book';
  if (/hasbunallah|tawakkul|bharosa|himmat|mushkil|pareshani/.test(src)) return 'shield';
  if (/khwaja|garib nawaz|makhdum|ashraf|nizamuddin|chishti|sufi|dargah|urs|ziyarat|salim/.test(src)) return 'dargah';
  if (/masjid|namaz|kaaba|ibadat|sunnat/.test(src)) return 'mosque';
  if (/seena|sukoon|dil|tang|raat|neend/.test(src)) return 'crescent';
  if (/seva|noor|roshni|diya/.test(src)) return 'lantern';
  return 'book';
};

export const topicThemeFor = (scene: any, si: number, seed: number, ids: string[]): string => {
  const art = artFor(scene);
  const base: Record<ArtKind, number> = {
    dua: 3, dargah: 0, taj: 2, minar: 4, gateway: 6, book: 1, music: 6,
    shield: 7, crescent: 1, lantern: 4, mosque: 0, cta: 5,
    science: 2, globe: 6, woman: 1, manuscript: 3, nature: 4, language: 5, medicine: 7,
  };
  const prev = si > 0 ? (base[artFor(scene)] + (si - 1) + (seed % ids.length)) % ids.length : -1;
  let idx = (base[art] + si + (seed % ids.length)) % ids.length;
  if (idx === prev) idx = (idx + 1) % ids.length;
  return ids[idx];
};

const S = (c: string, w = 4) => ({
  fill: 'none', stroke: c, strokeWidth: w, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const,
});

export const TopicArt: React.FC<{ kind: ArtKind; color: string; accent: string; size?: number }> = ({ kind, color, accent, size = 220 }) => {
  const c = color;
  const a = accent;
  return (
    <svg width={size} height={size} viewBox="0 0 240 240" aria-hidden="true">
      {kind === 'dua' && (
        <g {...S(c)}>
          <path d="M120 28 C78 42 52 78 52 120 C52 168 82 204 120 212 C158 204 188 168 188 120 C188 78 162 42 120 28 Z" {...S(c, 3.5)} />
          <path d="M120 54 L130 88 L166 88 L137 109 L148 143 L120 122 L92 143 L103 109 L74 88 L110 88 Z" {...S(a, 3)} />
          <path d="M120 160 C132 160 140 168 140 180 C140 192 130 200 120 206 C110 200 100 192 100 180 C100 168 108 160 120 160 Z" {...S(a, 3)} />
        </g>
      )}
      {kind === 'dargah' && (
        <g {...S(c, 3.5)}>
          <path d="M36 208 V116 Q120 32 204 116 V208 Z" />
          <path d="M62 208 V132 Q120 74 178 132 V208" {...S(a, 3)} />
          <path d="M104 208 V162 Q120 146 136 162 V208" {...S(a, 3)} />
          <path d="M120 44 V22 M112 30 L120 20 L128 30" {...S(a, 3)} />
          <path d="M90 208 V184 M150 208 V184" {...S(c, 2.5)} />
          <circle cx="120" cy="92" r="10" {...S(a, 2.5)} />
        </g>
      )}
      {kind === 'taj' && (
        <g {...S(c, 3.5)}>
          <path d="M44 186 H196 M52 186 V126 Q120 62 188 126 V186" />
          <path d="M96 186 V132 Q120 106 144 132 V186" {...S(a, 3)} />
          <path d="M120 72 V50 M112 58 L120 48 L128 58" {...S(a, 3)} />
          <path d="M46 126 V80 M194 126 V80 M46 80 L52 68 L58 80 M188 80 L194 68 L200 80" {...S(c, 2.5)} />
          <path d="M34 200 H206" {...S(a, 2.5)} />
        </g>
      )}
      {kind === 'minar' && (
        <g {...S(c, 3.5)}>
          <path d="M100 212 L108 52 L132 52 L140 212 Z" />
          <path d="M102 86 H138 M104 122 H136 M106 158 H134" {...S(a, 3)} />
          <path d="M104 52 Q120 30 136 52 Z" {...S(a, 3)} />
          <path d="M120 30 V18 M72 212 H168" {...S(c, 2.5)} />
        </g>
      )}
      {kind === 'gateway' && (
        <g {...S(c, 3.5)}>
          <path d="M36 210 V64 H204 V210 Z" />
          <path d="M74 210 V126 Q120 76 166 126 V210" {...S(a, 3)} />
          <path d="M94 210 V140 Q120 112 146 140 V210" {...S(c, 2.5)} />
          <path d="M48 64 L60 48 H180 L192 64" {...S(a, 3)} />
          <circle cx="120" cy="48" r="7" {...S(a, 2.5)} />
        </g>
      )}
      {kind === 'book' && (
        <g {...S(c, 3.5)}>
          <path d="M120 74 Q80 52 38 66 V184 Q80 170 120 192 Q160 170 202 184 V66 Q160 52 120 74 Z" />
          <path d="M120 74 V192" {...S(a, 3)} />
          <path d="M56 96 Q84 88 104 98 M56 124 Q84 116 104 126 M136 98 Q156 88 184 96 M136 126 Q156 116 184 124" {...S(a, 2.5)} />
          <path d="M120 42 V24 M110 32 L130 32" {...S(a, 3)} />
        </g>
      )}
      {kind === 'music' && (
        <g {...S(c, 3.5)}>
          <path d="M152 56 V156 Q152 172 138 172 Q124 172 124 156 Q124 140 138 140 Q144 140 152 144" />
          <path d="M152 56 L196 44 V142 Q196 158 182 158 Q168 158 168 142 Q168 126 182 126 Q188 126 196 130" {...S(a, 3)} />
          <circle cx="72" cy="176" r="30" {...S(a, 3)} />
          <circle cx="72" cy="176" r="12" {...S(c, 2.5)} />
          <path d="M40 80 Q60 64 80 80 Q100 96 120 80" {...S(c, 2.5)} />
        </g>
      )}
      {kind === 'shield' && (
        <g {...S(c, 3.5)}>
          <path d="M120 28 L188 56 V120 Q188 172 120 208 Q52 172 52 120 V56 Z" />
          <path d="M120 52 L166 72 V118 Q166 154 120 182 Q74 154 74 118 V72 Z" {...S(a, 2.5)} />
          <path d="M96 118 L112 134 L146 98" {...S(a, 4)} />
        </g>
      )}
      {kind === 'crescent' && (
        <g {...S(c, 3.5)}>
          <path d="M148 42 A82 82 0 1 0 148 198 A64 64 0 1 1 148 42 Z" />
          <path d="M176 76 L182 94 L200 100 L182 106 L176 124 L170 106 L152 100 L170 94 Z" {...S(a, 2.5)} />
          <circle cx="188" cy="158" r="6" {...S(a, 2.5)} />
        </g>
      )}
      {kind === 'lantern' && (
        <g {...S(c, 3.5)}>
          <path d="M120 24 V44 M96 44 H144" />
          <path d="M78 66 L162 66 L152 168 L88 168 Z" />
          <path d="M96 66 L100 168 M144 66 L140 168" {...S(a, 2.5)} />
          <path d="M88 168 H152 M104 184 H136 M120 168 V184" />
          <path d="M120 94 Q132 110 120 128 Q108 110 120 94 Z" {...S(a, 3)} />
        </g>
      )}
      {kind === 'mosque' && (
        <g {...S(c, 3.5)}>
          <path d="M32 206 V118 Q66 84 100 118 V206 M140 206 V118 Q174 84 208 118 V206" />
          <path d="M84 206 V90 Q120 44 156 90 V206" {...S(a, 3)} />
          <path d="M120 44 V22 M112 30 L120 20 L128 30" {...S(a, 3)} />
          <path d="M108 206 V164 Q120 152 132 164 V206" {...S(c, 2.5)} />
          <path d="M24 206 H216" {...S(a, 2.5)} />
        </g>
      )}
      {kind === 'cta' && (
        <g {...S(c, 3.5)}>
          <circle cx="120" cy="120" r="86" />
          <path d="M120 76 V156 M92 112 L120 84 L148 112" {...S(a, 3.5)} />
          <path d="M74 184 H166" {...S(a, 2.5)} />
        </g>
      )}
      {kind === 'science' && (
        <g {...S(c, 3.5)}>
          <ellipse cx="120" cy="120" rx="86" ry="34" transform="rotate(32 120 120)" />
          <ellipse cx="120" cy="120" rx="86" ry="34" transform="rotate(-32 120 120)" {...S(a, 3)} />
          <circle cx="120" cy="120" r="13" fill={a} stroke={a} />
          <circle cx="52" cy="78" r="8" fill={a} /><circle cx="190" cy="92" r="7" fill={a} />
        </g>
      )}
      {kind === 'globe' && (
        <g {...S(c, 3.5)}>
          <circle cx="120" cy="120" r="86" />
          <path d="M34 120 H206 M120 34 C76 72 76 168 120 206 M120 34 C164 72 164 168 120 206 M48 78 Q120 108 192 78 M48 162 Q120 132 192 162" {...S(a, 2.8)} />
        </g>
      )}
      {kind === 'woman' && (
        <g {...S(c, 3.5)}>
          <circle cx="120" cy="76" r="34" />
          <path d="M64 198 Q68 124 120 124 Q172 124 176 198 Z" />
          <path d="M86 76 Q86 24 120 24 Q154 24 154 76 M86 76 Q78 130 58 148 M154 76 Q162 130 182 148" {...S(a, 3)} />
          <path d="M92 178 H148" {...S(a, 3)} />
        </g>
      )}
      {kind === 'manuscript' && (
        <g {...S(c, 3.5)}>
          <path d="M120 70 Q76 46 34 64 V184 Q78 166 120 192 Q162 166 206 184 V64 Q164 46 120 70 Z" />
          <path d="M120 70 V192 M52 94 Q82 84 102 98 M52 122 Q82 112 102 126 M138 98 Q158 84 188 94 M138 126 Q158 112 188 122" {...S(a, 2.8)} />
          <path d="M76 42 H164 M88 30 H152" {...S(a, 3)} />
        </g>
      )}
      {kind === 'nature' && (
        <g {...S(c, 3.5)}>
          <path d="M120 204 V110 M120 150 Q64 152 54 90 Q112 86 120 150 M120 132 Q128 62 190 50 Q194 116 120 132" />
          <path d="M120 204 Q88 184 66 188 M120 204 Q152 184 174 188" {...S(a, 3)} />
          <circle cx="120" cy="42" r="16" {...S(a, 3)} />
        </g>
      )}
      {kind === 'language' && (
        <g {...S(c, 3.5)}>
          <path d="M34 54 Q34 38 52 38 H188 Q206 38 206 56 V150 Q206 168 188 168 H104 L64 202 V168 H52 Q34 168 34 150 Z" />
          <path d="M66 86 H174 M66 116 H150 M66 144 H130" {...S(a, 3.5)} />
        </g>
      )}
      {kind === 'medicine' && (
        <g {...S(c, 3.5)}>
          <path d="M82 42 V94 Q82 120 108 120 H132 Q158 120 158 94 V42" />
          <path d="M70 42 H94 M146 42 H170" {...S(a, 3.5)} />
          <path d="M120 120 V166 Q120 194 148 194 Q176 194 176 166 V152" />
          <circle cx="176" cy="138" r="12" {...S(a, 3)} />
          <path d="M110 74 H130 M120 64 V84" {...S(a, 3)} />
        </g>
      )}
    </svg>
  );
};
