import React from 'react';
import {
  AbsoluteFill,
  Easing,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { computeShotSlices } from '../lib/shotTimings';
import { FONT_BODY, FONT_HEADLINE, PALETTE, SAFE_ZONE } from '../lib/theme';
import {
  CaptionPage,
  CreditInfo,
  HeadlineLine,
  LabelType,
  MoodType,
  SceneConfig,
  SceneTiming,
  ShotConfig,
} from '../types';
import { EvidenceCard } from './EvidenceCard';
import { FactBar } from './FactBar';
import { HorrorLayers } from './HorrorLayers';
import { MapRadar } from './MapRadar';
import { QuoteCard } from './QuoteCard';
import { TopBar } from './TopBar';

interface SceneViewProps {
  scene: SceneConfig;
  label: LabelType;
  sceneIndex: number;
  isFirst: boolean;
  episodeId: string;
  sceneTiming: SceneTiming;
  captions: CaptionPage[];
}

const getMoodFilter = (mood: MoodType): string => {
  if (mood === 'arsip') {
    return 'grayscale(0.62) sepia(0.20) contrast(1.16) brightness(0.66)';
  }
  if (mood === 'klimaks') {
    return 'grayscale(0.28) contrast(1.18) brightness(0.66)';
  }
  if (mood === 'natural') {
    return 'saturate(0.88) contrast(1.14) brightness(0.76)';
  }
  // 'misteri' default: tetap terbaca jelas namun berkarakter dingin & kontras
  return 'grayscale(0.45) contrast(1.14) brightness(0.68)';
};

const PhotoShot: React.FC<{
  photo: string;
  photoPos?: string;
  kenBurns?: ShotConfig['kenBurns'];
  mood: MoodType;
  frameStyle?: ShotConfig['frameStyle'];
  microShake?: boolean;
  transition?: ShotConfig['transition'];
}> = ({ photo, photoPos, kenBurns, mood, frameStyle = 'cover', microShake, transition }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const sec = frame / fps;

  const kb = kenBurns ?? (frameStyle === 'archival'
    ? { fromScale: 1.0, toScale: 1.06, panX: 0, panY: 0 }
    : { fromScale: 1.03, toScale: 1.18, panX: 0, panY: -8 });
  const scale = interpolate(frame, [0, durationInFrames], [kb.fromScale, kb.toScale], {
    easing: Easing.out(Easing.quad),
  });
  const panX = interpolate(frame, [0, durationInFrames], [0, kb.panX ?? 0]);
  const panY = interpolate(frame, [0, durationInFrames], [0, kb.panY ?? 0]);
  const rot = kb.rotateDeg ? interpolate(frame, [0, durationInFrames], [0, kb.rotateDeg]) : 0;

  // Organic handheld breathing drift halus
  const driftX = Math.sin(sec * 0.9) * 2.5;
  const driftY = Math.cos(sec * 0.7) * 2.0;

  let shakeX = 0;
  let shakeY = 0;
  if (microShake && frame < 14) {
    shakeX = Math.sin(frame * 2.4) * (14 - frame) * 0.7;
    shakeY = Math.cos(frame * 3.1) * (14 - frame) * 0.5;
  }

  const punchScale =
    transition === 'zoom_punch'
      ? interpolate(frame, [0, 8], [1.12, 1.0], { extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) })
      : 1;
  const flashOpacity =
    transition === 'cut_flash'
      ? interpolate(frame, [0, 2, 7], [0.62, 0.25, 0], { extrapolateRight: 'clamp' })
      : transition === 'zoom_punch'
        ? interpolate(frame, [0, 5], [0.22, 0], { extrapolateRight: 'clamp' })
        : 0;

  return (
    <AbsoluteFill style={{ overflow: 'hidden' }}>
      {frameStyle === 'archival' ? (
        <>
          <Img
            src={staticFile(`episode/${photo}`)}
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              filter: 'blur(24px) brightness(0.32)',
              transform: 'scale(1.15)',
            }}
          />
          <div
            style={{
              position: 'absolute',
              left: SAFE_ZONE.left,
              right: SAFE_ZONE.right,
              top: 560,
              height: 680,
              backgroundColor: '#0c0f12',
              border: '2px solid rgba(244,241,234,0.28)',
              borderTop: `4px solid ${PALETTE.orange}`,
              boxShadow: '0 24px 64px rgba(0,0,0,0.85)',
              overflow: 'hidden',
              zIndex: 6,
            }}
          >
            <Img
              src={staticFile(`episode/${photo}`)}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'contain',
                filter: getMoodFilter(mood),
                transform: `scale(${scale * punchScale}) translate3d(${shakeX}px, ${shakeY}px, 0)`,
              }}
            />
          </div>
        </>
      ) : (
        <Img
          src={staticFile(`episode/${photo}`)}
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            objectPosition: photoPos ?? '50% 45%',
            filter: getMoodFilter(mood),
            transform: `scale(${scale * punchScale}) translate3d(${panX + driftX + shakeX}px, ${panY + driftY + shakeY}px, 0) rotate(${rot}deg)`,
          }}
        />
      )}
      {flashOpacity > 0 && (
        <AbsoluteFill style={{ backgroundColor: '#000', opacity: flashOpacity, pointerEvents: 'none' }} />
      )}
    </AbsoluteFill>
  );
};

