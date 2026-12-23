import React from 'react';
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { ClosingPoll } from '../components/ClosingPoll';
import { GlobalFilmOverlay } from '../components/HorrorLayers';
import { KaraokeCaptions } from '../components/KaraokeCaptions';
import { SceneView } from '../components/SceneView';
import { computeShotSlices } from '../lib/shotTimings';
import { PALETTE } from '../lib/theme';
import { EpisodeProps } from '../types';

export const SudutLorongSunyi: React.FC<EpisodeProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const progressPct = Math.min(100, Math.max(0, (frame / Math.max(1, durationInFrames - 1)) * 100));
  const sfxEnabled = props.audio.enableSfx !== false;

  // Kumpulkan event SFX otomatis dari timings & struktur shots
  const sfxEvents: Array<{ key: string; fromFrame: number; file: string; volume: number }> = [];
  if (sfxEnabled) {
    sfxEvents.push({ key: 'hook-drop', fromFrame: 0, file: 'shared/audio/sfx_hook_drop.wav', volume: 0.65 });

    props.scenes.forEach((scene, idx) => {
      const timing = props.timings.scenes.find((t) => t.id === scene.id);
      if (!timing) return;
      const sceneStart = Math.round(timing.startSec * fps);
      const sceneDur = Math.round(timing.durationSec * fps);

      // Cut pulse pada transisi antar shot internal (sinkron dengan SceneView)
      if (scene.shots && scene.shots.length > 1) {
        const slices = computeShotSlices(scene.shots, timing, sceneDur, props.captions, fps);
        slices.forEach((slice, sIdx) => {
          if (sIdx > 0) {
            sfxEvents.push({
              key: `cut-${scene.id}-${sIdx}`,
              fromFrame: sceneStart + slice.from,
              file:
                slice.shot.type === 'evidence_card' || slice.shot.type === 'map_radar'
                  ? 'shared/audio/sfx_tick_fact.wav'
                  : 'shared/audio/sfx_cut_pulse.wav',
              volume: slice.shot.type === 'evidence_card' || slice.shot.type === 'map_radar' ? 0.22 : 0.18,
            });
          }
          if (slice.shot.type === 'map_radar') {
            sfxEvents.push({
              key: `map-lock-${scene.id}-${sIdx}`,
              fromFrame: sceneStart + slice.from + Math.round(slice.duration * 0.52),
              file: 'shared/audio/sfx_tick_fact.wav',
              volume: 0.24,
            });
            if (slice.shot.map?.revealPhoto) {
              sfxEvents.push({
                key: `map-reveal-${scene.id}-${sIdx}`,
                fromFrame: sceneStart + slice.from + Math.round(slice.duration * 0.58),
                file: 'shared/audio/sfx_cut_pulse.wav',
                volume: 0.18,
              });
            }
          }
          if (slice.shot.factBar) {
            sfxEvents.push({
              key: `fact-${scene.id}-${sIdx}`,
              fromFrame: sceneStart + slice.from + Math.round(0.45 * fps),
              file: 'shared/audio/sfx_tick_fact.wav',
              volume: 0.22,
            });
          }
        });
      }

      if (scene.factBar && !(scene.shots || []).some((s) => Boolean(s.factBar))) {
        sfxEvents.push({
          key: `fact-${scene.id}`,
          fromFrame: sceneStart + Math.round(0.45 * fps),
          file: 'shared/audio/sfx_tick_fact.wav',
          volume: 0.22,
        });
      }

      if (scene.type === 'climax') {
        if (sceneStart > Math.round(1.1 * fps)) {
          sfxEvents.push({
            key: `riser-${scene.id}`,
            fromFrame: sceneStart - Math.round(1.1 * fps),
            file: 'shared/audio/sfx_riser_climax.wav',
            volume: 0.52,
          });
        }
        const stampFrame = sceneStart + Math.max(Math.round(fps * 1.5), sceneDur - Math.round(fps * 2.1));
        sfxEvents.push({
          key: `stamp-${scene.id}`,
          fromFrame: stampFrame,
          file: 'shared/audio/sfx_stamp_thud.wav',
          volume: 0.5,
        });
      }

      if (idx > 0 && scene.type !== 'climax') {
        sfxEvents.push({
          key: `scene-${scene.id}`,
          fromFrame: sceneStart,
          file: 'shared/audio/sfx_cut_pulse.wav',
          volume: 0.2,
        });
      }
    });
  }

  return (
    <AbsoluteFill style={{ backgroundColor: PALETTE.bg }}>
      {props.audio.finalAudioPath && (
        <Audio src={staticFile(props.audio.finalAudioPath)} />
      )}

      {sfxEvents.map((ev) => (
        <Sequence key={ev.key} from={Math.max(0, ev.fromFrame)} durationInFrames={Math.round(fps * 2)}>
          <Audio src={staticFile(ev.file)} volume={ev.volume} />
        </Sequence>
      ))}

      {props.scenes.map((scene, idx) => {
        const timing = props.timings.scenes.find((t) => t.id === scene.id);
        if (!timing) return null;

        const startFrame = Math.round(timing.startSec * fps);
        const overlapFrames = idx < props.scenes.length - 1 ? Math.round(0.35 * fps) : 0;
        const durationInFrames = Math.max(1, Math.round(timing.durationSec * fps) + overlapFrames);

        return (
          <Sequence key={scene.id} from={startFrame} durationInFrames={durationInFrames}>
            {scene.type === 'close' ? (
              <ClosingPoll photo={scene.photo} label={props.label} closing={props.closing} />
            ) : (
              <SceneView
                scene={scene}
                label={props.label}
                sceneIndex={idx}
                isFirst={idx === 0}
                episodeId={props.id}
                sceneTiming={timing}
                captions={props.captions}
              />
            )}
          </Sequence>
        );
      })}

      <GlobalFilmOverlay />
      <KaraokeCaptions pages={props.captions} />

      {/* Progress bar mikro untuk retensi penonton Shorts */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          height: 4,
          width: `${progressPct}%`,
          backgroundColor: PALETTE.orange,
          boxShadow: '0 0 10px rgba(255,140,26,0.55)',
          zIndex: 45,
          pointerEvents: 'none',
        }}
      />
    </AbsoluteFill>
  );
};
