export const PALETTE = {
  bg: '#0a0c0e',
  paper: '#f4f1ea',
  orange: '#ff8c1a',
  muted: 'rgba(244,241,234,0.68)',
  line: 'rgba(244,241,234,0.22)',
  darkBar: 'rgba(5,8,10,0.88)',
} as const;

export const WIDTH = 1080;
export const HEIGHT = 1920;

/**
 * Safe-zone lintas platform (YouTube Shorts, IG Reels, TikTok) pada kanvas 1080x1920:
 * - Atas: hindari status bar / search bar (y >= 110)
 * - Kanan: hindari kolom tombol Like/Comment/Share (right >= 130 pada area tengah-bawah)
 * - Bawah: hindari caption/judul & nav bar platform (bottom >= 340)
 */
export const SAFE_ZONE = {
  top: 96,
  left: 48,
  right: 48,
  rightUiPadding: 136,
  bottomCaption: 355,
  bottomFactBar: 505,
} as const;

export const FONT_HEADLINE = '"Anton", "Arial Narrow", sans-serif';
export const FONT_BODY = '"Barlow Condensed", "Arial", sans-serif';
