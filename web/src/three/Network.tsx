import { useEffect, useRef } from 'react';
import * as THREE from 'three';
import { stage } from './stage.ts';

type P = [number, number];
/** Four lines over a small paper city. They meet above each other at six places, joined by lifts. */
const LINES = [
  { id: 'phone', light: 0xd18a00, dark: 0xe0a02a, y: 1.0, at: [[-15, -2], [-2, -2], [0, 0], [6, 0], [9, 3], [19, 3]] as P[] },
  { id: 'branch', light: 0x008a5e, dark: 0x25b582, y: 0.5, at: [[-15, 3], [-3, 3], [3, -3], [19, -3]] as P[] },
  { id: 'website', light: 0x2160dd, dark: 0x5b8cf2, y: 1.5, at: [[4, -14], [4, 5], [8, 9], [8, 16]] as P[] },
  { id: 'app', light: 0xc026a8, dark: 0xdc62c4, y: 2.0, at: [[-12, 12], [-3, 3], [10, 3], [14, -1], [14, -13]] as P[] },
];
const HUBS: { at: P; low: number; high: number }[] = [{ at: [0, 0], low: 0.5, high: 1 }, { at: [4, 0], low: 1, high: 1.5 }, { at: [4, -3], low: 0.5, high: 1.5 }, { at: [-3, 3], low: 0.5, high: 2 }, { at: [4, 3], low: 1.5, high: 2 }, { at: [9, 3], low: 1, high: 2 }];
const STOPS: [number, P][] = [[0, [-6, -2]], [0, [13, 3]], [1, [-7, 3]], [1, [9, -3]], [2, [4, -7]], [3, [-7, 7]], [3, [14, -6]], [3, [1, 3]]];
/** One customer: the app, then the website, then the phone, then the branch. */
const RIDE: [number, number, number][] = [[-3, 2, 3], [4, 2, 3], [4, 1.5, 3], [4, 1.5, 0], [4, 1, 0], [0, 1, 0], [0, 0.5, 0], [3, 0.5, -3], [4, 0.5, -3]];

function rounded(points: THREE.Vector3[], r: number) {
  const path = new THREE.CurvePath<THREE.Vector3>(); let from = points[0];
  for (let i = 1; i < points.length - 1; i++) { const p = points[i], a = p.clone().add(points[i - 1].clone().sub(p).setLength(r)), b = p.clone().add(points[i + 1].clone().sub(p).setLength(r)); path.add(new THREE.LineCurve3(from, a)); path.add(new THREE.QuadraticBezierCurve3(a, p, b)); from = b; }
  path.add(new THREE.LineCurve3(from, points.at(-1)!)); return path;
}
const near = (x: number, z: number) => Math.min(...LINES.flatMap((l) => l.at.slice(1).map((b, i) => { const a = l.at[i], dx = b[0] - a[0], dz = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz))); return Math.hypot(x - a[0] - t * dx, z - a[1] - t * dz); })));

