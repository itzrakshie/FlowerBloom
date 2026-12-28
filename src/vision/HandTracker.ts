import { FilesetResolver, HandLandmarker, type NormalizedLandmark } from '@mediapipe/tasks-vision';
import { CONFIG } from '../core/Config';

type Listener = (hands: NormalizedLandmark[][], timeMs: number) => void;

export class HandTracker {
  private landmarker?: HandLandmarker;
  private stream?: MediaStream;
  private frame = 0;
  private lastVideoTime = -1;

  constructor(private video: HTMLVideoElement) {}

  async start(onHands: Listener, onError: (e: unknown) => void): Promise<void> {
    this.stop();
    this.stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: CONFIG.camera.width }, height: { ideal: CONFIG.camera.height }, facingMode: 'user' },
    });
    this.stream.getVideoTracks()[0].addEventListener('ended', () => onError(new Error('Camera disconnected')));
    this.video.srcObject = this.stream;
    await this.video.play();
    this.landmarker ??= await this.createLandmarker();

    // Runs once per new camera frame, separate from the render loop.
    const detect = () => {
      try {
        if (this.video.currentTime !== this.lastVideoTime) {
          this.lastVideoTime = this.video.currentTime;
          const now = performance.now();
          onHands(this.landmarker!.detectForVideo(this.video, now).landmarks, now);
        }
        this.frame = this.video.requestVideoFrameCallback(detect);
      } catch (error) { onError(error); }
    };
    this.frame = this.video.requestVideoFrameCallback(detect);
  }

  stop(): void {
    this.video.cancelVideoFrameCallback(this.frame);
    this.stream?.getTracks().forEach((t) => t.stop());
    this.video.srcObject = null;
    this.lastVideoTime = -1;
  }

  private async createLandmarker(): Promise<HandLandmarker> {
    const files = await FilesetResolver.forVisionTasks(CONFIG.wasmPath);
    const create = (delegate: 'GPU' | 'CPU') => HandLandmarker.createFromOptions(files, {
      baseOptions: { modelAssetPath: CONFIG.modelPath, delegate },
      runningMode: 'VIDEO',
      numHands: CONFIG.hands,
    });
    return create('GPU').catch(() => create('CPU'));
  }
}
