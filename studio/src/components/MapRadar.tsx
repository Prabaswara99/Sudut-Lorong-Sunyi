import React from 'react';
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { FONT_BODY, FONT_HEADLINE, PALETTE, SAFE_ZONE } from '../lib/theme';
import { MapGeoConfig, MapRadarConfig } from '../types';

interface MapRadarProps {
  config: MapRadarConfig;
}

interface ProjectedPoint {
  x: number;
  y: number;
  label: string;
  primary?: boolean;
  labelPos?: 'top' | 'bottom' | 'left' | 'right';
}

interface BezierSegment {
  p0: ProjectedPoint;
  p1: ProjectedPoint;
  cx: number;
  cy: number;
  length: number;
  samples: Array<{ t: number; cumLen: number }>;
}

function latLonToWorldPx(lat: number, lon: number, zoom: number): [number, number] {
  const latC = Math.max(-85.05112878, Math.min(85.05112878, lat));
  const world = 256 * Math.pow(2, zoom);
  const x = ((lon + 180) / 360) * world;
  const rad = (latC * Math.PI) / 180;
  const y = ((1 - Math.log(Math.tan(rad) + 1 / Math.cos(rad)) / Math.PI) / 2) * world;
  return [x, y];
}

function projectPoint(
  pt: {
    label: string;
    lat?: number;
    lon?: number;
    xPct?: number;
    yPct?: number;
    primary?: boolean;
    labelPos?: 'top' | 'bottom' | 'left' | 'right';
  },
  geo?: MapGeoConfig,
): ProjectedPoint {
  if (geo && typeof pt.lat === 'number' && typeof pt.lon === 'number') {
    const [cx, cy] = latLonToWorldPx(geo.centerLat, geo.centerLon, geo.zoom);
    const [px, py] = latLonToWorldPx(pt.lat, pt.lon, geo.zoom);
    return {
      x: 540 + (px - cx),
      y: 960 + (py - cy),
      label: pt.label,
      primary: pt.primary,
      labelPos: pt.labelPos,
    };
  }
  return {
    x: 140 + ((pt.xPct ?? 50) / 100) * 760,
    y: 580 + ((pt.yPct ?? 50) / 100) * 540,
    label: pt.label,
    primary: pt.primary,
    labelPos: pt.labelPos,
  };
}

function evalQuadBezier(p0: ProjectedPoint, cx: number, cy: number, p1: ProjectedPoint, t: number): [number, number, number] {
  const mt = 1 - t;
  const x = mt * mt * p0.x + 2 * mt * t * cx + t * t * p1.x;
  const y = mt * mt * p0.y + 2 * mt * t * cy + t * t * p1.y;
  const dx = 2 * mt * (cx - p0.x) + 2 * t * (p1.x - cx);
  const dy = 2 * mt * (cy - p0.y) + 2 * t * (p1.y - cy);
  const deg = (Math.atan2(dy, dx) * 180) / Math.PI;
  return [x, y, deg];
}

function buildBezierSegments(points: ProjectedPoint[]): { segments: BezierSegment[]; totalLen: number; pathD: string } {
  if (points.length < 2) {
    return { segments: [], totalLen: 0, pathD: '' };
  }
  const segments: BezierSegment[] = [];
  let totalLen = 0;
  let pathD = `M ${points[0].x.toFixed(1)} ${points[0].y.toFixed(1)}`;
  const STEPS = 24;

  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i];
    const p1 = points[i + 1];
    const dx = p1.x - p0.x;
    const dy = p1.y - p0.y;
    const chord = Math.hypot(dx, dy) || 1;
    const mx = (p0.x + p1.x) / 2;
    const my = (p0.y + p1.y) / 2;
    const side = i % 2 === 0 ? 1 : -1;
    const offset = chord * 0.14 * side;
    const cx = mx + (-dy / chord) * offset;
    const cy = my + (dx / chord) * offset;

    const samples: Array<{ t: number; cumLen: number }> = [{ t: 0, cumLen: 0 }];
    let segLen = 0;
    let [prevX, prevY] = [p0.x, p0.y];
    for (let s = 1; s <= STEPS; s++) {
      const t = s / STEPS;
      const [sx, sy] = evalQuadBezier(p0, cx, cy, p1, t);
      segLen += Math.hypot(sx - prevX, sy - prevY);
      samples.push({ t, cumLen: segLen });
      prevX = sx;
      prevY = sy;
    }

    pathD += ` Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`;
    segments.push({ p0, p1, cx, cy, length: segLen, samples });
    totalLen += segLen;
  }

  return { segments, totalLen, pathD };
}

