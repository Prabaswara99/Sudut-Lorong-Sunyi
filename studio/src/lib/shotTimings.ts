import { CaptionPage, CaptionWord, SceneTiming, ShotConfig } from '../types';

export interface ShotSlice {
  shot: ShotConfig;
  from: number;
  duration: number;
}

const normWord = (w: string): string => w.toLowerCase().replace(/[^0-9a-zà-ÿ']/g, '');

function findPhraseStartMs(
  phrase: string,
  sceneWords: CaptionWord[],
): number | null {
  const target = phrase.split(/\s+/).map(normWord).filter(Boolean);
  if (target.length === 0 || sceneWords.length < target.length) return null;

  for (let i = 0; i <= sceneWords.length - target.length; i++) {
    let ok = true;
    for (let k = 0; k < target.length; k++) {
      if (normWord(sceneWords[i + k].text) !== target[k]) {
        ok = false;
        break;
      }
    }
    if (ok) return sceneWords[i].startMs;
  }
  return null;
}

/**
 * Hitung frame awal dan durasi tiap shot secara konsisten untuk SceneView dan event SFX.
 * Mendukung sinkronisasi exact ke ucapan lewat `shot.startPhrase` dengan fallback `durationRatio`.
 */
export function computeShotSlices(
  shots: ShotConfig[],
  sceneTiming: SceneTiming,
  renderDurationFrames: number,
  captions: CaptionPage[],
  fps: number,
): ShotSlice[] {
  if (shots.length === 0) return [];
  if (shots.length === 1) {
    return [{ shot: shots[0], from: 0, duration: Math.max(1, renderDurationFrames) }];
  }

  const nominalFrames = Math.max(
    shots.length * 15,
    Math.min(renderDurationFrames, Math.round(sceneTiming.durationSec * fps)),
  );
  const sceneStartMs = sceneTiming.startSec * 1000;
  const sceneEndMs = (sceneTiming.startSec + sceneTiming.durationSec) * 1000;

  const sceneWords = captions
    .flatMap((p) => p.words)
    .filter((w) => w.endMs >= sceneStartMs - 150 && w.startMs <= sceneEndMs - 200);

  const anchors = new Array<number | null>(shots.length).fill(null);
  anchors[0] = 0;

  let prevAnchor = 0;
  for (let i = 1; i < shots.length; i++) {
    const phrase = shots[i].startPhrase;
    if (!phrase) continue;
    const matchMs = findPhraseStartMs(phrase, sceneWords);
    if (matchMs === null) continue;
    // J-cut visual 120ms mendahului ucapan agar terasa responsif
    const rawFrame = Math.round(((matchMs - 120) / 1000 - sceneTiming.startSec) * fps);
    const minFrame = prevAnchor + 15;
    const maxFrame = nominalFrames - (shots.length - i) * 15;
    if (maxFrame >= minFrame) {
      const clamped = Math.max(minFrame, Math.min(maxFrame, rawFrame));
      anchors[i] = clamped;
      prevAnchor = clamped;
    }
  }

  const starts = new Array<number>(shots.length).fill(0);
  let segStartIdx = 0;
  while (segStartIdx < shots.length) {
    let segEndIdx = segStartIdx + 1;
    while (segEndIdx < shots.length && anchors[segEndIdx] === null) {
      segEndIdx++;
    }
    const segStartFrame = anchors[segStartIdx] ?? 0;
    const segEndFrame = segEndIdx < shots.length ? (anchors[segEndIdx] as number) : nominalFrames;
    const segTotalFrames = Math.max(1, segEndFrame - segStartFrame);
    const segShots = shots.slice(segStartIdx, segEndIdx);
    const segRatioSum = segShots.reduce((acc, s) => acc + (s.durationRatio ?? 1 / shots.length), 0) || 1;

    let cursor = segStartFrame;
    for (let k = 0; k < segShots.length; k++) {
      const idx = segStartIdx + k;
      starts[idx] = cursor;
      const ratio = (segShots[k].durationRatio ?? 1 / shots.length) / segRatioSum;
      const len =
        k === segShots.length - 1
          ? Math.max(1, segEndFrame - cursor)
          : Math.max(1, Math.round(segTotalFrames * ratio));
      cursor += len;
    }
    segStartIdx = segEndIdx;
  }

  return shots.map((shot, idx) => {
    const from = starts[idx];
    const nextStart = idx < shots.length - 1 ? starts[idx + 1] : renderDurationFrames;
    return {
      shot,
      from,
      duration: Math.max(1, nextStart - from),
    };
  });
}
