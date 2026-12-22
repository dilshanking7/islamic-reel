// 8 templates. Har template = 2 palettes (dark + light), pattern, card style, caption style, transition.
// Naya template jodna ho to bas yahan ek entry add karo aur TEMPLATE_IDS mein naam daalo.

export type Palette = {
  bg: string;
  bg2: string;
  fg: string;
  muted: string;
  accent: string;
  accent2: string;
  card: string;
  line: string;
};

export type Theme = {
  id: string;
  name: string;
  dark: Palette;
  light: Palette;
  pattern: 'star' | 'lattice' | 'dots' | 'arches' | 'rings';
  cardStyle: 'glass' | 'solid' | 'outline';
  caption: 'blur' | 'pop' | 'box' | 'underline';
  transition: 'slide' | 'zoom' | 'blur' | 'wipe';
  radius: number;
};

const mk = (
  bg: string, bg2: string, fg: string, muted: string, accent: string, accent2: string, card: string, line: string
): Palette => ({ bg, bg2, fg, muted, accent, accent2, card, line });

export const THEMES: Theme[] = [
  {
    id: 'emerald-gold', name: 'Emerald Gold',
    dark: mk('#04201B', '#0B3D32', '#F4FBF7', '#9CC8BE', '#34D399', '#F5C451', 'rgba(255,255,255,0.07)', 'rgba(245,196,81,0.35)'),
    light: mk('#F3F8F4', '#DCEFE3', '#0F2A22', '#52705F', '#0F766E', '#B7791F', 'rgba(15,42,34,0.05)', 'rgba(15,118,110,0.35)'),
    pattern: 'star', cardStyle: 'glass', caption: 'blur', transition: 'slide', radius: 36,
  },
  {
    id: 'midnight-silver', name: 'Midnight Silver',
    dark: mk('#0A0E22', '#151C3F', '#F2F4FF', '#9AA3C7', '#7C8CFF', '#E2E8F0', 'rgba(255,255,255,0.06)', 'rgba(124,140,255,0.40)'),
    light: mk('#F2F4FA', '#DFE4F5', '#141A36', '#5A6389', '#3B4BD6', '#64748B', 'rgba(20,26,54,0.05)', 'rgba(59,75,214,0.35)'),
    pattern: 'rings', cardStyle: 'outline', caption: 'pop', transition: 'zoom', radius: 28,
  },
  {
    id: 'parchment-brown', name: 'Parchment Brown',
    dark: mk('#241810', '#3A2718', '#FBF1E3', '#C9AF93', '#E9B872', '#D9863D', 'rgba(255,240,220,0.07)', 'rgba(233,184,114,0.38)'),
    light: mk('#F7EBD9', '#EBD6B6', '#2B1E16', '#7A6658', '#B45309', '#0F766E', 'rgba(43,30,22,0.06)', 'rgba(180,83,9,0.35)'),
    pattern: 'lattice', cardStyle: 'solid', caption: 'underline', transition: 'wipe', radius: 22,
  },
  {
    id: 'maroon-gold', name: 'Maroon Gold',
    dark: mk('#2A0A12', '#4A1220', '#FFF3EC', '#D7A9AB', '#F2C35B', '#FF8A80', 'rgba(255,255,255,0.07)', 'rgba(242,195,91,0.40)'),
    light: mk('#FBF0EC', '#F2D9D2', '#3A0F1A', '#8A5560', '#9F1239', '#B7791F', 'rgba(58,15,26,0.05)', 'rgba(159,18,57,0.30)'),
    pattern: 'arches', cardStyle: 'glass', caption: 'box', transition: 'blur', radius: 40,
  },
  {
    id: 'teal-sand', name: 'Teal Sand',
    dark: mk('#06232A', '#0C3A44', '#EFFAFA', '#9CC7CC', '#2DD4BF', '#F2C879', 'rgba(255,255,255,0.07)', 'rgba(45,212,191,0.38)'),
    light: mk('#F6F0E4', '#E8DDC6', '#10303A', '#5C7378', '#0E7490', '#B45309', 'rgba(16,48,58,0.05)', 'rgba(14,116,144,0.32)'),
    pattern: 'dots', cardStyle: 'solid', caption: 'blur', transition: 'slide', radius: 32,
  },
  {
    id: 'noir-calligraphy', name: 'Noir Calligraphy',
    dark: mk('#050505', '#161616', '#FFFFFF', '#A3A3A3', '#FFFFFF', '#FBBF24', 'rgba(255,255,255,0.06)', 'rgba(255,255,255,0.30)'),
    light: mk('#F5F5F4', '#E7E5E4', '#0A0A0A', '#57534E', '#0A0A0A', '#B45309', 'rgba(10,10,10,0.05)', 'rgba(10,10,10,0.30)'),
    pattern: 'star', cardStyle: 'outline', caption: 'underline', transition: 'zoom', radius: 18,
  },
  {
    id: 'sunrise-navy', name: 'Sunrise Navy',
    dark: mk('#0B1530', '#1B2A5C', '#FFF7ED', '#B5BEDC', '#FDBA74', '#FB7185', 'rgba(255,255,255,0.07)', 'rgba(253,186,116,0.40)'),
    light: mk('#FFF4E8', '#FFE0C2', '#13224A', '#6B6F8E', '#C2410C', '#1D4ED8', 'rgba(19,34,74,0.05)', 'rgba(194,65,12,0.32)'),
    pattern: 'rings', cardStyle: 'glass', caption: 'pop', transition: 'wipe', radius: 44,
  },
  {
    id: 'sage-ivory', name: 'Sage Ivory',
    dark: mk('#12201A', '#1F3329', '#F4F7F2', '#A4B8AB', '#A7D7B0', '#E7C98B', 'rgba(255,255,255,0.07)', 'rgba(167,215,176,0.38)'),
    light: mk('#F7F5EC', '#E6EAD8', '#1B2D24', '#66786C', '#3F7D58', '#A16207', 'rgba(27,45,36,0.05)', 'rgba(63,125,88,0.32)'),
    pattern: 'arches', cardStyle: 'solid', caption: 'box', transition: 'blur', radius: 30,
  },
];

export const TEMPLATE_IDS = THEMES.map((t) => t.id);
export const getTheme = (id: string): Theme => THEMES.find((t) => t.id === id) || THEMES[0];