const VideoShot: React.FC<{
  video: string;
  startFrom?: number;
  muted?: boolean;
  playbackRate?: number;
  mood: MoodType;
  transition?: ShotConfig['transition'];
}> = ({ video, startFrom = 0, muted = true, playbackRate = 1, mood, transition }) => {
  const frame = useCurrentFrame();
  const punchScale =
    transition === 'zoom_punch'
      ? interpolate(frame, [0, 8], [1.12, 1.0], { extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) })
      : 1;
  const flashOpacity =
    transition === 'cut_flash'
      ? interpolate(frame, [0, 2, 7], [0.62, 0.25, 0], { extrapolateRight: 'clamp' })
      : transition === 'zoom_punch'
        ? interpolate(frame, [0, 5], [0.22, 0], { extrapolateRight: 'clamp' })
        : 0;

  return (
    <AbsoluteFill style={{ overflow: 'hidden' }}>
      <OffthreadVideo
        src={staticFile(`episode/${video}`)}
        startFrom={startFrom}
        muted={muted}
        playbackRate={playbackRate}
        style={{
          position: 'absolute',
          inset: 0,
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          filter: getMoodFilter(mood),
          transform: `scale(${punchScale})`,
        }}
      />
      {flashOpacity > 0 && (
        <AbsoluteFill style={{ backgroundColor: '#000', opacity: flashOpacity, pointerEvents: 'none' }} />
      )}
    </AbsoluteFill>
  );
};

