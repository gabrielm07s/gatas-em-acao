import * as THREE from 'three';
import { PI, abs, atan2, cos, floor, hypot, max, min, sin } from '../core/math.js';

const PRINTS = 5;

// Uma chamada para as cinco pegadas. Cada instância segue seu próprio apoio.
export class WhiskerTrail {
  constructor(scene) {
    const plane = new THREE.PlaneGeometry(0.164, 0.164);
    plane.rotateX(-PI / 2);
    const mat = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: { pulse: { value: 0 }, tint: { value: new THREE.Color() } },
      vertexShader: `
        varying vec2 v;
        varying float stride;
        void main() {
          v=vec2(uv.x-.5,.5-uv.y);
          stride=float(gl_InstanceID);
          gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);
        }`,
      fragmentShader: `
        varying vec2 v;
        varying float stride;
        uniform float pulse;
        uniform vec3 tint;
        void main(){
          vec2 p=vec2(abs(v.x),v.y);
          float a=length((p+vec2(0.,.12))*vec2(.85,1.))-.175;
          float toe=min(length(p-vec2(.091,.185)),length(p-vec2(.222,.075)))-.076;
          float d=min(a,toe);
          float w=1.-smoothstep(0.,max(fwidth(d),.01),d);
          float t=pulse-stride*.132;
          float glow=smoothstep(0.,.16,t)*(1.-smoothstep(.25,1.08,t));
          gl_FragColor=vec4(tint,(w*.68+.16*exp(-9.*max(0.,d)))*glow);
        }`
    });
    this.transform = new THREE.Matrix4();
    this.mesh = new THREE.InstancedMesh(plane, mat, PRINTS);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.count = 0;
    this.mesh.frustumCulled = false;
    this.mesh.name = 'Faro de Bigodes';
    this.mesh.visible = false;
    this.mesh.renderOrder = 4;
    scene.add(this.mesh);
    this.until = 0;
    this.start = 0;
    this.label = '';
    this.angle = 0;
    this.distance = -1;
    this.direction = 0;
    this.active = false;
  }

  meow(clock) {
    this.start = clock;
    this.until = clock + 4.5;
  }

  hide() {
    this.mesh.visible = this.active = false;
  }

  update(game, target, remaining) {
    const { me, clock, level, camCtrl } = game;
    if (game.mode !== 'play' || !target || (remaining > 3 && clock >= this.until)) {
      this.hide();
      return null;
    }
    if (!this.active) this.start = clock;
    this.active = true;
    const upper = level.meta.floor2Y - 0.12;
    const stair = level.meta.bounds.stairwell;
    const here = me.on ? me.p.y : me.ok.y;
    const upstairs = target.p.y >= upper;
    const onSteps = me.p.z < stair.z1 && me.p.x >= stair.x0 - 0.18 && me.p.x < stair.x1 + 0.18;
    const direction =
      here >= upper !== upstairs || (onSteps && here > 0.1 && here < upper) ? (upstairs ? 1 : -1) : 0;
    let dx = target.p.x - me.p.x,
      dz = target.p.z - me.p.z;
    if (direction) {
      const front = stair.x0 - 0.42,
        back = stair.x1 + 0.44;
      // Primeiro a boca da escada, depois o patamar oposto.
      const inside = onSteps || (me.p.z < stair.z1 - 0.1 && me.p.x > front - 0.45 && me.p.x < back + 0.45);
      dx = (inside === upstairs ? back : front) - me.p.x;
      dz = stair.z1 * 0.5 - me.p.z;
    }
    const range = hypot(dx, dz),
      meters = Math.round(range);
    const yaw = camCtrl.azimuth.value;
    this.angle = atan2(dx * cos(yaw) - dz * sin(yaw), -dx * sin(yaw) - dz * cos(yaw));
    if (this.direction !== direction || this.distance !== meters) {
      this.label =
        direction > 0 ? 'Suba ao 2º' : direction < 0 ? 'Desça ao 1º' : meters === 0 ? 'Aqui perto' : meters + ' m';
      this.distance = meters;
      this.direction = direction;
    }
    const t = (clock - this.start) % (game.calmMotion ? 3.2 : 2.18);
    const m = this.mesh;
    m.visible = me.on && range > 0.42 && t < 1.62;
    if (m.visible) {
      const length = min(1.37, range - 0.19);
      const count = max(1, min(PRINTS, floor(length / 0.17)));
      const ux = dx / range,
        uz = dz / range;
      const matrix = this.transform.makeRotationY(atan2(dx, dz));
      let height = me.p.y;
      m.count = 0;
      for (let i = 0; i < count; i++) {
        const offset = i % 2 ? 0.049 : -0.049;
        const ahead = 0.23 + ((i + 0.5) * length) / count;
        const px = me.p.x + ux * ahead + uz * offset,
          z = me.p.z + uz * ahead - ux * offset;
        const support = game.physics.supportAt(px, z, height, 0.39);
        if (!support || support.wall || support.barrier) break;
        const x = support.step && abs(ux) > 0.5 ? (support.x0 + support.x1) * 0.5 : px;
        const y = support.y1;
        if (abs(y - height) > 1.05 || !game.physics.freeAt(x, y + 0.002, z, 0.016, 0.06)) break;
        const lift = support.surf === 'macio' && support.y1 - support.y0 > 0.05 ? 0.046 : 0.014;
        m.setMatrixAt(m.count++, matrix.setPosition(x, y + lift, z));
        height = y;
      }
      m.visible = m.count > 0;
      m.instanceMatrix.needsUpdate = true;
      const u = m.material.uniforms;
      u.pulse.value = t;
      if (me.g.id === 'zilu') u.tint.value.setRGB(0.27, 1.72, 0.99);
      else u.tint.value.setRGB(2.1, 1.23, 0.32);
    }
    return this;
  }
}
