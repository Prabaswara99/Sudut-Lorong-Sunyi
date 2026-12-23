import React from 'react';
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_BODY, FONT_HEADLINE, PALETTE, SAFE_ZONE } from '../lib/theme';
import { EvidenceCardConfig } from '../types';

interface EvidenceCardProps {
  config: EvidenceCardConfig;
}

export const EvidenceCard: React.FC<EvidenceCardProps> = ({ config }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const prog = spring({ frame, fps, config: { damping: 16, stiffness: 145 } });
  const scale = interpolate(prog, [0, 1], [0.95, 1]);
  const translateY = interpolate(prog, [0, 1], [32, 0]);
  const sweepPct = interpolate(frame, [Math.round(0.5 * fps), Math.round(1.1 * fps)], [0, 100], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const renderSummary = () => {
    const hl = config.highlight?.trim();
    if (!hl) return config.summary;
    const idx = config.summary.toLowerCase().indexOf(hl.toLowerCase());
    if (idx === -1) return config.summary;
    const before = config.summary.slice(0, idx);
    const match = config.summary.slice(idx, idx + hl.length);
    const after = config.summary.slice(idx + hl.length);
    return (
      <>
        {before}
        <span
          style={{
            color: '#fff',
            fontWeight: 700,
            padding: '0 6px',
            backgroundImage: 'linear-gradient(90deg, rgba(255,140,26,0.42), rgba(255,140,26,0.34))',
            backgroundSize: `${sweepPct}% 100%`,
            backgroundRepeat: 'no-repeat',
            borderBottom: `2px solid ${PALETTE.orange}`,
          }}
        >
          {match}
        </span>
        {after}
      </>
    );
  };

  return (
    <AbsoluteFill style={{ backgroundColor: '#090b0d', overflow: 'hidden' }}>
      {config.photo && (
        <Img
          src={staticFile(`episode/${config.photo}`)}
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            opacity: 0.22,
            filter: 'grayscale(0.85) contrast(1.15) brightness(0.55)',
          }}
        />
      )}

      {/* Kartu Berkas Arsip Investigasi */}
      <div
        style={{
          position: 'absolute',
          left: SAFE_ZONE.left,
          right: SAFE_ZONE.right,
          top: config.photo ? 430 : 600,
          zIndex: 18,
          backgroundColor: 'rgba(11,14,17,0.94)',
          border: '2px solid rgba(244,241,234,0.22)',
          borderTop: `6px solid ${PALETTE.orange}`,
          padding: '24px 28px',
          boxShadow: '0 24px 60px rgba(0,0,0,0.85)',
          opacity: prog,
          transform: `translate3d(0, ${translateY}px, 0) scale(${scale})`,
        }}
      >
        {config.photo && (
          <div
            style={{
              width: '100%',
              height: 320,
              marginBottom: 18,
              overflow: 'hidden',
              border: '1px solid rgba(244,241,234,0.18)',
              backgroundColor: '#06080a',
            }}
          >
            <Img
              src={staticFile(`episode/${config.photo}`)}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                filter: 'contrast(1.12) brightness(0.86)',
              }}
            />
          </div>
        )}
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            borderBottom: '1px solid rgba(244,241,234,0.16)',
            paddingBottom: 12,
          }}
        >
          <span
            style={{
              fontFamily: FONT_BODY,
              fontWeight: 800,
              fontSize: 22,
              letterSpacing: 2.5,
              color: PALETTE.orange,
            }}
          >
            {config.docId}
          </span>
          <span
            style={{
              fontFamily: FONT_BODY,
              fontWeight: 600,
              fontSize: 22,
              letterSpacing: 1.8,
              color: PALETTE.muted,
            }}
          >
            {config.agency}
          </span>
        </div>

        <div
          style={{
            fontFamily: FONT_HEADLINE,
            fontSize: 58,
            color: PALETTE.orange,
            marginTop: 18,
            lineHeight: 1,
          }}
        >
          {config.date}
        </div>

        <div
          style={{
            fontFamily: FONT_HEADLINE,
            fontSize: 48,
            color: PALETTE.paper,
            marginTop: 10,
            lineHeight: 1.08,
            textTransform: 'uppercase',
          }}
        >
          {config.headline}
        </div>

        <div
          style={{
            fontFamily: FONT_BODY,
            fontWeight: 600,
            fontSize: 32,
            color: 'rgba(244,241,234,0.88)',
            marginTop: 14,
            lineHeight: 1.25,
          }}
        >
          {renderSummary()}
        </div>
      </div>
    </AbsoluteFill>
  );
};
