import './style.css';
import { drawHud } from './scene/Hud';
import { Garden } from './scene/Garden';
import { Recorder } from './scene/Recorder';
import { HandTracker } from './vision/HandTracker';
import { LandmarkProcessor, type TrackedHand } from './vision/LandmarkProcessor';

const el = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const video = el<HTMLVideoElement>('video');
const canvas = el<HTMLCanvasElement>('overlay');
const button = el<HTMLButtonElement>('startButton');
const start = el('start'), message = el('message'), debug = el('debug');
const tracker = new HandTracker(video);
const processor = new LandmarkProcessor();
let hands: TrackedHand[] = [];
let detections = 0, renders = 0, since = performance.now(), stats = '';

function fail(error: unknown) {
  console.error(error);
  tracker.stop();
  processor.reset();
  hands = [];
  const name = error instanceof DOMException ? error.name : '';
  message.textContent =
    name === 'NotAllowedError' ? 'Camera access is blocked. Allow it from the address bar, then retry.' :
    name === 'NotFoundError' ? 'No camera found. Connect one, then retry.' :
    name === 'NotReadableError' ? 'Another app is using the camera. Close it, then retry.' :
    `Could not start tracking: ${error instanceof Error ? error.message : String(error)}`;
  button.textContent = 'Retry camera';
  button.disabled = false;
  start.hidden = false;
  debug.hidden = true;
}

button.addEventListener('click', async () => {
  button.disabled = true;
  message.textContent = 'Starting camera and hand tracking…';
  try {
    await tracker.start((raw, now) => {
      detections++;
      hands = processor.process(raw, { width: video.videoWidth, height: video.videoHeight },
        { width: innerWidth, height: innerHeight }, now);
    }, fail);
    start.hidden = true;
  } catch (error) { fail(error); }
});

const garden = new Garden(canvas);
const recorder = new Recorder(video, canvas, el<HTMLCanvasElement>('hud'));
const record = el<HTMLButtonElement>('record');
let last = performance.now(), showDebug = false;
const toggleRecord = () => {
  if (!start.hidden) return;
  recorder.toggle();
  record.textContent = recorder.active ? 'Stop and save' : 'Record';
};
record.addEventListener('click', toggleRecord);
addEventListener('keydown', (e) => {
  if (e.key === 'r') toggleRecord();
  if (e.key === 'd') showDebug = !showDebug;
  if (e.key === 'h') record.style.opacity = record.style.opacity === '0' ? '1' : '0';
});

function render(now: number) {
  const dt = Math.min((now - last) / 1000, 0.05);
  last = now;
  garden.render(hands, now / 1000, dt);
  drawHud(el<HTMLCanvasElement>('hud'), hands);
  recorder.draw();
  renders++;
  if (now - since >= 500) {
    const s = (now - since) / 1000;
    stats = `render ${Math.round(renders / s)} fps, detect ${Math.round(detections / s)} fps, hands ${hands.length}`;
    renders = detections = 0;
    since = now;
  }
  record.hidden = !start.hidden;
  debug.hidden = !start.hidden || !showDebug;
  debug.textContent = stats;
  requestAnimationFrame(render);
}
requestAnimationFrame(render);
addEventListener('pagehide', () => tracker.stop());
