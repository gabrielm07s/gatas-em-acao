import * as THREE from 'three';
import { sin, cos, max, min, V } from '../core/math.js';

// O mapa solar guarda só a arquitetura. Estas elipses acompanham corpos,
// patas e objetos em uma chamada. Os limites retiram a sombra além da borda.
export class ContactShadows {
  constructor(scene) {
    const capacity = 96;
    const g = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2);
    this.clip = new THREE.InstancedBufferAttribute(new Float32Array(capacity * 4), 4);
    g.setAttribute('boundsXZ', this.clip);
    this.mesh = new THREE.InstancedMesh(
      g,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        polygonOffset: true,
        polygonOffsetFactor: -1,
        vertexShader: `
        attribute vec4 boundsXZ;
        varying vec4 clipXZ;
        varying vec2 q,pos;
        varying float opacity;
        void main() {
          vec4 p=instanceMatrix*vec4(position,1.);
          clipXZ=boundsXZ;opacity=instanceColor.r;
          q=uv*2.-1.;pos=p.xz;
          gl_Position=projectionMatrix*viewMatrix*p;
        }`,
        fragmentShader: `
        varying vec4 clipXZ;
        varying vec2 q,pos;
        varying float opacity;
        void main() {
          vec2 edge=min(pos-clipXZ.xy,clipXZ.zw-pos);
          float shade=1.-smoothstep(.04,1.,dot(q,q));
          gl_FragColor=vec4(.011,.006,.004,shade*shade*opacity*smoothstep(-.004,.014,min(edge.x,edge.y)));
        }`
      }),
      capacity
    );
    this.mesh.name = 'sombras_de_contato';
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = -1;
    this.matrix = new THREE.Matrix4();
    this.color = new THREE.Color();
    this.size = V();
    this.at = 0;
    scene.add(this.mesh);
  }

  stamp(x, y, z, w, d, opacity, yaw = 0, sup = null) {
    const i = this.at++;
    this.matrix
      .makeRotationY(yaw)
      .scale(this.size.set(w, 1, d))
      .setPosition(x, y + 0.0024, z);
    this.mesh.setMatrixAt(i, this.matrix);
    this.mesh.setColorAt(i, this.color.setRGB(opacity, 0, 0));
    if (sup) this.clip.setXYZW(i, sup.x0, sup.z0, sup.x1, sup.z1);
    else this.clip.setXYZW(i, -1, -1, 13, 8);
  }

  update(game) {
    this.at = 0;
    const { me, level, roaches, items, physics } = game;
    const p = me.p;
    const support = me.on ? me.sup : null;
    const ground = support?.y1 ?? physics.groundAt(p.x, p.z, p.y, 0.01);
    const height = max(0, p.y - ground),
      alpha = 0.39 / (1 + 3 * height);
    if (height < 2) {
      const w = me.g.id === 'zilu' ? 0.145 : 0.181;
      this.stamp(p.x, ground, p.z, w + height * 0.1, 0.325 + height * 0.12, alpha, me.yaw, support);
      if (me.on && (me.act === 'win' || me.act === 'coelho' || game.mode === 'title')) {
        this.stamp(p.x, ground, p.z, w * 1.14, 0.37, 0.42, me.yaw, support);
        this.stamp(
          p.x + 0.182 * sin(me.yaw),
          ground,
          p.z + 0.182 * cos(me.yaw),
          0.089,
          0.13,
          0.27,
          me.yaw,
          support
        );
      } else if (me.on) {
        const s = sin(me.yaw),
          c = cos(me.yaw);
        for (let i = 0; i < 4; i++) {
          const ox = (i & 1 ? 1 : -1) * w * 0.32,
            oz = i < 2 ? 0.118 : -0.118;
          this.stamp(p.x + ox * c + oz * s, ground, p.z + oz * c - ox * s, 0.048, 0.067, 0.42, me.yaw, support);
        }
      }
    }
    for (const r of roaches.roaches) {
      if (!r.wrapper.visible || r.st === 'preso') continue;
      const y = r.sup?.y1 ?? physics.groundAt(r.p.x, r.p.z, r.p.y, 0.01);
      const h = max(0, r.p.y - y + r.lift);
      this.stamp(r.p.x, y, r.p.z, r.hw * 1.1, r.hw * 1.7, (0.57 * r.fade) / (1 + h * 10), r.yaw, r.sup);
    }
    for (const o of level.props) {
      if (!o.m.visible) continue;
      const y = o.sleep ? o.p.y - o.half : (o.sup?.y1 ?? physics.groundAt(o.p.x, o.p.z, o.p.y, 0.01));
      const h = max(0, o.p.y - o.half - y);
      const w = o.kind === 'chato' ? o.r * 2.7 : o.r * 1.7;
      this.stamp(o.p.x, y, o.p.z, w, w, 0.56 / (1 + 8 * h), 0, o.sup);
    }
    for (const t of items.treats) {
      if (t.drawn) this.stamp(t.p.x, t.p.y, t.p.z, 0.115, 0.085, 0.26, t.m.rotation.y);
    }
    for (const b of items.bowls) if (b.model.visible) this.stamp(b.x, b.y, b.z, 0.155, 0.155, 0.62);
    const l = items.litter;
    if (l && items.litterModel.visible) this.stamp(l.x, l.y, l.z, 0.33, 0.4, 0.6);
    this.mesh.count = min(this.at, this.clip.count);
    this.mesh.instanceMatrix.needsUpdate = this.mesh.instanceColor.needsUpdate = this.clip.needsUpdate = true;
  }
}
