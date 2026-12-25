"""Render finished frames from the included Cycles plate and encode using FFmpeg."""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import shutil
import subprocess

import cv2

from detail import Look, Shot


ROOT = Path(__file__).resolve().parents[1]
FPS = 24
FRAMES = 5 * FPS


def load_frames(path):
    if not path.exists():
        raise FileNotFoundError(f'Plate not found: {path}')
    video = None if path.is_dir() else cv2.VideoCapture(str(path))
    frames = []
    try:
        for i in range(1, FRAMES + 1):
            bgr = (video.read()[1] if video is not None
                   else cv2.imread(str(path / f'f_{i:04d}.png')))
            if bgr is None:
                raise ValueError(f'Missing plate frame {i} in {path}')
            h, w = bgr.shape[:2]
            if 16 * h != 9 * w:
                raise ValueError('The Cycles plate must be 16:9 and uncropped')
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            frames.append(cv2.resize(gray, (640, 360), interpolation=cv2.INTER_AREA))
    finally:
        if video is not None:
            video.release()
    return frames


def frame(shot, plate, i, loop=True):
    if not loop:
        return shot.render(plate[i], i, FRAMES)

    # Overlap only the ends of the flow. Both phases share an optical center
    # and magnification so the photon rim never doubles during the handoff.
    overlap = 18
    travel = FRAMES - overlap
    position = overlap + travel * i / FRAMES
    focus = 1 + 0.012 * math.sin(math.pi * i / FRAMES) ** 2

    def at(t):
        n = int(t)
        weight = t - n
        image = cv2.addWeighted(plate[n], 1 - weight, plate[min(n + 1, FRAMES - 1)], weight, 0)
        return shot.render(image, t, FRAMES, focus)

    current = at(position)
    if position <= travel:
        return current
    w = (position - travel) / overlap
    w = w * w * (3 - 2 * w)
    return cv2.addWeighted(current, 1 - w, at(position - travel), w, 0)


def export(shot, plate, args):
    width, height = shot.width, shot.height
    tmp = args.out.with_name(args.out.stem + '.partial.mp4')
    command = [
        'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y',
        '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', f'{width}x{height}',
        '-framerate', str(FPS), '-i', 'pipe:0', '-an', '-frames:v', str(FRAMES),
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', str(args.crf), '-pix_fmt', 'yuv420p',
        '-g', str(FPS), '-movflags', '+faststart', str(tmp),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as ffmpeg:
        for i in range(FRAMES):
            rgb = frame(shot, plate, i, not args.no_loop)
            ffmpeg.stdin.write(rgb.tobytes())
            print(f'Frame {i + 1:3}/{FRAMES}', flush=True)
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError('FFmpeg failed to encode the film')
    result = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames',
        '-show_entries', 'stream=width,height,nb_read_frames,avg_frame_rate,pix_fmt,duration',
        '-of', 'json', str(tmp),
    ]))['streams'][0]
    expected = {'width': width, 'height': height, 'nb_read_frames': str(FRAMES),
                'avg_frame_rate': f'{FPS}/1', 'pix_fmt': 'yuv420p'}
    if any(result[k] != v for k, v in expected.items()) or abs(float(result['duration']) - 5) > 1e-5:
        raise RuntimeError(f'Unexpected output: {result}')
    tmp.replace(args.out)
    print(f'Verified {args.out}: {result}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plate', type=Path, default=ROOT / 'plates' / 'cycles.mp4',
                   help='Cycles clip or directory containing f_0001.png through f_0120.png')
    p.add_argument('--out', type=Path, default=Path('gargantua.mp4'))
    p.add_argument('--width', type=int, default=1920)
    p.add_argument('--still', type=int, metavar='FRAME', help='Save one PNG/JPEG instead of an MP4')
    p.add_argument('--overscan', action='store_true', help='Extend the sky around a still for a responsive viewer')
    p.add_argument('--crf', type=int, default=15, help='libx264 constant rate factor')
    p.add_argument('--no-loop', action='store_true', help='One continuous, one-way push-in')
    defaults = asdict(Look())
    for opt, value in defaults.items():
        p.add_argument(f'--{opt}', type=float, default=value, help=f'{opt} multiplier (default {value})')
    args = p.parse_args()
    if args.width < 320 or args.width % 32:
        p.error('Choose a width divisible by 32 and at least 320 (e.g. 640, 1280 or 1920)')
    if args.overscan and not args.still:
        p.error('--overscan is a still-only operation')
    if args.still is not None:
        if not 1 <= args.still <= FRAMES or args.out.suffix.lower() not in ['.jpg', '.jpeg', '.png']:
            p.error('--still needs a frame from 1 to 120 and --out FILE.png or FILE.jpg')
    elif args.out.suffix.lower() != '.mp4' or not 0 <= args.crf <= 51:
        p.error('Use --out FILE.mp4 and a CRF between 0 and 51')
    elif not (shutil.which('ffmpeg') and shutil.which('ffprobe')):
        p.error('Both ffmpeg and ffprobe are required on PATH')
    if args.out.resolve() == args.plate.resolve():
        p.error('Choose an output path other than the source plate')
    if any(not 0 <= getattr(args, key) <= 3 for key in defaults):
        p.error('Choose multipliers from 0 to 3')
    cv2.setNumThreads(2)
    config = Look(**{key: getattr(args, key) for key in defaults})
    plate = load_frames(args.plate)
    shot = Shot(args.width, config, args.overscan)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.still is None:
        export(shot, plate, args)
    else:
        rgb = frame(shot, plate, args.still - 1, not args.no_loop)
        options = [cv2.IMWRITE_JPEG_QUALITY, 88] if args.overscan else []
        if not cv2.imwrite(str(args.out), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), options):
            raise OSError(f'Cannot write {args.out}')


if __name__ == '__main__':
    main()