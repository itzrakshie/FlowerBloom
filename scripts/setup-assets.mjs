// Copies the MediaPipe WASM and downloads the hand model once, so the app runs locally.
import { cp, mkdir, access, writeFile } from 'node:fs/promises';
const MODEL = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task';
await mkdir('public/models', { recursive: true });
await cp('node_modules/@mediapipe/tasks-vision/wasm', 'public/wasm', { recursive: true });
const out = 'public/models/hand_landmarker.task';
try { await access(out); } catch {
  const res = await fetch(MODEL);
  if (!res.ok) throw new Error(`Model download failed: ${res.status}`);
  await writeFile(out, Buffer.from(await res.arrayBuffer()));
  console.log('Hand model downloaded');
}
