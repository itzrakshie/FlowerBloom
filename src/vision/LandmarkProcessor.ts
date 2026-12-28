import { CONFIG } from '../core/Config';

export interface Point { x: number; y: number }
export interface Size { width: number; height: number }
export interface TrackedHand { id: number; points: Point[]; seenAt: number }
export const FINGERTIPS = [4, 8, 12, 16, 20] as const;

class OneEuro {
  private value?: number;
  private speed = 0;
  filter(x: number, dt: number): number {
    if (this.value === undefined) return (this.value = x);
    const alpha = (cutoff: number) => 1 / (1 + 1 / (2 * Math.PI * cutoff * dt));
    const { minCutoff, beta, dCutoff } = CONFIG.smoothing;
    this.speed += alpha(dCutoff) * ((x - this.value) / dt - this.speed);
    this.value += alpha(minCutoff + beta * Math.abs(this.speed)) * (x - this.value);
    return this.value;
  }
}

interface Slot { hand: TrackedHand; filters: OneEuro[] }

export class LandmarkProcessor {
  private slots: Slot[] = [];
  private nextId = 0;

  /** Maps normalized camera points to mirrored screen pixels, matching object-fit: cover. */
  process(raw: { x: number; y: number }[][], video: Size, view: Size, now: number): TrackedHand[] {
    const scale = Math.max(view.width / video.width, view.height / video.height);
    const w = video.width * scale, h = video.height * scale;
    const offX = (view.width - w) / 2, offY = (view.height - h) / 2;
    const free = new Set(this.slots);

    for (const landmarks of raw) {
      const points = landmarks.map((p) => ({ x: offX + (1 - p.x) * w, y: offY + p.y * h }));
      // Keep identity by matching the nearest previous wrist.
      let slot: Slot | undefined;
      let best = view.width * 0.25;
      for (const s of free) {
        const d = Math.hypot(s.hand.points[0].x - points[0].x, s.hand.points[0].y - points[0].y);
        if (d < best) { best = d; slot = s; }
      }
      if (slot) free.delete(slot);
      else {
        slot = { hand: { id: this.nextId++, points, seenAt: now }, filters: Array.from({ length: 42 }, () => new OneEuro()) };
        this.slots.push(slot);
      }
      const dt = Math.max((now - slot.hand.seenAt) / 1000, 1 / 60);
      const { filters } = slot;
      slot.hand.points = points.map((p, i) => ({ x: filters[i * 2].filter(p.x, dt), y: filters[i * 2 + 1].filter(p.y, dt) }));
      slot.hand.seenAt = now;
    }
    this.slots = this.slots
      .filter((s) => now - s.hand.seenAt <= CONFIG.lostHandGraceMs)
      .sort((a, b) => b.hand.seenAt - a.hand.seenAt)
      .slice(0, CONFIG.hands);
    return this.slots.map((s) => s.hand);
  }

  reset(): void { this.slots = []; }
}
