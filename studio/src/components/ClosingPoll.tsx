import React from 'react';
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_BODY, FONT_HEADLINE, PALETTE, SAFE_ZONE } from '../lib/theme';
import { ClosingConfig, LabelType } from '../types';
import { HorrorLayers } from './HorrorLayers';
import { TopBar } from './TopBar';

interface ClosingPollProps {
  photo: string;
  label: LabelType;
  closing: ClosingConfig;
}

export const ClosingPoll: React.FC<ClosingPollProps> = ({ photo, label, closing }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const fadeIn = interpolate(frame, [0, Math.round(0.35 * fps)], [0, 1], { extrapolateRight: 'clamp' });
  const scaleBg = interpolate(frame, [0, durationInFrames], [1.04, 1.14]);
  const cardProg = spring({ frame: frame - 4, fps, config: { damping: 18, stiffness: 155 } });
  const ctaProg = spring({ frame: frame - Math.round(1.1 * fps), fps, config: { damping: 18, stiffness: 145 } });

  return (
    <AbsoluteFill style={{ opacity: fadeIn, backgroundColor: PALETTE.bg, overflow: 'hidden' }}>
      {/* Latar foto lokasi/klimaks tetap hidup (bukan layar hitam polos) */}
      <Img
        src={staticFile(`episode/${photo}`)}
        style={{
          position: 'absolute',
          inset: 0,
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          opacity: 0.42,
          filter: 'grayscale(0.7) sepia(0.16) contrast(1.15) brightness(0.45)',
          transform: `scale(${scaleBg})`,
        }}
      />

      <HorrorLayers mistDirection={-1} doorGlow />
      <TopBar label={label} />

      {/* Panel Hybrid Loop-Poll Compact */}
      <div
        style={{
          position: 'absolute',
          left: SAFE_ZONE.left,
          right: SAFE_ZONE.rightUiPadding,
          top: 230,
          zIndex: 14,
          backgroundColor: 'rgba(8,10,12,0.82)',
          border: '2px solid rgba(244,241,234,0.18)',
          borderTop: `5px solid ${PALETTE.orange}`,
          padding: '26px 28px',
          boxShadow: '0 24px 60px rgba(0,0,0,0.82)',
          opacity: cardProg,
          transform: `translate3d(0, ${interpolate(cardProg, [0, 1], [28, 0])}px, 0)`,
        }}
      >
        <div
          style={{
            fontFamily: FONT_HEADLINE,
            textTransform: 'uppercase',
            fontSize: 54,
            lineHeight: 1.05,
            color: PALETTE.paper,
          }}
        >
          {closing.question}
          <br />
          <span style={{ color: PALETTE.orange }}>{closing.questionAccent}</span>
        </div>

        <div style={{ marginTop: 18 }}>
          {closing.options.map((opt, idx) => {
            const rowProg = spring({
              frame: frame - Math.round((0.25 + idx * 0.14) * fps),
              fps,
              config: { damping: 18, stiffness: 165 },
            });
            return (
              <div
                key={idx}
                style={{
                  display: 'flex',
                  alignItems: 'baseline',
                  gap: 18,
                  padding: '13px 2px',
                  borderBottom: idx < closing.options.length - 1 ? `1.5px solid ${PALETTE.line}` : 'none',
                  opacity: rowProg,
                  transform: `translate3d(${interpolate(rowProg, [0, 1], [-22, 0])}px, 0, 0)`,
                }}
              >
                <div
                  style={{
                    fontFamily: FONT_HEADLINE,
                    fontSize: 40,
                    color: PALETTE.orange,
                    width: 42,
                    flex: 'none',
                  }}
                >
                  {idx + 1}
                </div>
                <div
                  style={{
                    fontFamily: FONT_BODY,
                    color: PALETTE.paper,
                    fontWeight: 700,
                    fontSize: 33,
                    letterSpacing: 0.8,
                    flex: 1,
                  }}
                >
                  {opt}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Compact Brand Pill + Orange CTA */}
      <div
        style={{
          position: 'absolute',
          left: SAFE_ZONE.left,
          right: SAFE_ZONE.rightUiPadding,
          bottom: 515,
          zIndex: 14,
          opacity: ctaProg,
          transform: `translate3d(0, ${interpolate(ctaProg, [0, 1], [20, 0])}px, 0)`,
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 16,
            marginBottom: 14,
            backgroundColor: 'rgba(8,10,12,0.85)',
            padding: '10px 16px',
            border: '1px solid rgba(244,241,234,0.16)',
          }}
        >
          <Img
            src={staticFile('shared/branding/logo-sls.png')}
            style={{ width: 64, height: 64, borderRadius: 6, objectFit: 'cover', flex: 'none' }}
          />
          <div>
            <div style={{ color: PALETTE.paper, fontFamily: FONT_HEADLINE, fontSize: 30, letterSpacing: 2.5 }}>
              SUDUT LORONG SUNYI
            </div>
            <div style={{ color: PALETTE.muted, fontFamily: FONT_BODY, fontWeight: 600, fontSize: 20, letterSpacing: 1.8 }}>
              KISAH YANG TIDAK SELESAI DI SIANG HARI
            </div>
          </div>
        </div>

        <div
          style={{
            backgroundColor: PALETTE.orange,
            color: PALETTE.bg,
            padding: '16px 22px',
            fontFamily: FONT_BODY,
            fontWeight: 800,
            fontSize: 29,
            textAlign: 'center',
            lineHeight: 1.25,
          }}
        >
          {closing.ctaText}
        </div>
      </div>
    </AbsoluteFill>
  );
};