const HeadlineOverlay: React.FC<{
  lines: HeadlineLine[];
  subline?: string;
  sceneType: SceneConfig['type'];
  glitchX: number;
  chromaticSplit: boolean;
  compactTop?: boolean;
}> = ({ lines, subline, sceneType, glitchX, chromaticSplit, compactTop = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isClimax = sceneType === 'climax';
  const subFade = spring({ frame: frame - Math.round(0.45 * fps), fps, config: { damping: 20, stiffness: 130 } });

  return (
    <div
      style={{
        position: 'absolute',
        left: SAFE_ZONE.left,
        right: SAFE_ZONE.right,
        top: sceneType === 'hook' ? 530 : isClimax ? (compactTop ? 285 : 390) : 262,
        zIndex: 17,
        padding: '12px 16px 16px',
        background: 'linear-gradient(180deg, rgba(6,8,10,0.58) 0%, rgba(6,8,10,0.32) 72%, rgba(6,8,10,0) 100%)',
        textAlign: isClimax ? 'center' : 'left',
        transform: `translate3d(${glitchX}px, 0, 0)`,
      }}
    >
      {lines.map((line, i) => {
        const lineProg = spring({
          frame: frame - Math.round((0.08 + i * 0.16) * fps),
          fps,
          config: { damping: 18, stiffness: 165 },
        });
        const splitShadow = chromaticSplit
          ? '6px 0 0 rgba(255,60,20,0.65), -6px 0 0 rgba(40,210,220,0.45), 0 4px 26px rgba(0,0,0,0.95)'
          : line.accent
            ? '5px 0 0 rgba(255,140,26,0.32), -3px 0 14px rgba(0,0,0,0.85), 0 4px 22px rgba(0,0,0,0.9)'
            : '0 4px 26px rgba(0,0,0,0.95), 0 2px 6px rgba(0,0,0,0.9)';

        return (
          <span
            key={i}
            style={{
              display: 'block',
              fontFamily: FONT_HEADLINE,
              textTransform: 'uppercase',
              lineHeight: 0.99,
              fontSize: line.size ?? 92,
              color: line.accent ? PALETTE.orange : PALETTE.paper,
              opacity: lineProg,
              transform: `translate3d(0, ${interpolate(lineProg, [0, 1], [34, 0])}px, 0)`,
              textShadow: splitShadow,
            }}
          >
            {line.text}
          </span>
        );
      })}

      {sceneType === 'hook' && (
        <div
          style={{
            width: 120,
            height: 8,
            backgroundColor: PALETTE.orange,
            marginTop: 20,
            transformOrigin: 'left center',
            transform: `scaleX(${interpolate(
              spring({ frame: frame - Math.round(0.35 * fps), fps, config: { damping: 20 } }),
              [0, 1],
              [0, 1],
            )})`,
          }}
        />
      )}

      {subline && (
        <div
          style={{
            marginTop: 20,
            fontFamily: FONT_BODY,
            fontWeight: 600,
            fontSize: 38,
            lineHeight: 1.18,
            color: PALETTE.paper,
            textShadow: '0 2px 16px rgba(0,0,0,0.92)',
            whiteSpace: 'pre-line',
            opacity: subFade,
            transform: `translate3d(0, ${interpolate(subFade, [0, 1], [20, 0])}px, 0)`,
          }}
        >
          {subline}
        </div>
      )}
    </div>
  );
};

const CreditBox: React.FC<{ credit: CreditInfo; hasFactBar: boolean }> = ({ credit, hasFactBar }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const fade = spring({ frame: frame - 6, fps, config: { damping: 20, stiffness: 130 } });

  return (
    <div
      style={{
        position: 'absolute',
        left: SAFE_ZONE.left,
        bottom: hasFactBar ? 685 : SAFE_ZONE.bottomFactBar,
        maxWidth: 560,
        zIndex: 18,
        borderLeft: `4px solid ${credit.sourceType === 'news_archive' ? PALETTE.orange : 'rgba(244,241,234,0.85)'}`,
        borderTop: '1px solid rgba(244,241,234,0.22)',
        borderRight: '1px solid rgba(244,241,234,0.22)',
        borderBottom: '1px solid rgba(244,241,234,0.22)',
        backgroundColor: 'rgba(5,8,10,0.74)',
        padding: '10px 16px',
        color: PALETTE.paper,
        opacity: fade,
      }}
    >
      <div style={{ fontFamily: FONT_BODY, fontWeight: 700, fontSize: 24, letterSpacing: 1.4 }}>
        {credit.label}
      </div>
      <div
        style={{
          fontFamily: FONT_BODY,
          fontWeight: 500,
          fontSize: 19,
          letterSpacing: 1.4,
          color: PALETTE.muted,
          marginTop: 2,
        }}
      >
        {credit.license}
      </div>
    </div>
  );
};

export const SceneView: React.FC<SceneViewProps> = ({
  scene,
  label,
  sceneIndex,
  isFirst,
  episodeId,
  sceneTiming,
  captions,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const fadeIn = isFirst
    ? 1
    : interpolate(frame, [0, Math.round(0.32 * fps)], [0, 1], { extrapolateRight: 'clamp' });
  const fadeOut = interpolate(
    frame,
    [Math.max(0, durationInFrames - Math.round(0.32 * fps)), durationInFrames],
    [1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' },
  );
  const sceneOpacity = Math.min(fadeIn, fadeOut);

  const shots: ShotConfig[] =
    scene.shots && scene.shots.length > 0
      ? scene.shots
      : [
          {
            type: 'photo',
            durationRatio: 1,
            photo: scene.photo,
            photoPos: scene.photoPos,
            mood: scene.mood,
            kenBurns: scene.kenBurns,
            credit: scene.credit,
          },
        ];

  const hasPerShotHeadlines = shots.some((s) => Boolean(s.headline && s.headline.length > 0));
  const hasPerShotFactBar = shots.some((s) => Boolean(s.factBar));
  const shotSlices = computeShotSlices(shots, sceneTiming, durationInFrames, captions, fps);

  const badgeSlide = spring({ frame: frame - 4, fps, config: { damping: 18, stiffness: 155 } });
  const insetSlide = spring({ frame: frame - Math.round(0.95 * fps), fps, config: { damping: 18, stiffness: 130 } });

  const isClimax = scene.type === 'climax';
  const sec = frame / fps;
  let blackoutOpacity = 0;
  if (isClimax && scene.blackoutBefore) {
    if (sec < 0.14) blackoutOpacity = 0.94;
    else if (sec < 0.28) blackoutOpacity = interpolate(sec, [0.14, 0.28], [0.94, 0]);
  }

  let glitchX = 0;
  let chromaticSplit = false;
  if (isClimax) {
    if (sec > 0.95 && sec < 0.99) {
      glitchX = -11;
      chromaticSplit = true;
    } else if (sec >= 0.99 && sec < 1.03) {
      glitchX = 9;
      chromaticSplit = true;
    } else if (sec >= 1.03 && sec < 1.07) {
      glitchX = -4;
    }
  }

  const stampFrame = Math.max(Math.round(fps * 1.4), durationInFrames - Math.round(fps * 2.1));
  const stampProg = isClimax
    ? spring({ frame: frame - stampFrame, fps, config: { damping: 14, stiffness: 205 } })
    : 0;
  const stampScale = interpolate(stampProg, [0, 1], [1.95, 1]);
  const stampRot = interpolate(stampProg, [0, 1], [-22, -8]);
  const defaultMood: MoodType = isClimax ? 'klimaks' : scene.mood ?? 'misteri';

  return (
    <AbsoluteFill style={{ opacity: sceneOpacity, backgroundColor: PALETTE.bg, overflow: 'hidden' }}>
      {shotSlices.map(({ shot, from, duration }, sIdx) => {
        const showShotHeadline = shot.headline && shot.headline.length > 0;
        const shotFactBar = shot.factBar ?? (!hasPerShotFactBar && shot.type !== 'map_radar' ? scene.factBar : undefined);
        return (
          <Sequence key={sIdx} from={from} durationInFrames={duration} layout="none">
            {shot.type === 'map_radar' && shot.map ? (
              <MapRadar config={shot.map} />
            ) : shot.type === 'evidence_card' && shot.evidence ? (
              <EvidenceCard config={shot.evidence} />
            ) : shot.type === 'quote_card' && shot.quote ? (
              <QuoteCard config={shot.quote} />
            ) : shot.type === 'video' && shot.video ? (
              <VideoShot
                video={shot.video}
                startFrom={shot.videoStartFrom}
                muted={shot.videoMuted}
                playbackRate={shot.videoPlaybackRate}
                mood={shot.mood || defaultMood}
                transition={shot.transition}
              />
            ) : (
              <PhotoShot
                photo={shot.photo || scene.photo}
                photoPos={shot.photoPos || scene.photoPos}
                kenBurns={shot.kenBurns || scene.kenBurns}
                mood={shot.mood || defaultMood}
                frameStyle={shot.frameStyle}
                microShake={shot.microShake}
                transition={shot.transition}
              />
            )}

            {showShotHeadline && (
              <HeadlineOverlay
                lines={shot.headline!}
                subline={shot.subline}
                sceneType={scene.type}
                glitchX={glitchX}
                chromaticSplit={chromaticSplit}
                compactTop={shot.frameStyle === 'archival'}
              />
            )}

            {shotFactBar && <FactBar item={shotFactBar} delaySec={0.45} />}

            {shot.credit && <CreditBox credit={shot.credit} hasFactBar={Boolean(shotFactBar)} />}
          </Sequence>
        );
      })}

      <HorrorLayers
        flicker={scene.flicker}
        doorGlow={isClimax}
        mistDirection={sceneIndex % 2 === 0 ? 1 : -1}
        caseTag={`ARSIP // ${episodeId.toUpperCase()}`}
      />

      <TopBar label={label} />

      {scene.badge && (
        <div
          style={{
            position: 'absolute',
            left: SAFE_ZONE.left,
            top: 182,
            zIndex: 20,
            backgroundColor: PALETTE.orange,
            color: PALETTE.bg,
            fontFamily: FONT_BODY,
            fontWeight: 800,
            fontSize: 27,
            letterSpacing: 2.5,
            padding: '7px 18px',
            opacity: badgeSlide,
            transform: `translate3d(${interpolate(badgeSlide, [0, 1], [-36, 0])}px, 0, 0)`,
          }}
        >
          {scene.badge}
        </div>
      )}

      {!hasPerShotHeadlines && scene.headline && scene.headline.length > 0 && (
        <HeadlineOverlay
          lines={scene.headline}
          subline={scene.subline}
          sceneType={scene.type}
          glitchX={glitchX}
          chromaticSplit={chromaticSplit}
        />
      )}

      {scene.inset && (
        <div
          style={{
            position: 'absolute',
            right: SAFE_ZONE.right,
            top: 720,
            width: 360,
            zIndex: 15,
            border: `3px solid ${PALETTE.paper}`,
            backgroundColor: '#000',
            boxShadow: '0 18px 44px rgba(0,0,0,0.6)',
            opacity: insetSlide,
            transform: `translate3d(${interpolate(insetSlide, [0, 1], [72, 0])}px, 0, 0)`,
          }}
        >
          <Img
            src={staticFile(`episode/${scene.inset.photo}`)}
            style={{ width: '100%', display: 'block', filter: 'grayscale(0.65) contrast(1.15) brightness(0.75)' }}
          />
          <div
            style={{
              backgroundColor: 'rgba(5,8,10,0.92)',
              color: PALETTE.paper,
              fontFamily: FONT_BODY,
              fontWeight: 600,
              fontSize: 22,
              letterSpacing: 1.4,
              padding: '8px 12px',
            }}
          >
            {scene.inset.caption}
          </div>
        </div>
      )}

      {isClimax && (
        <div
          style={{
            position: 'absolute',
            right: 68,
            top: 1080,
            zIndex: 22,
            border: `5px solid ${PALETTE.orange}`,
            color: PALETTE.orange,
            backgroundColor: 'rgba(0,0,0,0.56)',
            padding: '10px 26px',
            fontFamily: FONT_BODY,
            fontWeight: 800,
            fontSize: 48,
            letterSpacing: 4,
            opacity: stampProg,
            transform: `scale(${stampScale}) rotate(${stampRot}deg)`,
          }}
        >
          {label}
        </div>
      )}

      {blackoutOpacity > 0 && (
        <AbsoluteFill style={{ backgroundColor: '#000', opacity: blackoutOpacity, zIndex: 35 }} />
      )}
    </AbsoluteFill>
  );
};
