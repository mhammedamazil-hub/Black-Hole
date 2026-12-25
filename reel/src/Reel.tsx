import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { drawFrame, initGL, type GLState } from './blackhole';
import { Captions, fontReady, FONTS } from './captions';

const GRADE =
  'linear-gradient(180deg, rgba(0,0,0,0.52) 0%, rgba(0,0,0,0.0) 26%, rgba(0,0,0,0.0) 60%, rgba(0,0,0,0.58) 100%)';
const VIGNETTE =
  'radial-gradient(ellipse at center, rgba(0,0,0,0) 52%, rgba(0,0,0,0.55) 100%)';

const STEPS = 110; // ray-march quality for the final render

export const Reel: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const glState = useRef<GLState | null>(null);
  const [glOk, setGlOk] = useState<boolean | null>(null);

  // Hold the render until every caption font is loaded.
  const [fontHandle] = useState(() => delayRender('load-caption-fonts'));
  useEffect(() => {
    let done = false;
    const finish = () => {
      if (!done) {
        done = true;
        continueRender(fontHandle);
      }
    };
    fontReady.then(finish).catch(finish);
    const t = setTimeout(finish, 25000); // safety net
    return () => clearTimeout(t);
  }, [fontHandle]);

  // Draw the black hole synchronously before each frame is captured.
  useLayoutEffect(() => {
    const c = canvasRef.current;
    if (!c) return;
    if (!glState.current) glState.current = initGL(c);
    if (glState.current) {
      drawFrame(glState.current, c.width, c.height, frame / fps, STEPS);
      if (glOk === null) setGlOk(true);
    } else if (glOk === null) {
      setGlOk(false);
    }
  }, [frame, fps, glOk]);

  return (
    <AbsoluteFill style={{ backgroundColor: '#000' }}>
      <canvas
        ref={canvasRef}
        width={1080}
        height={1920}
        style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}
      />
      {glOk === false && (
        <AbsoluteFill
          style={{
            justifyContent: 'center',
            alignItems: 'center',
            backgroundColor: '#160a0a',
          }}
        >
          <div style={{ fontFamily: FONTS.inter, fontWeight: 900, fontSize: 64, color: '#ff6b6b', textAlign: 'center', padding: 60 }}>
            WebGL2 failed — the black hole cannot render on this machine.
          </div>
        </AbsoluteFill>
      )}
      <Captions />
      <AbsoluteFill style={{ background: GRADE, pointerEvents: 'none' }} />
      <AbsoluteFill style={{ background: VIGNETTE, pointerEvents: 'none' }} />
    </AbsoluteFill>
  );
};
