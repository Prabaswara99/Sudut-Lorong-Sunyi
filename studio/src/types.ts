export type LabelType = 'FAKTA' | 'FAKTA × LEGENDA' | 'LEGENDA' | 'KISAH KIRIMAN';
export type EpisodeFormat = 'standard' | 'uji_legenda' | 'malam_demi_malam';
export type ClosingMode = 'poll' | 'request' | 'kiriman';
export type MoodType = 'misteri' | 'arsip' | 'klimaks' | 'natural';

export type HeadlineLine = {
  text: string;
  accent?: boolean;
  size?: number;
};

export type KenBurnsConfig = {
  fromScale: number;
  toScale: number;
  panX?: number;
  panY?: number;
  rotateDeg?: number;
};

export type FactItem = {
  value: string;
  label: string;
};

export type InsetConfig = {
  photo: string;
  caption: string;
};

export type CreditInfo = {
  label: string;
  license: string;
  sourceType?: 'commons' | 'news_archive' | 'illustration';
};

export type MapGeoConfig = {
  centerLat: number;
  centerLon: number;
  zoom: number;
  style?: 'satellite' | 'dark';
};

export type MapRoutePoint = {
  label: string;
  lat?: number;
  lon?: number;
  xPct?: number;
  yPct?: number;
  labelPos?: 'top' | 'bottom' | 'left' | 'right';
};

export type MapRadarConfig = {
  title: string;
  coords: string;
  elevation?: string;
  image?: string;
  bgPhoto?: string;
  geo?: MapGeoConfig;
  route?: MapRoutePoint[];
  routeMode?: 'trail' | 'flight' | 'point';
  revealPhoto?: string;
  revealCaption?: string;
  revealSubline?: string;
  revealCredit?: CreditInfo;
  pins?: Array<{ label: string; xPct: number; yPct: number; primary?: boolean; lat?: number; lon?: number }>;
};

export type EvidenceCardConfig = {
  docId: string;
  agency: string;
  date: string;
  headline: string;
  summary: string;
  highlight?: string;
  photo?: string;
};

export type QuoteCardConfig = {
  sourceLabel: string;
  quote: string;
  attribution?: string;
  photo?: string;
};

export type ShotConfig = {
  id?: string;
  type: 'photo' | 'video' | 'map_radar' | 'evidence_card' | 'quote_card';
  durationRatio?: number;
  startPhrase?: string;
  frameStyle?: 'cover' | 'archival';
  photo?: string;
  photoPos?: string;
  video?: string;
  videoStartFrom?: number;
  videoMuted?: boolean;
  videoPlaybackRate?: number;
  mood?: MoodType;
  kenBurns?: KenBurnsConfig;
  headline?: HeadlineLine[];
  subline?: string;
  credit?: CreditInfo;
  factBar?: FactItem;
  microShake?: boolean;
  transition?: 'cut_flash' | 'zoom_punch' | 'hard_cut' | 'dissolve';
  map?: MapRadarConfig;
  evidence?: EvidenceCardConfig;
  quote?: QuoteCardConfig;
};

export type SceneConfig = {
  id: string;
  type: 'hook' | 'context' | 'beat' | 'climax' | 'close';
  photo: string;
  photoPos?: string;
  mood?: MoodType;
  kenBurns?: KenBurnsConfig;
  shots?: ShotConfig[];
  badge?: string;
  headline?: HeadlineLine[];
  subline?: string;
  credit?: CreditInfo;
  factBar?: FactItem;
  inset?: InsetConfig;
  flicker?: boolean;
  blackoutBefore?: boolean;
  gapAfter?: number;
  voStyle?: string;
  narration: string;
  ttsText?: string;
};

export type ClosingConfig = {
  mode: ClosingMode;
  question: string;
  questionAccent: string;
  options: string[];
  ctaText: string;
};

export type CaptionWord = {
  text: string;
  startMs: number;
  endMs: number;
  approx?: boolean;
};

export type CaptionPage = {
  startMs: number;
  endMs: number;
  text: string;
  words: CaptionWord[];
};

export type SceneTiming = {
  id: string;
  startSec: number;
  durationSec: number;
  voDurationSec: number;
};

export type EpisodeTimings = {
  fps: number;
  totalSec: number;
  scenes: SceneTiming[];
};

export type EpisodeProps = {
  id: string;
  title: string;
  format: EpisodeFormat;
  label: LabelType;
  maxDurationSec: number;
  audio: {
    voice: string;
    model: string;
    finalAudioPath: string;
    enableSfx?: boolean;
  };
  sources: string[];
  scenes: SceneConfig[];
  closing: ClosingConfig;
  timings: EpisodeTimings;
  captions: CaptionPage[];
};
