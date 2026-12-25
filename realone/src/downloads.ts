import { strToU8, zipSync, type Zippable } from 'fflate';
import plate from '../skill/gargantua-blackhole/plates/cycles.mp4';

// Read the same sources used for the render so the downloadable copy cannot go stale.
const sources = import.meta.glob<string>([
  '../skill/gargantua-blackhole/SKILL.md',
  '../skill/gargantua-blackhole/requirements.txt',
  '../skill/gargantua-blackhole/scripts/*.py',
  '../skill/gargantua-blackhole/references/*.md',
], {
  eager: true,
  query: '?raw',
  import: 'default',
});

function save(file: Blob, name: string) {
  const url = URL.createObjectURL(file);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = name;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 30_000);
}

export async function saveSkill() {
  const files: Zippable = {};
  for (const [path, source] of Object.entries(sources)) {
    files[path.replace('../skill/', '')] = strToU8(source);
  }
  const response = await fetch(plate);
  if (!response.ok) throw new Error('Could not read the Cycles plate');
  files['gargantua-blackhole/plates/cycles.mp4'] = [new Uint8Array(await response.arrayBuffer()), { level: 0 }];
  const archive = zipSync(files, { level: 6 });
  save(new Blob([archive], { type: 'application/zip' }), 'gargantua-blackhole-skill.zip');
}

export async function saveFrame(video: HTMLVideoElement) {
  const canvas = document.createElement('canvas');
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  const number = Math.min(120, Math.floor(video.currentTime * 24 + 0.001) + 1);
  const ctx = canvas.getContext('2d');
  if (!ctx || !video.videoWidth) throw new Error('Frame unavailable');
  ctx.drawImage(video, 0, 0);
  const frame = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/png'));
  if (!frame) throw new Error('Frame unavailable');
  save(frame, `gargantua-${String(number).padStart(3, '0')}.png`);
}