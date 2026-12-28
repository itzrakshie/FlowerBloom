/** Records the mirrored camera plus flowers as a 9:16 clip (centre crop). */
export class Recorder {
  private canvas = Object.assign(document.createElement('canvas'), { width: 1080, height: 1920 });
  private ctx = this.canvas.getContext('2d')!;
  private media?: MediaRecorder;

  constructor(private video: HTMLVideoElement, private overlay: HTMLCanvasElement, private hud: HTMLCanvasElement) {}

  get active(): boolean { return this.media?.state === 'recording'; }

  toggle(): void {
    if (this.active) { this.media!.stop(); return; }
    const type = ['video/mp4;codecs=avc1', 'video/webm'].find((t) => MediaRecorder.isTypeSupported(t))!;
    const chunks: Blob[] = [];
    this.media = new MediaRecorder(this.canvas.captureStream(30), { mimeType: type, videoBitsPerSecond: 12e6 });
    this.media.ondataavailable = (e) => chunks.push(e.data);
    this.media.onstop = () => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(chunks, { type }));
      a.download = `bloom-garden.${type.includes('mp4') ? 'mp4' : 'webm'}`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 10000);
    };
    this.media.start();
  }

  /** Call straight after the WebGL render, in the same frame. */
  draw(): void {
    if (!this.active) return;
    const { ctx } = this;
    const scale = Math.max(innerWidth / this.video.videoWidth, innerHeight / this.video.videoHeight);
    const vw = this.video.videoWidth * scale, vh = this.video.videoHeight * scale;
    const cw = Math.min(innerWidth, innerHeight * 9 / 16), ch = cw * 16 / 9;
    const k = 1080 / cw;
    ctx.setTransform(k, 0, 0, k, -(innerWidth - cw) / 2 * k, -(innerHeight - ch) / 2 * k);
    ctx.save();
    ctx.translate(innerWidth, 0);
    ctx.scale(-1, 1);
    ctx.drawImage(this.video, (innerWidth - vw) / 2, (innerHeight - vh) / 2, vw, vh);
    ctx.restore();
    ctx.drawImage(this.overlay, 0, 0, innerWidth, innerHeight);
    ctx.drawImage(this.hud, 0, 0, innerWidth, innerHeight);
  }
}
