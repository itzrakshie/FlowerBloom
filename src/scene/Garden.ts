import * as THREE from 'three';
import { SpiderLily, petalGeometry, petalMaterial } from '../flowers/SpiderLily';
import type { TrackedHand, Point } from '../vision/LandmarkProcessor';

const MAX = 450, LIFE = 3.5;
const dist = (a: Point, b: Point) => Math.hypot(a.x - b.x, a.y - b.y);
const clamp = THREE.MathUtils.clamp;

export class Garden {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(45, 1, 1, 8000);
  private lilies = [new SpiderLily(), new SpiderLily(), new SpiderLily()];
  private stems: THREE.Mesh[] = [];
  private petals = new THREE.InstancedMesh(petalGeometry(), petalMaterial, MAX);
  private parts = Array.from({ length: MAX }, () => ({ pos: new THREE.Vector3(), vel: new THREE.Vector3(), rot: new THREE.Euler(), spin: Math.random() * 6 - 3, age: LIFE, size: 0 }));
  private dummy = new THREE.Object3D();
  private grow = 0;
  private bloom = 0;
  private size = new THREE.Vector2();
  private fists = new Map<number, number>();
  private hiddenUntil = 0;
  private next = 0;

  constructor(canvas: HTMLCanvasElement) {
    this.renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: false });
    this.renderer.setPixelRatio(1);
    const key = new THREE.DirectionalLight('#ffd9c9', 2);
    key.position.set(0.4, 0.8, 1);
    this.scene.add(new THREE.AmbientLight('#ffffff', 1), key, ...this.lilies, this.petals);
    const stemMat = new THREE.MeshBasicMaterial({ color: '#35d06a' });
    for (let i = 0; i < 3; i++) {
      const stem = new THREE.Mesh(new THREE.BufferGeometry(), stemMat);
      this.stems.push(stem);
      this.scene.add(stem);
    }
    this.petals.frustumCulled = false;
  }

  render(hands: TrackedHand[], time: number, dt: number): void {
    const W = innerWidth, H = innerHeight;
    if (this.size.x !== W || this.size.y !== H) {
      this.size.set(W, H);
      this.renderer.setSize(W, H, false);
      this.camera.aspect = W / H;
      this.camera.position.z = H / 2 / Math.tan(Math.PI / 8);
      this.camera.updateProjectionMatrix();
    }
    const world = (p: Point) => new THREE.Vector3(p.x - W / 2, H / 2 - p.y, 0);
    const sorted = [...hands].sort((a, b) => a.points[0].x - b.points[0].x);
    this.detectBurst(sorted, time, world);

    // Left hand pinch width = grow, right = bloom. One hand controls both.
    const pinch = (h: TrackedHand) => clamp((dist(h.points[4], h.points[8]) / dist(h.points[0], h.points[9]) - 0.2) / 0.9, 0, 1);
    const show = sorted.length > 0 && time >= this.hiddenUntil;
    const k = 1 - Math.exp(-dt * 7);
    this.grow += ((show ? pinch(sorted[0]) : 0) - this.grow) * k;
    this.bloom += ((show ? pinch(sorted[sorted.length - 1]) : 0) - this.bloom) * k;

    const unit = Math.min(W, H) * 0.14;
    const left = sorted[0]?.points[8], right = sorted[sorted.length - 1]?.points[8];
    const targets = left && right ? [
      { x: left.x - W * 0.04, y: left.y - H * 0.12 },
      { x: right.x + W * 0.04, y: right.y - H * 0.1 },
      { x: (left.x + right.x) / 2, y: Math.min(left.y, right.y) - H * 0.22 },
    ] : [];
    const root = world({ x: W / 2, y: H * 1.02 });
    this.lilies.forEach((lily, i) => {
      if (targets[i]) lily.position.lerp(world(targets[i]), lily.visible ? k : 1);
      lily.update(time, this.grow, this.bloom, unit);
      const stem = this.stems[i];
      stem.visible = lily.visible;
      if (!lily.visible) return;
      const end = root.clone().lerp(lily.position, clamp(this.grow * 1.5, 0, 1));
      const curve = new THREE.QuadraticBezierCurve3(root, new THREE.Vector3(root.x, (root.y + end.y) / 2, 0), end);
      stem.geometry.dispose();
      stem.geometry = new THREE.TubeGeometry(curve, 20, Math.max(2, unit * 0.025), 4);
    });
    this.updatePetals(time, dt);
    this.renderer.render(this.scene, this.camera);
  }

  /** A fist followed within a second by an open palm. */
  private detectBurst(hands: TrackedHand[], time: number, world: (p: Point) => THREE.Vector3): void {
    for (const { id, points: p } of hands) {
      const ratios = [8, 12, 16, 20].map((i) => dist(p[i], p[0]) / dist(p[i - 2], p[0]));
      if (ratios.every((r) => r < 1)) this.fists.set(id, time);
      else if (ratios.every((r) => r > 1.2)) {
        const at = this.fists.get(id);
        this.fists.delete(id);
        if (at !== undefined && time - at < 1) this.burst(world(p[9]), time);
      }
    }
  }

  private burst(origin: THREE.Vector3, time: number): void {
    this.hiddenUntil = time + 1.2;
    this.grow = 0;
    const speed = innerHeight;
    for (let n = 0; n < 300; n++) {
      this.next = (this.next + 1) % MAX;
      const q = this.parts[this.next];
      q.pos.copy(origin);
      q.vel.randomDirection().multiplyScalar(speed * (0.3 + Math.random() * 1.2));
      q.rot.set(Math.random() * 6, Math.random() * 6, Math.random() * 6);
      q.age = Math.random() * 0.4;
      q.size = speed * (0.025 + Math.random() * 0.05);
    }
  }

  private updatePetals(time: number, dt: number): void {
    this.parts.forEach((q, i) => {
      q.age += dt;
      q.vel.multiplyScalar(Math.exp(-1.8 * dt));
      q.vel.y -= innerHeight * 0.3 * dt;
      q.vel.x += Math.sin(time * 3 + i) * 60 * dt;
      q.pos.addScaledVector(q.vel, dt);
      q.rot.x += q.spin * dt;
      q.rot.y += q.spin * 0.6 * dt;
      this.dummy.position.copy(q.pos);
      this.dummy.rotation.copy(q.rot);
      this.dummy.scale.setScalar(q.size * clamp((LIFE - q.age) / 1.2, 0, 1));
      this.dummy.updateMatrix();
      this.petals.setMatrixAt(i, this.dummy.matrix);
    });
    this.petals.instanceMatrix.needsUpdate = true;
  }
}
