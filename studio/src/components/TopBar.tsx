import React from 'react';
import { FONT_BODY, PALETTE, SAFE_ZONE } from '../lib/theme';
import { LabelType } from '../types';

interface TopBarProps {
  label: LabelType;
}

export const TopBar: React.FC<TopBarProps> = ({ label }) => {
  return (
    <div
      style={{
        position: 'absolute',
        top: SAFE_ZONE.top,
        left: SAFE_ZONE.left,
        right: SAFE_ZONE.right,
        zIndex: 24,
      }}
    >
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          paddingBottom: 14,
          borderBottom: '1px solid rgba(244,241,234,0.16)',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            color: PALETTE.paper,
            fontFamily: FONT_BODY,
            fontWeight: 700,
            fontSize: 25,
            letterSpacing: 3,
          }}
        >
          {/* Ikon mini pintu lorong bercahaya oranye */}
          <svg width="20" height="26" viewBox="0 0 20 26" fill="none">
            <rect x="1" y="1" width="18" height="24" stroke="#f4f1ea" strokeOpacity="0.65" strokeWidth="1.8" />
            <path d="M2 2 L10 3.5 L10 22.5 L2 24 Z" fill="#0a0c0e" />
            <path d="M10 3.5 L18 2 L18 24 L10 22.5 Z" fill="#ff8c1a" />
            <circle cx="8" cy="13.5" r="1.3" fill="#ff8c1a" />
          </svg>
          SUDUT LORONG SUNYI
        </div>

        <div
          style={{
            color: PALETTE.bg,
            backgroundColor: PALETTE.orange,
            padding: '5px 14px',
            fontFamily: FONT_BODY,
            fontWeight: 800,
            fontSize: 20,
            letterSpacing: 2.2,
            boxShadow: '0 0 18px rgba(255,140,26,0.28)',
          }}
        >
          {label}
        </div>
      </div>
    </div>
  );
};
