import React from 'react';
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_BODY, PALETTE, SAFE_ZONE } from '../lib/theme';

interface HorrorLayersProps {
  flicker?: boolean;
  doorGlow?: boolean;
  mistDirection?: 1 | -1;
  caseTag?: string;
}

const PARTICLES = Array.from({ length: 20 }, (_, i) => ({
  x: ((i * 197 + 43) % 92) + 4,
  yStart: ((i * 263 + 17) % 85) + 10,
  speed: 8 + (i % 5) * 3.5,
  drift: (i % 2 === 0 ? 1 : -1) * (8 + (i % 4) * 5),
  size: 2.5 + (i % 3) * 1.5,
  opacity: 0.14 + (i % 4) * 0.07,
}));

export const HorrorLayers: React.FC<HorrorLayersProps> = ({
  flicker = false,
  doorGlow = false,
  mistDirection = 1,
  caseTag,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const sec = frame / fps;

  const mistX = interpolate(frame, [0, durationInFrames], [-45 * mistDirection, 45 * mistDirection]);
  const vignettePulse = 0.72 + 0.06 * Math.sin(sec * Math.PI * 0.9);

  let flickerOpacity = 0;
  if (flicker) {
    if (sec > 1.75 && sec < 1.82) flickerOpacity = 0.45;
    else if (sec > 1.89 && sec < 1.97) flickerOpacity = 0.62;
  }

  const glowOpacity = doorGlow ? 0.12 + 0.16 * (0.5 + 0.5 * Math.sin(sec * Math.PI * 1.3)) : 0;

  return (
    <>
      {/* Breathing Vignette Gelap (tengah tetap jernih untuk detail foto) */}
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          opacity: vignettePulse,
          background:
            'linear-gradient(180deg, rgba(0,0,0,0.68) 0%, transparent 24%, transparent 56%, rgba(0,0,0,0.88) 100%), radial-gradient(120% 80% at 50% 44%, transparent 45%, rgba(0,0,0,0.58) 100%)',
        }}
      />

      {/* Cold Archival Tint */}
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          background:
            'linear-gradient(180deg, rgba(5,18,16,0.16), rgba(0,0,0,0.04) 45%, rgba(2,6,5,0.28))',
        }}
      />

      {/* Cahaya pintu oranye khusus klimaks */}
      {doorGlow && (
        <div
          style={{
            position: 'absolute',
            width: 900,
            height: 900,
            right: -240,
            top: 280,
            pointerEvents: 'none',
            opacity: glowOpacity,
            background: 'radial-gradient(circle, rgba(255,140,26,0.34), transparent 65%)',
          }}
        />
      )}

      {/* Partikel debu/abu melayang pelan */}
      <AbsoluteFill style={{ pointerEvents: 'none', overflow: 'hidden' }}>
        {PARTICLES.map((p, idx) => {
          const y = (p.yStart - ((sec * p.speed) % 100) + 100) % 100;
          const x = p.x + Math.sin(sec * 0.7 + idx) * (p.drift * 0.12);
          return (
            <div
              key={idx}
              style={{
                position: 'absolute',
                left: `${x}%`,
                top: `${y}%`,
                width: p.size,
                height: p.size,
                borderRadius: '50%',
                backgroundColor: idx % 5 === 0 ? 'rgba(255,140,26,0.6)' : 'rgba(244,241,234,0.58)',
                opacity: p.opacity,
              }}
            />
          );
        })}
      </AbsoluteFill>

      {/* Kabut rendah */}
      <div
        style={{
          position: 'absolute',
          left: '-12%',
          right: '-12%',
          bottom: '-5%',
          height: '46%',
          pointerEvents: 'none',
          opacity: 0.88,
          transform: `translate3d(${mistX}px, 0, 0)`,
          background:
            'radial-gradient(60% 90% at 30% 82%, rgba(205,218,210,0.16), transparent 70%), radial-gradient(52% 82% at 74% 86%, rgba(205,218,210,0.12), transparent 70%)',
        }}
      />

      {/* Case-file viewfinder corner brackets halus */}
      <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 19, opacity: 0.28 }}>
        <div
          style={{
            position: 'absolute',
            left: SAFE_ZONE.left - 14,
            top: 162,
            width: 24,
            height: 24,
            borderLeft: `2px solid ${PALETTE.paper}`,
            borderTop: `2px solid ${PALETTE.paper}`,
          }}
        />
        <div
          style={{
            position: 'absolute',
            right: SAFE_ZONE.right - 14,
            top: 162,
            width: 24,
            height: 24,
            borderRight: `2px solid ${PALETTE.paper}`,
            borderTop: `2px solid ${PALETTE.paper}`,
          }}
        />
        {caseTag && (
          <div
            style={{
              position: 'absolute',
              right: SAFE_ZONE.right,
              top: 168,
              fontFamily: FONT_BODY,
              fontSize: 18,
              letterSpacing: 2.5,
              color: PALETTE.paper,
            }}
          >
            {caseTag}
          </div>
        )}
      </div>

      {flicker && flickerOpacity > 0 && (
        <AbsoluteFill style={{ backgroundColor: '#000', opacity: flickerOpacity, pointerEvents: 'none', zIndex: 34 }} />
      )}
    </>
  );
};

export const GlobalFilmOverlay: React.FC = () => {
  return (
    <AbsoluteFill style={{ pointerEvents: 'none', overflow: 'hidden', zIndex: 36 }}>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          opacity: 0.045,
          backgroundImage: `url("${staticFile('shared/branding/noise.png')}")`,
          backgroundRepeat: 'repeat',
        }}
      />
      <Img src={staticFile('shared/branding/noise.png')} style={{ display: 'none' }} />
    </AbsoluteFill>
  );
};
