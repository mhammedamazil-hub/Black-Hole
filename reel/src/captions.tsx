/* Caption scenes for the 20 s Instagram reel.
 *
 * Craft rules applied (from remotion-dev/skills video-layout):
 *  - one focus per scene, no redundant elements
 *  - safe area: >=100 px sides, generous top/bottom margins for IG UI
 *  - headline >= 84 px, supporting text >= 44 px (1080-wide composition)
 * Each scene uses a DIFFERENT font + motion style so the captions
 * carry expression instead of looking like one uniform subtitle track.
 */
import React from 'react';
import {
  AbsoluteFill,
  Sequence,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { loadFont as loadArchivo } from '@remotion/google-fonts/ArchivoBlack';
import { loadFont as loadBebas } from '@remotion/google-fonts/BebasNeue';
import { loadFont as loadMarker } from '@remotion/google-fonts/PermanentMarker';
import { loadFont as loadInter } from '@remotion/google-fonts/Inter';

const archivoL = loadArchivo();
const bebasL = loadBebas();
const markerL = loadMarker();
const interL = loadInter('normal', { weights: ['400', '700', '900'], subsets: ['latin'] });

export const fontReady = Promise.all([
  archivoL.waitUntilDone(),
  bebasL.waitUntilDone(),
  markerL.waitUntilDone(),
  interL.waitUntilDone(),
]);

export const FONTS = {
  archivo: archivoL.fontFamily,
  bebas: bebasL.fontFamily,
  marker: markerL.fontFamily,
  inter: interL.fontFamily,
};

export const SHADOW = '0 6px 40px rgba(0,0,0,0.85), 0 2px 12px rgba(0,0,0,0.7)';
const GOLD = '#f5c000';

export const SCENES = [
  { id: 'hook',    from: 0,   dur: 100 },
  { id: 'explain', from: 100, dur: 120 },
  { id: 'credit',  from: 220, dur: 110 },
  { id: 'blender', from: 330, dur: 120 },
  { id: 'cta',     from: 450, dur: 150 },
] as const;

/* shared enter/exit fade for a scene */
function useSceneFade(dur: number): number {
  const f = useCurrentFrame();
  const enter = interpolate(f, [0, 9], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const exit = interpolate(f, [dur - 9, dur - 1], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return Math.min(enter, exit);
}

/* ---------------- Scene 1 — hook (Archivo Black slam) ---------------- */
const Hook: React.FC<{ dur: number }> = ({ dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(dur);
  const s = spring({ frame, fps, config: { damping: 11, stiffness: 190, mass: 0.9 } });
  const scale = interpolate(s, [0, 1], [1.5, 1]);
  const rot = interpolate(s, [0, 1], [-2.5, 0]);
  const subOp = interpolate(frame, [14, 26], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const subY = interpolate(frame, [14, 26], [26, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <AbsoluteFill style={{ opacity, justifyContent: 'flex-start', paddingTop: 640 }}>
      <div
        style={{
          fontFamily: FONTS.archivo,
          fontSize: 132,
          lineHeight: 0.98,
          color: '#fff',
          textAlign: 'center',
          letterSpacing: -2,
          textShadow: SHADOW,
          transform: `scale(${scale}) rotate(${rot}deg)`,
        }}
      >
        ONE
        <br />
        <span style={{ color: GOLD }}>BLACK HOLE.</span>
      </div>
      <div
        style={{
          fontFamily: FONTS.inter,
          fontWeight: 700,
          fontSize: 52,
          color: '#fff',
          textAlign: 'center',
          marginTop: 44,
          opacity: subOp,
          transform: `translateY(${subY}px)`,
          textShadow: SHADOW,
          letterSpacing: 0.5,
        }}
      >
        20 seconds — watch the light bend
      </div>
    </AbsoluteFill>
  );
};

/* --------------- Scene 2 — explain (word stagger, clean) --------------- */
const Explain: React.FC<{ dur: number }> = ({ dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(dur);
  const line1 = ['Light', 'from', 'the', 'disk', 'bends'];
  const line2 = ['up', 'and', 'over', 'the', 'hole', '—'];
  const emph = spring({ frame: frame - 48, fps, config: { damping: 10, stiffness: 210, mass: 0.85 } });
  const emphScale = interpolate(emph, [0, 1], [0.55, 1]);

  const word = (text: string, i: number, base: number) => {
    const d = base + i * 2.5;
    const o = interpolate(frame, [d, d + 8], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    const y = interpolate(frame, [d, d + 8], [30, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    return (
      <span key={text + i} style={{ display: 'inline-block', opacity: o, transform: `translateY(${y}px)`, marginRight: 16 }}>
        {text}
      </span>
    );
  };

  return (
    <AbsoluteFill style={{ opacity, justifyContent: 'flex-end', paddingBottom: 480 }}>
      <div style={{ fontFamily: FONTS.inter, fontWeight: 400, fontSize: 58, color: '#fff', textAlign: 'center', textShadow: SHADOW, lineHeight: 1.35 }}>
        <div>{line1.map((w, i) => word(w, i, 6))}</div>
        <div>{line2.map((w, i) => word(w, i, 20))}</div>
      </div>
      <div
        style={{
          fontFamily: FONTS.archivo,
          fontSize: 74,
          color: GOLD,
          textAlign: 'center',
          marginTop: 26,
          textShadow: SHADOW,
          transform: `scale(${emphScale})`,
          opacity: frame >= 48 ? 1 : 0,
        }}
      >
        that&apos;s REAL lensing.
      </div>
    </AbsoluteFill>
  );
};

/* -------------- Scene 3 — credit (Bebas Neue slam, gold) -------------- */
const Credit: React.FC<{ dur: number }> = ({ dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(dur);
  const kick = interpolate(frame, [0, 14], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const kickTrack = interpolate(frame, [0, 14], [26, 8], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const s = spring({ frame: frame - 8, fps, config: { damping: 10, stiffness: 200, mass: 0.9 } });
  const scale = interpolate(s, [0, 1], [1.45, 1]);

  return (
    <AbsoluteFill style={{ opacity, justifyContent: 'flex-start', paddingTop: 700 }}>
      <div
        style={{
          fontFamily: FONTS.inter,
          fontWeight: 900,
          fontSize: 46,
          color: '#fff',
          textAlign: 'center',
          letterSpacing: kickTrack,
          opacity: kick,
          textShadow: SHADOW,
        }}
      >
        MADE BY
      </div>
      <div
        style={{
          fontFamily: FONTS.bebas,
          fontSize: 150,
          color: GOLD,
          textAlign: 'center',
          marginTop: 14,
          transform: `scale(${scale})`,
          textShadow: `${SHADOW}, 0 0 60px rgba(245,192,0,0.45)`,
          letterSpacing: 2,
        }}
      >
        CLAUDE OPUS 5.6
      </div>
    </AbsoluteFill>
  );
};

/* ------------ Scene 4 — blender + no-MCP (mixed expression) ------------ */
const Blender: React.FC<{ dur: number }> = ({ dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(dur);

  const s1 = spring({ frame, fps, config: { damping: 13, stiffness: 170, mass: 0.9 } });
  const slideX = interpolate(s1, [0, 1], [-260, 0]);

  // marker line wipes on like a hand-written stroke
  const wipe = interpolate(frame, [26, 44], [100, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const wob = Math.sin(frame / 6) * (frame > 44 ? 0.7 : 0);

  // hand-drawn arrow draws itself toward the marker line
  const draw = interpolate(frame, [40, 62], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <AbsoluteFill style={{ opacity, justifyContent: 'flex-end', paddingBottom: 500 }}>
      <div
        style={{
          fontFamily: FONTS.bebas,
          fontSize: 128,
          color: '#fff',
          textAlign: 'center',
          transform: `translateX(${slideX}px)`,
          textShadow: SHADOW,
          letterSpacing: 2,
        }}
      >
        FULLY IN BLENDER
      </div>
      <div style={{ position: 'relative', marginTop: 40, alignSelf: 'center' }}>
        <svg width="240" height="150" viewBox="0 0 240 150" style={{ position: 'absolute', left: -215, top: -46 }}>
          <path
            d="M18 132 C 60 128, 118 110, 150 66 M150 66 L 132 74 M150 66 L 148 86"
            fill="none"
            stroke={GOLD}
            strokeWidth="9"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeDasharray="1"
            pathLength={1}
            strokeDashoffset={draw}
          />
        </svg>
        <div
          style={{
            fontFamily: FONTS.marker,
            fontSize: 88,
            color: GOLD,
            transform: `rotate(${-5 + wob}deg)`,
            textShadow: SHADOW,
            clipPath: `inset(0 ${wipe}% 0 0)`,
            whiteSpace: 'nowrap',
            padding: '0 30px',
          }}
        >
          no MCP needed!
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ------------------ Scene 5 — CTA (comment the link) ------------------ */
const Cta: React.FC<{ dur: number }> = ({ dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const opacity = useSceneFade(dur);

  const headOp = interpolate(frame, [0, 12], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const headY = interpolate(frame, [0, 12], [-40, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const box = spring({ frame: frame - 8, fps, config: { damping: 9, stiffness: 220, mass: 0.8 } });
  const boxScale = interpolate(box, [0, 1], [0.5, 1]);
  const pulse = 1 + 0.035 * Math.sin((frame / fps) * Math.PI * 2 * 1.35);

  const subOp = interpolate(frame, [26, 40], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  const bub = spring({ frame: frame - 24, fps, config: { damping: 10, stiffness: 240, mass: 0.7 } });
  const bubScale = interpolate(bub, [0, 1], [0, 1]);
  const dot = (i: number) => (frame > 34 && (Math.floor(frame / 5) % 3) === i ? 1 : 0.28);

  return (
    <AbsoluteFill style={{ opacity, justifyContent: 'flex-start', paddingTop: 720, alignItems: 'center' }}>
      <div
        style={{
          fontFamily: FONTS.inter,
          fontWeight: 900,
          fontSize: 60,
          color: '#fff',
          letterSpacing: 10,
          opacity: headOp,
          transform: `translateY(${headY}px)`,
          textShadow: SHADOW,
        }}
      >
        COMMENT
      </div>

      <div style={{ position: 'relative', marginTop: 34 }}>
        <div
          style={{
            border: `7px solid ${GOLD}`,
            borderRadius: 34,
            padding: '6px 46px 14px',
            transform: `scale(${boxScale * pulse})`,
            boxShadow: '0 0 70px rgba(245,192,0,0.35), inset 0 0 40px rgba(245,192,0,0.12)',
            backgroundColor: 'rgba(8,8,10,0.55)',
          }}
        >
          <span style={{ fontFamily: FONTS.bebas, fontSize: 176, color: GOLD, letterSpacing: 3, lineHeight: 1, display: 'block', textShadow: SHADOW }}>
            &apos;LINK&apos;
          </span>
        </div>

        {/* comment bubble */}
        <svg width="150" height="150" viewBox="0 0 150 150" style={{ position: 'absolute', right: -138, top: -116, transform: `rotate(10deg) scale(${bubScale})` }}>
          <path
            d="M20 22 h110 a16 16 0 0 1 16 16 v56 a16 16 0 0 1 -16 16 h-58 l-30 26 v-26 h-22 a16 16 0 0 1 -16 -16 v-56 a16 16 0 0 1 16 -16 z"
            fill="#101014"
            stroke="#fff"
            strokeWidth="7"
          />
          {[46, 75, 104].map((cx, i) => (
            <circle key={cx} cx={cx} cy={66} r="9" fill="#fff" opacity={dot(i)} />
          ))}
        </svg>
      </div>

      <div
        style={{
          fontFamily: FONTS.inter,
          fontWeight: 700,
          fontSize: 54,
          color: '#fff',
          marginTop: 44,
          opacity: subOp,
          textShadow: SHADOW,
          letterSpacing: 2,
        }}
      >
        TO GET THE LINK
      </div>
    </AbsoluteFill>
  );
};

/* ---------------------------- scene assembly ---------------------------- */
export const Captions: React.FC = () => {
  return (
    <AbsoluteFill>
      <Sequence from={SCENES[0].from} durationInFrames={SCENES[0].dur} name="hook">
        <Hook dur={SCENES[0].dur} />
      </Sequence>
      <Sequence from={SCENES[1].from} durationInFrames={SCENES[1].dur} name="explain">
        <Explain dur={SCENES[1].dur} />
      </Sequence>
      <Sequence from={SCENES[2].from} durationInFrames={SCENES[2].dur} name="credit">
        <Credit dur={SCENES[2].dur} />
      </Sequence>
      <Sequence from={SCENES[3].from} durationInFrames={SCENES[3].dur} name="blender">
        <Blender dur={SCENES[3].dur} />
      </Sequence>
      <Sequence from={SCENES[4].from} durationInFrames={SCENES[4].dur} name="cta">
        <Cta dur={SCENES[4].dur} />
      </Sequence>
    </AbsoluteFill>
  );
};

// revision: CI preview-probe loop (stills + ffprobe committed back per run)
