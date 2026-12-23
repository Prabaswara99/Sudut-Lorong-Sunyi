import React from 'react';
import { AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_BODY, FONT_HEADLINE, PALETTE, SAFE_ZONE } from '../lib/theme';
import { QuoteCardConfig } from '../types';

interface QuoteCardProps {
  config: QuoteCardConfig;
}

export const QuoteCard: React.FC<QuoteCardProps> = ({ config }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const prog = spring({ frame, fps, config: { damping: 18, stiffness: 135 } });
  const translateY = interpolate(prog, [0, 1], [28, 0]);

  return (
    <AbsoluteFill style={{ backgroundColor: '#080a0c', overflow: 'hidden' }}>
      {config.photo && (
        <Img
          src={staticFile(`episode/${config.photo}`)}
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            opacity: 0.45,
            filter: 'grayscale(0.75) contrast(1.14) brightness(0.62)',
          }}
        />
      )}

      <div
        style={{
          position: 'absolute',
          left: SAFE_ZONE.left,
          right: SAFE_ZONE.right,
          top: 500,
          zIndex: 18,
          backgroundColor: 'rgba(10,12,15,0.88)',
          borderLeft: `6px solid ${PALETTE.orange}`,
          borderTop: '1px solid rgba(244,241,234,0.16)',
          borderRight: '1px solid rgba(244,241,234,0.16)',
          borderBottom: '1px solid rgba(244,241,234,0.16)',
          padding: '28px 30px',
          boxShadow: '0 24px 60px rgba(0,0,0,0.85)',
          opacity: prog,
          transform: `translate3d(0, ${translateY}px, 0)`,
        }}
      >
        <div
          style={{
            display: 'inline-block',
            backgroundColor: 'rgba(255,140,26,0.14)',
            border: `1.5px solid ${PALETTE.orange}`,
            color: PALETTE.orange,
            fontFamily: FONT_BODY,
            fontWeight: 800,
            fontSize: 22,
            letterSpacing: 2.5,
            padding: '4px 14px',
          }}
        >
          {config.sourceLabel}
        </div>

        <div
          style={{
            fontFamily: FONT_HEADLINE,
            fontSize: 72,
            color: PALETTE.orange,
            lineHeight: 0.7,
            marginTop: 24,
            opacity: 0.85,
          }}
        >
          “
        </div>

        <div
          style={{
            fontFamily: FONT_BODY,
            fontWeight: 700,
            fontSize: 42,
            color: PALETTE.paper,
            lineHeight: 1.24,
            marginTop: 8,
          }}
        >
          {config.quote}
        </div>

        {config.attribution && (
          <div
            style={{
              fontFamily: FONT_BODY,
              fontWeight: 600,
              fontSize: 24,
              letterSpacing: 1.8,
              color: PALETTE.muted,
              marginTop: 18,
              borderTop: '1px solid rgba(244,241,234,0.14)',
              paddingTop: 12,
            }}
          >
            — {config.attribution}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
