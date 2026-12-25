export type EasePreset = {
  id: string;
  name: string;
  pts?: { x: number; y: number }[];
  bez?: number[];
};
export declare function cubicBezier(x1: number, y1: number, x2: number, y2: number): (x: number) => number;
export declare function bezierPoints(bez: number[]): { x: number; y: number }[];
export declare function sampleCurve(points: { x: number; y: number }[], N?: number): number[];
export declare const EASE_PRESETS: EasePreset[];
export declare function presetPoints(preset: EasePreset): { x: number; y: number }[];
