export const CONFIG = {
  camera: { width: 640, height: 360 },
  hands: 2,
  wasmPath: '/wasm',
  modelPath: '/models/hand_landmarker.task',
  /** One Euro filter: lower minCutoff = less jitter, higher beta = less lag */
  smoothing: { minCutoff: 1.2, beta: 0.01, dCutoff: 1 },
  lostHandGraceMs: 250,
} as const;