export function Network({ dark }: { dark: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const box = ref.current!, camera = new THREE.PerspectiveCamera(30, 1, 0.1, 80), target = new THREE.Vector3(); let shift = 0;
    const aim = (px: number, py: number) => { camera.position.set(-5.5 + shift + px * 1.4, 11.5 - py * 0.9, 15.5); camera.lookAt(target); };
    const s = stage(box, camera, (w, h) => { const narrow = w < 820; shift = narrow ? 2 : 0; target.set(narrow ? 2.2 : -1.8 - Math.max(0, 1440 - w) / 170, narrow ? 3.6 : 0.7, 0.4); camera.fov = narrow ? 44 : Math.min(38, 30 * Math.max(1, 1.55 / (w / h))); aim(0, 0); }), { scene, gl } = s;
    const sky = new THREE.Color(dark ? 0x10131c : 0xe9edf5); scene.fog = new THREE.Fog(sky, 19, 36);
    gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap;
    scene.add(new THREE.HemisphereLight(dark ? 0x7f92c9 : 0xffffff, dark ? 0x0a0c13 : 0xcdd5e6, dark ? 2.6 : 1.5));
    const sun = new THREE.DirectionalLight(dark ? 0xb9c8ff : 0xfff3df, dark ? 2.6 : 2.9); sun.position.set(-7, 14, 6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03; sun.shadow.radius = 5; Object.assign(sun.shadow.camera, { left: -16, right: 18, top: 16, bottom: -16, near: 1, far: 40 }); scene.add(sun);
    const mesh = (g: THREE.BufferGeometry, m: THREE.Material, cast = true) => { const o = new THREE.Mesh(g, m); o.castShadow = cast; o.receiveShadow = true; scene.add(o); return o; };
    const ground = mesh(new THREE.PlaneGeometry(90, 90), new THREE.MeshStandardMaterial({ color: dark ? 0x1a2032 : 0xeef1f7, roughness: 1 }), false); ground.rotation.x = -Math.PI / 2;
    // The city: plain blocks, lower next to the lines.
    let seed = 11; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }, spots: [number, number, number, number, number][] = [];
    for (let x = -16; x < 20; x += 1.05) for (let z = -15; z < 11; z += 1.05) { const cx = x + (rnd() - 0.5) * 0.12, cz = z + (rnd() - 0.5) * 0.12, d = near(cx, cz); if (d < 0.72 || rnd() < 0.2) continue; spots.push([cx, cz, 0.62 + rnd() * 0.26, 0.62 + rnd() * 0.26, 0.09 + rnd() * rnd() * Math.min(1.1, d * 0.42)]); }
    const city = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: dark ? 0x2b3450 : 0xfafbfe, roughness: 0.88 }), spots.length), m4 = new THREE.Matrix4(); spots.forEach(([x, z, w, d, h], i) => city.setMatrixAt(i, m4.makeScale(w, h, d).setPosition(x, h / 2, z))); city.castShadow = city.receiveShadow = true; scene.add(city);
    const ink = new THREE.MeshStandardMaterial({ color: dark ? 0xeef1f8 : 0x14171f, roughness: 0.4 }), white = new THREE.MeshPhysicalMaterial({ color: dark ? 0x1b2030 : 0xffffff, roughness: 0.28, clearcoat: 0.6 });
    const paths = LINES.map((l) => { const color = dark ? l.dark : l.light, path = rounded(l.at.map(([x, z]) => new THREE.Vector3(x, l.y, z)), 0.95); mesh(new THREE.TubeGeometry(path, 260, 0.115, 14), new THREE.MeshPhysicalMaterial({ color, roughness: 0.26, clearcoat: 1, clearcoatRoughness: 0.2, emissive: color, emissiveIntensity: dark ? 0.42 : 0.06 }));
      for (let i = 0; i < l.at.length - 1; i++) { const [a, b] = [l.at[i], l.at[i + 1]], n = Math.floor(Math.hypot(b[0] - a[0], b[1] - a[1]) / 2.4); for (let k = 1; k <= n; k++) { const t = k / (n + 1), p = mesh(new THREE.CylinderGeometry(0.028, 0.028, l.y, 8), white); p.position.set(a[0] + (b[0] - a[0]) * t, l.y / 2, a[1] + (b[1] - a[1]) * t); } } return path; });
    const stop = (x: number, y: number, z: number, r: number) => { const a = mesh(new THREE.CylinderGeometry(r, r, 0.13, 44), ink); a.position.set(x, y + 0.13, z); const b = mesh(new THREE.CylinderGeometry(r * 0.72, r * 0.72, 0.15, 44), white); b.position.set(x, y + 0.13, z); };
    for (const h of HUBS) { const a = mesh(new THREE.CylinderGeometry(0.075, 0.075, h.high, 20), ink); a.position.set(h.at[0], h.high / 2, h.at[1]); stop(h.at[0], h.low, h.at[1], 0.36); stop(h.at[0], h.high, h.at[1], 0.36); }
    for (const [l, [x, z]] of STOPS) stop(x, LINES[l].y, z, 0.24);
    // Trains: three cars that lean into the curve because each one follows the line itself.
    const car = new THREE.CapsuleGeometry(0.15, 0.42, 6, 16).rotateX(Math.PI / 2), glass = new THREE.MeshStandardMaterial({ color: dark ? 0xfff1c9 : 0x2a3144, emissive: dark ? 0xffe3a0 : 0x000000, emissiveIntensity: 0.9, roughness: 0.2 }), shell = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.25, clearcoat: 1 }), pane = new THREE.BoxGeometry(0.318, 0.075, 0.44);
    const trains = paths.flatMap((path, l) => [0, 1].map((n) => { const cars = [0, 1, 2].map(() => { const g = new THREE.Group(), a = new THREE.Mesh(car, shell), b = new THREE.Mesh(pane, glass); a.castShadow = true; b.position.y = 0.035; g.add(a, b); scene.add(g); return g; }); return { path, cars, long: path.getLength(), at: 0.13 * l + 0.5 * n, way: (l + n) % 2 ? 1 : -1, y: 0.26 }; }));
    const guest = mesh(new THREE.SphereGeometry(0.2, 32, 20), new THREE.MeshPhysicalMaterial({ color: 0xe0281f, emissive: 0xe0281f, emissiveIntensity: dark ? 0.9 : 0.35, roughness: 0.25, clearcoat: 1 })), trail = Array.from({ length: 16 }, (_, i) => mesh(new THREE.SphereGeometry(0.15 * (1 - i / 17), 12, 8), new THREE.MeshBasicMaterial({ color: 0xe0281f, transparent: true, opacity: 0.55 * (1 - i / 16) }), false)); for (const t of trail) t.receiveShadow = false;
    const ride = RIDE.map(([x, y, z]) => new THREE.Vector3(x, y + 0.42, z)), legs = ride.slice(1).map((p, i) => { const long = p.distanceTo(ride[i]), lift = Math.abs(p.y - ride[i].y) > 0.01; return { a: ride[i], b: p, time: lift ? 0.9 : long / 2.1, rest: lift ? 0 : 0.75 }; }), whole = legs.reduce((a, l) => a + l.time + l.rest, 0) + 2.2;
    const where = (t: number, out: THREE.Vector3) => { let left = ((t % whole) + whole) % whole; for (const l of legs) { if (left < l.time) { const u = left / l.time; return out.lerpVectors(l.a, l.b, u * u * (3 - 2 * u)); } left -= l.time; if (left < l.rest) return out.copy(l.b); left -= l.rest; } return out.copy(ride.at(-1)!); };
    const p = new THREE.Vector3(), tangent = new THREE.Vector3(), mouse = { x: 0, y: 0 }, eye = { x: 0, y: 0 }, move = (e: PointerEvent) => { mouse.x = (e.clientX / innerWidth) * 2 - 1; mouse.y = (e.clientY / innerHeight) * 2 - 1; }; addEventListener('pointermove', move, { passive: true });
    s.start((time, step) => {
      eye.x += (mouse.x - eye.x) * Math.min(1, step * 2.2); eye.y += (mouse.y - eye.y) * Math.min(1, step * 2.2); aim(eye.x, eye.y);
      for (const t of trains) t.cars.forEach((g, i) => { const u = (((t.at + (t.way * time * 1.25) / t.long + (i * 0.8) / t.long) % 1) + 1) % 1; t.path.getPointAt(u, p); t.path.getTangentAt(u, tangent); g.position.set(p.x, p.y + t.y, p.z); g.lookAt(p.x + tangent.x, p.y + t.y, p.z + tangent.z); });
      where(time, guest.position); const end = (((time % whole) + whole) % whole) / whole, show = Math.min(1, end * 16, (1 - end) * 16); guest.scale.setScalar(Math.max(0.001, show)); trail.forEach((d, i) => { where(time - (i + 1) * 0.038, d.position); d.visible = show > 0.9 && d.position.distanceTo(guest.position) > 0.16; });
    });
    return () => { removeEventListener('pointermove', move); s.end(); };
  }, [dark]);
  return <div className="network" ref={ref} aria-hidden="true" />;
}
