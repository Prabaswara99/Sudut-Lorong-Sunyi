import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_BODY, PALETTE, SAFE_ZONE } from '../lib/theme';
import { CaptionPage } from '../types';

interface KaraokeCaptionsProps {
  pages: CaptionPage[];
}

export const KaraokeCaptions: React.FC<KaraokeCaptionsProps> = ({ pages }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentMs = (frame / fps) * 1000;

  const activePage = pages.find((p) => currentMs >= p.startMs && currentMs <= p.endMs);
  if (!activePage) return null;

  const fadeOut = interpolate(
    currentMs,
    [Math.max(activePage.startMs, activePage.endMs - 85), activePage.endMs],
    [1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' },
  );

  return (
    <div
      style={{
        position: 'absolute',
        left: 56,
        right: 84,
        bottom: SAFE_ZONE.bottomCaption,
        zIndex: 40,
        display: 'flex',
        justifyContent: 'center',
        pointerEvents: 'none',
        opacity: fadeOut,
      }}
    >
      {/* Subtitle sinematik tanpa kotak berita kaku */}
      <div
        style={{
          background: 'radial-gradient(ellipse at center, rgba(6,8,10,0.72) 0%, rgba(6,8,10,0) 78%)',
          padding: '10px 26px',
          textAlign: 'center',
          fontFamily: FONT_BODY,
          fontSize: 54,
          fontWeight: 800,
          lineHeight: 1.2,
          letterSpacing: 0.6,
          color: PALETTE.paper,
        }}
      >
        {activePage.words.map((word, idx) => {
          const isSpoken = currentMs >= word.startMs - 25;
          const isActive = currentMs >= word.startMs && currentMs <= word.endMs;
          const popProgress = interpolate(
            currentMs,
            [word.startMs, word.startMs + 105],
            [0.92, 1.04],
            { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' },
          );

          return (
            <span
              key={`${activePage.startMs}-${idx}`}
              style={{
                display: 'inline-block',
                marginRight: idx < activePage.words.length - 1 ? 13 : 0,
                opacity: isSpoken ? 1 : 0.42,
                color: isActive ? PALETTE.orange : PALETTE.paper,
                transform: `scale(${isActive ? popProgress : 1})`,
                WebkitTextStroke: '1.4px rgba(5,7,9,0.9)',
                textShadow: isActive
                  ? '0 0 22px rgba(255,140,26,0.55), 0 4px 10px rgba(0,0,0,0.95)'
                  : '0 4px 14px rgba(0,0,0,0.98), 0 2px 4px rgba(0,0,0,0.95)',
              }}
            >
              {word.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};
