export type Bezier = [number, number, number, number];

export type Keyframe = {
  id: string;
  t: number;
  cx: number;
  cy: number;
  z: number;
};

export type Cam = { cx: number; cy: number; z: number };

export declare const CLIP_DURATION: number;

export declare function defaultKeyframes(): Keyframe[];
export declare function defaultSegments(): Bezier[];
export declare function clamp(v: number, lo: number, hi: number): number;
export declare function clampCam(cx: number, cy: number, z: number): Cam;
export declare function segmentAt(kfs: Keyframe[], t: number): number;
export declare function cameraAt(kfs: Keyframe[], eases: Bezier[], t: number): Cam;
export declare function insertKeyframe(
  kfs: Keyframe[],
  eases: Bezier[],
  t: number,
  id: string,
): { kfs: Keyframe[]; eases: Bezier[]; kf: Keyframe } | null;
export declare function removeKeyframe(
  kfs: Keyframe[],
  eases: Bezier[],
  id: string,
): { kfs: Keyframe[]; eases: Bezier[]; index: number } | null;
export declare function isIdentity(kfs: Keyframe[]): boolean;
export declare function previewTransform(
  cam: Cam,
  rect: { width: number; height: number },
  videoW: number,
  videoH: number,
  posX?: number,
): string;
export declare function drawFrame(
  ctx: CanvasRenderingContext2D,
  video: CanvasImageSource,
  cam: Cam,
  w: number,
  h: number,
): void;