export const MapRadar: React.FC<MapRadarProps> = ({ config }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const sec = frame / fps;

  const entry = spring({ frame, fps, config: { damping: 18, stiffness: 130 } });
  const mapImg = config.image || config.bgPhoto;
  const routeMode = config.routeMode ?? (config.route && config.route.length > 1 ? 'trail' : 'point');

  const rawPoints =
    config.route && config.route.length > 0
      ? config.route.map((r, i, arr) => ({ ...r, primary: i === arr.length - 1 }))
      : config.pins && config.pins.length > 0
        ? config.pins
        : [{ label: config.title, xPct: 50, yPct: 50, primary: true }];

  const points = rawPoints.map((pt) => projectPoint(pt, config.geo));
  const dest = points[points.length - 1];
  const { segments, totalLen, pathD } = buildBezierSegments(points);

  // Fase 1 (0% -> 56%): Animasi perjalanan rute kurva Bezier menuju titik target
  const travelEnd = Math.max(12, Math.round(durationInFrames * 0.56));
  const travelProg = interpolate(frame, [Math.round(durationInFrames * 0.04), travelEnd], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });

  // Posisi tracker & sudut arah tepat di atas kurva Bezier
  let curX = dest.x;
  let curY = dest.y;
  let headingDeg = 0;
  if (segments.length > 0 && totalLen > 0) {
    const targetDist = travelProg * totalLen;
    let acc = 0;
    for (let i = 0; i < segments.length; i++) {
      const seg = segments[i];
      if (targetDist <= acc + seg.length || i === segments.length - 1) {
        const localDist = Math.max(0, Math.min(seg.length, targetDist - acc));
        let t = 1;
        for (let s = 1; s < seg.samples.length; s++) {
          const a = seg.samples[s - 1];
          const b = seg.samples[s];
          if (localDist <= b.cumLen) {
            const frac = b.cumLen > a.cumLen ? (localDist - a.cumLen) / (b.cumLen - a.cumLen) : 0;
            t = a.t + (b.t - a.t) * frac;
            break;
          }
        }
        [curX, curY, headingDeg] = evalQuadBezier(seg.p0, seg.cx, seg.cy, seg.p1, t);
        break;
      }
      acc += seg.length;
    }
  }

  // Fase 2 (52% -> 66%): Target lock & radar pulse di titik tujuan
  const lockStart = Math.round(durationInFrames * 0.52);
  const lockProg = spring({ frame: frame - lockStart, fps, config: { damping: 16, stiffness: 150 } });
  const pulse = (sec * 0.9) % 1;

  // Fase 3 (58% -> 100%): Munculkan kartu foto objek lokasi
  const hasReveal = Boolean(config.revealPhoto);
  const revealStart = Math.round(durationInFrames * 0.58);
  const revealProg = hasReveal
    ? spring({ frame: frame - revealStart, fps, config: { damping: 18, stiffness: 135 } })
    : 0;
  const revealZoom = hasReveal
    ? interpolate(frame, [revealStart, durationInFrames], [1.0, 1.07], { extrapolateLeft: 'clamp' })
    : 1;

  const camScale = interpolate(frame, [0, durationInFrames], [1.0, 1.16], {
    easing: Easing.inOut(Easing.cubic),
  });
  const mapDimOpacity = hasReveal ? interpolate(revealProg, [0, 1], [1, 0.46]) : 1;

  const cardTop = 415;
  const cardHeight = 525;
  const cardBottomY = cardTop + cardHeight;
  const leaderAnchorX = 480;

  return (
    <AbsoluteFill style={{ backgroundColor: '#07090b', overflow: 'hidden' }}>
      {/* Kamera zoom halus mengarah tepat ke koordinat tujuan */}
      <AbsoluteFill
        style={{
          opacity: mapDimOpacity,
          transform: `scale(${camScale})`,
          transformOrigin: `${dest.x}px ${dest.y}px`,
        }}
      >
        {mapImg && (
          <Img
            src={staticFile(`episode/${mapImg}`)}
            style={{
              position: 'absolute',
              inset: 0,
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              opacity: config.image ? 0.96 : 0.28,
              filter: config.image ? 'contrast(1.06)' : 'grayscale(1) contrast(1.32) brightness(0.45)',
            }}
          />
        )}

        <svg
          width="1080"
          height="1920"
          viewBox="0 0 1080 1920"
          style={{ position: 'absolute', inset: 0, opacity: entry }}
        >
          <defs>
            <radialGradient id="targetGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="rgba(255,140,26,0.42)" />
              <stop offset="100%" stopColor="rgba(255,140,26,0)" />
            </radialGradient>
            <filter id="routeGlow" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation="4" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Cincin radar tipis di titik tujuan */}
          {[90, 175, 265].map((r, i) => (
            <circle
              key={i}
              cx={dest.x}
              cy={dest.y}
              r={r}
              fill="none"
              stroke="rgba(255,140,26,0.22)"
              strokeWidth={i === 0 ? 1.8 : 1.1}
              strokeDasharray={i % 2 === 1 ? '6 8' : undefined}
            />
          ))}

          {/* Rute kurva Bezier animasi berjalan */}
          {segments.length > 0 && totalLen > 0 && (
            <>
              <path
                d={pathD}
                fill="none"
                stroke="rgba(255,140,26,0.22)"
                strokeWidth="3"
                strokeDasharray="8 8"
              />
              <path
                d={pathD}
                fill="none"
                stroke={PALETTE.orange}
                strokeWidth="5"
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeDasharray={totalLen}
                strokeDashoffset={totalLen * (1 - travelProg)}
                filter="url(#routeGlow)"
              />
            </>
          )}

          {/* Waypoint & Target Pin */}
          {points.map((pt, idx) => {
            const isDest = idx === points.length - 1;
            const threshold = points.length > 1 ? idx / (points.length - 1) : 0;
            const wpVisible = idx === 0 ? entry : travelProg >= threshold * 0.92 ? 1 : 0;
            const rPulse = interpolate(pulse, [0, 1], [14, 92]);
            const oPulse = interpolate(pulse, [0, 0.7, 1], [0.9, 0.25, 0]);
            const boxWidth = Math.max(110, pt.label.length * 14 + 28);
            const pos = pt.labelPos ?? (pt.x > 640 ? 'left' : 'right');
            const labelLeft =
              pos === 'left'
                ? pt.x - boxWidth - 18
                : pos === 'right'
                  ? pt.x + 18
                  : pt.x - boxWidth / 2;
            const labelTop =
              pos === 'top' ? pt.y - 54 : pos === 'bottom' ? pt.y + 18 : pt.y - 19;

            return (
              <g key={idx} opacity={isDest ? Math.max(0.45, lockProg) : wpVisible}>
                {isDest && (
                  <>
                    <circle cx={pt.x} cy={pt.y} r={105 * lockProg} fill="url(#targetGlow)" />
                    <circle
                      cx={pt.x}
                      cy={pt.y}
                      r={rPulse}
                      fill="none"
                      stroke={PALETTE.orange}
                      strokeWidth="3"
                      opacity={oPulse * lockProg}
                    />
                    <g opacity={lockProg}>
                      <line x1={pt.x - 30} y1={pt.y} x2={pt.x - 14} y2={pt.y} stroke={PALETTE.orange} strokeWidth="2.5" />
                      <line x1={pt.x + 14} y1={pt.y} x2={pt.x + 30} y2={pt.y} stroke={PALETTE.orange} strokeWidth="2.5" />
                      <line x1={pt.x} y1={pt.y - 30} x2={pt.x} y2={pt.y - 14} stroke={PALETTE.orange} strokeWidth="2.5" />
                      <line x1={pt.x} y1={pt.y + 14} x2={pt.x} y2={pt.y + 30} stroke={PALETTE.orange} strokeWidth="2.5" />
                    </g>
                  </>
                )}

                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={isDest ? 10 : 7}
                  fill={isDest ? PALETTE.orange : PALETTE.paper}
                  stroke="#07090b"
                  strokeWidth="3"
                />
                <rect
                  x={labelLeft}
                  y={labelTop}
                  width={boxWidth}
                  height="38"
                  fill="rgba(8,10,12,0.92)"
                  stroke={isDest ? PALETTE.orange : 'rgba(244,241,234,0.45)'}
                  strokeWidth="1.5"
                />
                <text
                  x={labelLeft + 14}
                  y={labelTop + 25}
                  fill={isDest ? PALETTE.orange : PALETTE.paper}
                  fontFamily="Barlow Condensed, sans-serif"
                  fontWeight="700"
                  fontSize="24"
                  letterSpacing="1.5"
                >
                  {pt.label}
                </text>
              </g>
            );
          })}

          {/* Tracker bergerak selama rute berjalan */}
          {segments.length > 0 && travelProg > 0 && travelProg < 0.995 && (
            <g transform={`translate(${curX}, ${curY})`}>
              <circle r="20" fill="rgba(255,140,26,0.28)" />
              {routeMode === 'flight' ? (
                <g transform={`rotate(${headingDeg + 90})`}>
                  <path
                    d="M0 -18 L4 -5 L18 4 L18 8 L4 3 L3 14 L8 18 L8 21 L0 18 L-8 21 L-8 18 L-3 14 L-4 3 L-18 8 L-18 4 L-4 -5 Z"
                    fill={PALETTE.orange}
                    stroke="#07090b"
                    strokeWidth="1.5"
                  />
                </g>
              ) : (
                <circle r="8" fill={PALETTE.orange} stroke={PALETTE.paper} strokeWidth="2.5" />
              )}
            </g>
          )}
        </svg>
      </AbsoluteFill>

      {/* Garis penghubung & Kartu Reveal Objek Lokasi */}
      {hasReveal && config.revealPhoto && revealProg > 0.02 && (
        <>
          <svg
            width="1080"
            height="1920"
            viewBox="0 0 1080 1920"
            style={{ position: 'absolute', inset: 0, zIndex: 17, pointerEvents: 'none', opacity: revealProg }}
          >
            <polyline
              points={`${dest.x},${dest.y} ${dest.x},${cardBottomY + 42} ${leaderAnchorX},${cardBottomY}`}
              fill="none"
              stroke={PALETTE.orange}
              strokeWidth="2.5"
              strokeDasharray="6 5"
            />
            <circle cx={leaderAnchorX} cy={cardBottomY} r="6" fill={PALETTE.orange} />
          </svg>

          <div
            style={{
              position: 'absolute',
              left: SAFE_ZONE.left,
              right: SAFE_ZONE.rightUiPadding,
              top: cardTop,
              height: cardHeight,
              zIndex: 18,
              backgroundColor: '#0b0e11',
              border: '2px solid rgba(244,241,234,0.26)',
              borderTop: `5px solid ${PALETTE.orange}`,
              boxShadow: '0 26px 70px rgba(0,0,0,0.88)',
              overflow: 'hidden',
              opacity: revealProg,
              transform: `translate3d(0, ${interpolate(revealProg, [0, 1], [28, 0])}px, 0) scale(${interpolate(revealProg, [0, 1], [0.96, 1])})`,
            }}
          >
            <Img
              src={staticFile(`episode/${config.revealPhoto}`)}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                filter: 'contrast(1.1) brightness(0.92)',
                transform: `scale(${revealZoom})`,
              }}
            />
            <div
              style={{
                position: 'absolute',
                left: 0,
                right: 0,
                bottom: 0,
                background: 'linear-gradient(180deg, rgba(6,8,10,0) 0%, rgba(6,8,10,0.92) 48%)',
                padding: '38px 24px 18px',
              }}
            >
              {config.revealCaption && (
                <div
                  style={{
                    fontFamily: FONT_HEADLINE,
                    fontSize: 40,
                    color: PALETTE.orange,
                    lineHeight: 1.05,
                    letterSpacing: 1,
                  }}
                >
                  {config.revealCaption}
                </div>
              )}
              {config.revealSubline && (
                <div
                  style={{
                    fontFamily: FONT_BODY,
                    fontWeight: 700,
                    fontSize: 24,
                    color: PALETTE.paper,
                    letterSpacing: 1.4,
                    marginTop: 4,
                  }}
                >
                  {config.revealSubline}
                </div>
              )}
            </div>
          </div>
        </>
      )}

      {/* Panel Info Koordinat di safe-zone bawah */}
      <div
        style={{
          position: 'absolute',
          left: SAFE_ZONE.left,
          right: SAFE_ZONE.rightUiPadding,
          bottom: SAFE_ZONE.bottomFactBar,
          zIndex: 19,
          backgroundColor: 'rgba(8,10,12,0.92)',
          borderLeft: `5px solid ${PALETTE.orange}`,
          padding: '14px 20px',
          opacity: entry,
          transform: `translate3d(0, ${interpolate(entry, [0, 1], [18, 0])}px, 0)`,
        }}
      >
        <div
          style={{
            fontFamily: FONT_BODY,
            fontWeight: 700,
            fontSize: 22,
            letterSpacing: 2.4,
            color: PALETTE.orange,
          }}
        >
          PEMETAAN LOKASI · {config.coords}
        </div>
        <div
          style={{
            fontFamily: FONT_HEADLINE,
            fontSize: 44,
            color: PALETTE.paper,
            marginTop: 4,
            letterSpacing: 1,
          }}
        >
          {config.title}
        </div>
        {config.elevation && (
          <div
            style={{
              fontFamily: FONT_BODY,
              fontWeight: 600,
              fontSize: 24,
              color: PALETTE.muted,
              marginTop: 2,
            }}
          >
            {config.elevation}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
