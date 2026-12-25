import { useEffect, useRef, useState } from 'react';
import {
  ChevronDown, Columns2, Download, FileArchive, Film, Image, Info, Pause, Play, X,
} from 'lucide-react';
import Compare from './Compare';
import CameraPanel from './CameraPanel';
import Transport, { DURATION, FPS } from './Transport';
import { saveFrame, saveSkill } from './downloads';
import film from './assets/blackhole.mp4';
import fallback from './assets/blackhole.webm';
import poster from './assets/poster.jpg';

function OrbitMark() {
  return (
    <svg viewBox="0 0 60 46" className="orbit-mark" fill="none" aria-hidden="true">
      <g transform="rotate(-20 30 23)" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
        <path d="M2 23C16 23 13 5 30 5s14 18 28 18" />
        <path d="M6 23C19 23 17 9 30 9s11 14 24 14" />
        <path d="M15 23c6 0 7-10 15-10s9 10 15 10" />
        <path d="M13 25a17 17 0 0 0 34 0M17 25a13 13 0 0 0 26 0M21 25a9 9 0 0 0 18 0" />
        <path d="M1 23h58" strokeWidth="2.6" />
      </g>
    </svg>
  );
}

type Menu = 'downloads' | 'speed' | 'source' | null;

export default function App() {
  const viewer = useRef<HTMLElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const info = useRef<HTMLDialogElement>(null);
  const resumeAfterInfo = useRef(false);
  const resumeAfterCompare = useRef(false);
  const [playing, setPlaying] = useState(false);
  const [loop, setLoop] = useState(true);
  const [comparing, setComparing] = useState(false);
  const [source, setSource] = useState(0);
  const [full, setFull] = useState(false);
  const [idle, setIdle] = useState(false);
  const [menu, setMenu] = useState<Menu>(null);
  const [feedback, setFeedback] = useState<'play' | 'pause' | null>(null);
  const [notice, setNotice] = useState('');
  const [reducedMotion] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  function play() {
    void video.current?.play().catch(error => {
      if (error.name !== 'AbortError') setNotice('Playback unavailable. Download the MP4 to watch it locally.');
    });
  }

  function togglePlay(showFeedback = false) {
    const player = video.current!;
    if (showFeedback) setFeedback(player.paused ? 'play' : 'pause');
    resumeAfterCompare.current = false;
    if (player.paused) play();
    else player.pause();
  }

  function step(offset: number) {
    const player = video.current!;
    resumeAfterCompare.current = false;
    player.pause();
    const next = Math.floor(player.currentTime * FPS + 0.001) + offset;
    const index = Math.max(0, Math.min(DURATION * FPS - 1, next));
    // Seek just inside the new frame, not to a timestamp rounded down by the browser.
    player.currentTime = (index + 0.001) / FPS;
  }

  function toggleComparison() {
    const player = video.current!;
    setMenu(null);
    if (!comparing) {
      resumeAfterCompare.current = !player.paused;
      player.pause();
    } else if (resumeAfterCompare.current) play();
    setComparing(!comparing);
  }

  function openInfo() {
    setMenu(null);
    resumeAfterInfo.current = !video.current!.paused;
    video.current!.pause();
    info.current?.showModal();
  }

  async function download(type: 'skill' | 'frame') {
    setMenu(null);
    try {
      if (type === 'skill') await saveSkill();
      else await saveFrame(video.current!);
    } catch {
      setNotice('Download failed. Please try again.');
    }
  }

  async function toggleFullscreen() {
    setMenu(null);
    if (document.fullscreenElement) {
      await document.exitFullscreen();
    } else if (full) {
      setFull(false);
    } else {
      try {
        await viewer.current!.requestFullscreen();
      } catch {
        // Some embedded browsers only allow a theater view inside the tab.
        setFull(true);
      }
    }
  }

  useEffect(() => {
    const onChange = () => setFull(Boolean(document.fullscreenElement));
    document.addEventListener('fullscreenchange', onChange);
    return () => document.removeEventListener('fullscreenchange', onChange);
  }, []);

  useEffect(() => {
    setIdle(false);
    if (!full || !playing || comparing || menu) return;
    let timer: number;
    const wake = () => {
      window.clearTimeout(timer);
      setIdle(false);
      timer = window.setTimeout(() => setIdle(true), 2200);
    };
    const events = ['pointermove', 'pointerdown', 'keydown', 'focusin'];
    events.forEach(event => window.addEventListener(event, wake));
    wake();
    return () => {
      window.clearTimeout(timer);
      events.forEach(event => window.removeEventListener(event, wake));
    };
  }, [full, playing, comparing, menu]);

  useEffect(() => {
    if (!notice) return;
    const id = window.setTimeout(() => setNotice(''), 3500);
    return () => window.clearTimeout(id);
  }, [notice]);

  useEffect(() => {
    function closeOutside(event: Event) {
      if (menu && !(event.target as Element).closest(`[data-menu="${menu}"]`)) setMenu(null);
    }
    function onKey(event: KeyboardEvent) {
      if (info.current?.open || event.altKey || event.metaKey || event.ctrlKey) return;
      const target = event.target as Element;
      if (event.key === 'Escape') {
        if (menu) {
          document.querySelector<HTMLButtonElement>(`[data-menu="${menu}"] > button`)?.focus();
          setMenu(null);
        } else if (comparing) toggleComparison();
        else if (!document.fullscreenElement) setFull(false);
        return;
      }
      if (event.code === 'Space' && !target.closest('button, a')) {
        event.preventDefault();
        togglePlay(true);
      }
      if (!target.matches('input') && ['ArrowLeft', 'ArrowRight'].includes(event.key)) {
        event.preventDefault();
        step(event.key === 'ArrowLeft' ? -1 : 1);
      }
      if (event.repeat) return;
      if (event.code === 'KeyF') void toggleFullscreen();
      if (event.code === 'KeyC') toggleComparison();
      if (event.code === 'KeyL') setLoop(value => !value);
      if (event.code === 'KeyI') openInfo();
    }
    document.addEventListener('pointerdown', closeOutside);
    document.addEventListener('focusin', closeOutside);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('pointerdown', closeOutside);
      document.removeEventListener('focusin', closeOutside);
      document.removeEventListener('keydown', onKey);
    };
  });

  return (
    <main ref={viewer} className={`viewer relative isolate overflow-hidden${full ? ' full' : ''}${idle ? ' idle' : ''}${comparing ? ' comparing' : ''}`}>
      <section className="stage" aria-label="Gargantua video player">
        <video
          ref={video} className="media" poster={poster} muted autoPlay={!reducedMotion}
          playsInline loop={loop} preload="auto" disablePictureInPicture
          onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)}
          aria-label="Gargantua, a glowing accretion disk flowing around a black hole"
        >
          <source src={film} type="video/mp4" />
          <source src={fallback} type="video/webm" />
        </video>
        {comparing ? (
          <Compare selected={source} onSelect={setSource} open={menu === 'source'} onOpen={open => setMenu(open ? 'source' : null)} />
        ) : (
          <button className="film-toggle absolute inset-0" tabIndex={-1} aria-label="Toggle video playback" onClick={() => togglePlay(true)} />
        )}
        {feedback && (
          <div className="action-flash" key={feedback} onAnimationEnd={() => setFeedback(null)}>
            {feedback === 'play' ? <Play fill="currentColor" /> : <Pause fill="currentColor" />}
          </div>
        )}
      </section>

      <header className="masthead chrome flex items-center justify-between">
        <div className="identity flex items-center">
          <OrbitMark />
          <h1>Gargantua</h1>
          <button className="info-toggle icon-button" type="button" onClick={openInfo} aria-label="Render details" title="Render details (I)"><Info size={17} /></button>
        </div>
        <div className="header-actions flex items-center">
          <button type="button" title="Compare with a reference (C)" aria-label={comparing ? 'Close comparison' : 'Compare'} aria-pressed={comparing} className="action glass compare-trigger" onClick={toggleComparison}>
            {comparing ? <X size={17} /> : <Columns2 size={17} />}
            <span>{comparing ? 'Close' : 'Compare'}</span>
          </button>
          <CameraPanel video={video} />
          <div className="relative" data-menu="downloads">
            <button type="button" className="action download-trigger" aria-label="Download" aria-expanded={menu === 'downloads'} onClick={() => setMenu(menu === 'downloads' ? null : 'downloads')}>
              <Download size={17} /> <span>Download</span> <ChevronDown size={15} />
            </button>
            {menu === 'downloads' && (
              <div className="popup downloads" aria-label="Download options">
                <a href={film} download="gargantua-1080p-24fps.mp4" onClick={() => setMenu(null)}>
                  <Film /> Video <small>MP4</small>
                </a>
                <button type="button" onClick={() => download('frame')}><Image /> Current frame <small>PNG</small></button>
                <button type="button" onClick={() => download('skill')}><FileArchive /> Blender skill <small>ZIP</small></button>
              </div>
            )}
          </div>
        </div>
      </header>

      <Transport
        video={video} playing={playing} loop={loop} full={full}
        onLoop={() => setLoop(!loop)} onStep={step} onPlay={togglePlay}
        speedOpen={menu === 'speed'} onSpeedMenu={open => setMenu(open ? 'speed' : null)}
        onFullscreen={toggleFullscreen}
      />
      {notice && <div className="notice" role="status">{notice}</div>}
      <dialog
        ref={info} aria-labelledby="info-title" className="details"
        onClick={event => { if (event.target === event.currentTarget) event.currentTarget.close(); }}
        onClose={() => { if (resumeAfterInfo.current) play(); }}
      >
        <div className="details-body">
          <div className="flex justify-between items-center">
            <span className="eyebrow">Render details</span>
            <button type="button" className="icon-button" onClick={() => info.current?.close()} aria-label="Close details"><X size={22} /></button>
          </div>
          <h2 id="info-title">Gargantua</h2>
          <p className="specs">1920 &times; 1080 <span>/</span> 24 fps <span>/</span> 5 seconds</p>
          <p>Fine threads of light trace the upper arc. The left edge breaks into smoke, and the photon ring glows where it meets the disk. Thin shadows cross the lower arc on both sides.</p>
          <p>This 1080p composite uses the original <span className="whitespace-nowrap">640 &times; 360</span> Blender Cycles animation. The lighting and lensing follow the Alaskan FX tutorial.</p>
          <button className="action download-trigger" type="button" onClick={() => download('skill')}><FileArchive size={17} /> Download Blender skill</button>
        </div>
      </dialog>
    </main>
  );
}