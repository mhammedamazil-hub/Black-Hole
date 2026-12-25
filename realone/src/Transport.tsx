import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, RefObject } from 'react';
import { Check, ChevronDown, Maximize, Minimize, Pause, Play, Repeat, StepBack, StepForward } from 'lucide-react';

export const FPS = 24;
export const DURATION = 5;
const speeds = [0.25, 0.5, 1, 1.5, 2];

type VideoRef = RefObject<HTMLVideoElement | null>;

function time(seconds: number) {
  return `00:0${Math.floor(seconds)}`;
}

function Timeline({ video, playing }: { video: VideoRef; playing: boolean }) {
  const [now, setNow] = useState(0);
  const [preview, setPreview] = useState<number | null>(null);
  const resume = useRef(false);

  // Keep the moving playhead in sync with the video, including rate changes and looping.
  useEffect(() => {
    const film = video.current!;
    let request = 0;
    const sync = () => setNow(film.currentTime);
    const tick = () => {
      sync();
      request = requestAnimationFrame(tick);
    };
    if (playing) tick();
    else sync();
    film.addEventListener('seeking', sync);
    film.addEventListener('ended', sync);
    return () => {
      cancelAnimationFrame(request);
      film.removeEventListener('seeking', sync);
      film.removeEventListener('ended', sync);
    };
  }, [playing, video]);

  function finishSeek() {
    if (resume.current) void video.current?.play().catch(() => {});
    resume.current = false;
  }

  return (
    <div className="timeline" style={{ '--played': `${(now / DURATION) * 100}%` } as CSSProperties}>
      <div className="track"><div className="elapsed" /></div>
      {preview !== null && (
        <span className="preview-time" style={{ left: `clamp(18px, ${100 * preview}%, 100% - 18px)` }}>
          {(preview * DURATION).toFixed(2)}s
        </span>
      )}
      <input
        type="range"
        aria-label="Seek video"
        aria-valuetext={`${now.toFixed(2)} seconds of 5`}
        min={0} max={DURATION * FPS} step={1}
        value={Math.round(now * FPS)}
        onPointerDown={(event) => {
          const film = video.current!;
          resume.current = !film.paused;
          film.pause();
          event.currentTarget.setPointerCapture(event.pointerId);
        }}
        onPointerMove={(event) => {
          const rect = event.currentTarget.getBoundingClientRect();
          setPreview(Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width)));
        }}
        onPointerLeave={() => setPreview(null)}
        onLostPointerCapture={finishSeek}
        onChange={(event) => {
          const target = Math.min(DURATION, (Number(event.target.value) + 0.001) / FPS);
          video.current!.currentTime = target;
          setNow(target);
        }}
      />
      <span className="time-readout" aria-hidden="true">
        {time(now)} <span>/</span> {time(DURATION)}
        {!playing && <small>Frame {String(Math.min(FPS * DURATION, Math.floor(now * FPS + 0.001) + 1)).padStart(3, '0')}</small>}
      </span>
    </div>
  );
}

type PlayerProps = {
  video: VideoRef;
  playing: boolean;
  loop: boolean;
  full: boolean;
  speedOpen: boolean;
  onSpeedMenu: (open: boolean) => void;
  onPlay: () => void;
  onStep: (offset: number) => void;
  onLoop: () => void;
  onFullscreen: () => void;
};

export default function Transport({
  video, playing, loop, full, speedOpen, onSpeedMenu, onPlay, onStep, onLoop, onFullscreen,
}: PlayerProps) {
  const [speed, setSpeed] = useState(1);
  const playText = playing ? 'Pause' : 'Play';
  const screenText = full ? 'Exit fullscreen' : 'Enter fullscreen';
  return (
    <footer className="transport chrome" aria-label="Playback controls">
      <Timeline video={video} playing={playing} />
      <div className="transport-buttons flex items-center justify-between">
        <div className="transport-left flex items-center">
          <button type="button" onClick={onPlay} aria-label={playText} title={`${playText} (Space)`} className="icon-button play-toggle">
            {playing ? <Pause size={24} strokeWidth={1.5} fill="currentColor" /> : <Play size={24} strokeWidth={1.5} fill="currentColor" />}
          </button>
          <button type="button" onClick={() => onStep(-1)} className="icon-button frame-step" aria-label="Previous frame" title="Previous frame (Left arrow)">
            <StepBack size={19} />
          </button>
          <button type="button" onClick={() => onStep(1)} className="icon-button frame-step" aria-label="Next frame" title="Next frame (Right arrow)">
            <StepForward size={19} />
          </button>
        </div>
        <div className="transport-right flex items-center">
          <button type="button" className="icon-button repeat" aria-label="Loop" aria-pressed={loop} onClick={onLoop} title={loop ? 'Turn off looping (L)' : 'Loop video (L)'}>
            <Repeat size={20} />
          </button>
          <div className="relative" data-menu="speed">
            <button type="button" onClick={() => onSpeedMenu(!speedOpen)} aria-label={`Playback speed: ${speed}x`} title="Playback speed" aria-expanded={speedOpen} className="speed-picker">
              {speed}x <ChevronDown size={14} />
            </button>
            {speedOpen && (
              <div className="popup speed-menu" aria-label="Playback speed options">
                {speeds.map(rate => (
                  <button type="button" key={rate} aria-pressed={rate === speed} onClick={() => {
                    video.current!.playbackRate = rate;
                    setSpeed(rate);
                    onSpeedMenu(false);
                  }}>
                    {rate}x {rate === speed && <Check size={16} />}
                  </button>
                ))}
              </div>
            )}
          </div>
          <button type="button" className="icon-button fullscreen-toggle" onClick={onFullscreen} aria-label={screenText} title={`${screenText} (F)`}>
            {full ? <Minimize size={21} /> : <Maximize size={21} />}
          </button>
        </div>
      </div>
    </footer>
  );
}