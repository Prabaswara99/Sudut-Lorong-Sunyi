import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { FONT_BODY, FONT_HEADLINE, PALETTE, SAFE_ZONE } from '../lib/theme';
import { FactItem } from '../types';

interface FactBarProps {
  item: FactItem;
  delaySec?: number;
}

function formatAnimatedValue(raw: string, prog: number): string {
  const trimmed = raw.trim();
  if (!/^\d{1,3}(\.\d{3})*$|^\d+$/.test(trimmed)) {
    return raw;
  }
  const hasDots = trimmed.includes('.');
  const target = Number(trimmed.replace(/\./g, ''));
  if (!Number.isFinite(target) || target <= 0) return raw;
  const start = target >= 1000 ? Math.round(target * 0.72) : 0;
  const current = Math.round(interpolate(prog, [0, 1], [start, target], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }));
  return hasDots ? current.toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.') : String(current);
}

export const FactBar: React.FC<FactBarProps> = ({ item, delaySec = 0.6 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const delayFrames = Math.round(delaySec * fps);

  const progress = spring({
    frame: frame - delayFrames,
    fps,
    config: { damping: 18, stiffness: 140 },
  });
  const countProg = interpolate(frame, [delayFrames, delayFrames + Math.round(0.45 * fps)], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const opacity = interpolate(progress, [0, 1], [0, 1]);
  const translateY = interpolate(progress, [0, 1], [24, 0]);
  const displayValue = formatAnimatedValue(item.value, countProg);

  return (
    <div
      style={{
        position: 'absolute',
        left: SAFE_ZONE.left,
        right: SAFE_ZONE.rightUiPadding,
        bottom: SAFE_ZONE.bottomFactBar,
        zIndex: 16,
        borderTop: `3px solid ${PALETTE.orange}`,
        paddingTop: 14,
        opacity,
        transform: `translate3d(0, ${translateY}px, 0)`,
      }}
    >
      <div
        style={{
          fontFamily: FONT_HEADLINE,
          fontSize: 54,
          color: PALETTE.orange,
          lineHeight: 1,
          letterSpacing: 1,
        }}
      >
        {displayValue}
      </div>
      <div
        style={{
          fontFamily: FONT_BODY,
          fontWeight: 600,
          fontSize: 24,
          letterSpacing: 1.6,
          color: PALETTE.paper,
          marginTop: 6,
          lineHeight: 1.18,
          whiteSpace: 'pre-line',
        }}
      >
        {item.label}
      </div>
    </div>
  );
};
