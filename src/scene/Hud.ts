import type { TrackedHand } from '../vision/LandmarkProcessor';

/** Thumb-to-index line with a live grow / bloom value, as in the reference video. */
export function drawHud(canvas: HTMLCanvasElement, hands: TrackedHand[]): void {
  if (canvas.width !== innerWidth || canvas.height !== innerHeight) {
    canvas.width = innerWidth;
    canvas.height = innerHeight;
  }
  const ctx = canvas.getContext('2d')!;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.strokeStyle = ctx.fillStyle = '#fff';
  ctx.font = '18px sans-serif';
  const sorted = [...hands].sort((a, b) => a.points[0].x - b.points[0].x);
  sorted.forEach(({ points: p }, i) => {
    const t = p[4], n = p[8];
    const open = Math.hypot(t.x - n.x, t.y - n.y) / Math.hypot(p[0].x - p[9].x, p[0].y - p[9].y);
    const value = Math.min(1, Math.max(0, (open - 0.2) / 0.9)).toFixed(2);
    ctx.beginPath();
    ctx.moveTo(t.x, t.y);
    ctx.lineTo(n.x, n.y);
    ctx.stroke();
    for (const q of [t, n]) ctx.fillRect(q.x - 3, q.y - 3, 6, 6);
    const label = sorted.length === 1 ? 'grow + bloom' : i === 0 ? 'grow' : 'bloom';
    ctx.fillText(`${label} ${value}`, (t.x + n.x) / 2 + 12, (t.y + n.y) / 2);
  });
}
