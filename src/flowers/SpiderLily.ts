import * as THREE from 'three';

/** Recurved strap petal of unit length with wavy edges. */
export function petalGeometry(): THREE.BufferGeometry {
  const g = new THREE.PlaneGeometry(1, 1, 6, 32);
  const p = g.attributes.position, colors: number[] = [];
  const deep = new THREE.Color('#8a0318'), bright = new THREE.Color('#ff1f35');
  for (let i = 0; i < p.count; i++) {
    const side = p.getX(i), t = p.getY(i) + 0.5, bend = t * 2.6;
    const width = 0.13 * Math.sin(Math.PI * Math.min(t * 0.92 + 0.04, 1));
    p.setXYZ(i, side * width + Math.sin(t * 34) * 0.036 * Math.abs(side),
      Math.sin(bend) * 0.55, (1 - Math.cos(bend)) * 0.3 - Math.abs(side) * 0.04);
    const c = deep.clone().lerp(bright, Math.min(1, t * 0.8 + Math.abs(side)));
    colors.push(c.r, c.g, c.b);
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  g.computeVertexNormals();
  return g;
}

export const petalMaterial = new THREE.MeshStandardMaterial({
  vertexColors: true, side: THREE.DoubleSide, roughness: 0.45, emissive: '#50000c',
});
const petal = petalGeometry();
const red = new THREE.MeshBasicMaterial({ color: '#ff3b4a' });
const gold = new THREE.MeshBasicMaterial({ color: '#e8b878' });
const tipGeo = new THREE.SphereGeometry(0.025, 6, 6);

/** Six florets, each with six petals and six long upswept stamens. */
export class SpiderLily extends THREE.Group {
  private petals: { mesh: THREE.Mesh; offset: number }[] = [];
  private stamens: THREE.Group[] = [];
  private phase = Math.random() * 6;

  constructor() {
    super();
    for (let f = 0; f < 6; f++) {
      const floret = new THREE.Group();
      const around = (f / 6) * Math.PI * 2;
      floret.position.set(Math.cos(around) * 0.25, Math.sin(around) * 0.25, 0);
      floret.rotation.set(-Math.sin(around) * 0.8, Math.cos(around) * 0.8, around);
      for (let i = 0; i < 6; i++) {
        const pivot = new THREE.Group();
        pivot.rotation.z = (i / 6) * Math.PI * 2 + Math.random() * 0.35;
        const mesh = new THREE.Mesh(petal, petalMaterial);
        mesh.scale.setScalar(0.8 + Math.random() * 0.25);
        pivot.add(mesh);
        this.petals.push({ mesh, offset: Math.random() * 0.2 });

        const stamen = new THREE.Group();
        stamen.rotation.z = pivot.rotation.z + 0.4;
        const reach = 1 + Math.random() * 0.4;
        const curve = new THREE.QuadraticBezierCurve3(new THREE.Vector3(),
          new THREE.Vector3(0, reach * 0.8, 0.05), new THREE.Vector3(0, reach, 0.6));
        const tip = new THREE.Mesh(tipGeo, gold);
        tip.position.copy(curve.v2);
        stamen.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 12, 0.008, 4), red), tip);
        this.stamens.push(stamen);
        floret.add(pivot, stamen);
      }
      this.add(floret);
    }
  }

  update(time: number, grow: number, bloom: number, size: number): void {
    this.visible = grow > 0.02;
    this.scale.setScalar(size * grow);
    for (const { mesh, offset } of this.petals) mesh.rotation.x = (1 - bloom) * 1.35 + offset;
    for (const s of this.stamens) s.scale.setScalar(0.15 + 0.85 * bloom);
    this.rotation.set(Math.sin(time * 0.9 + this.phase) * 0.12 - 0.25,
      Math.sin(time * 0.7 + this.phase) * 0.18, Math.sin(time * 0.5 + this.phase) * 0.08);
  }
}
