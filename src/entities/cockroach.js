import * as THREE from 'three';
import {
  PI,
  R,
  TAU,
  V,
  abs,
  angd,
  atan2,
  clamp,
  cos,
  damp,
  exp,
  floor,
  hypot,
  lerp,
  max,
  min,
  rr,
  sin,
  ss
} from '../core/math.js';
import { GRAVITY } from '../core/physics.js';

const ROACH_NODES = ['root', 'body', 'wing_l', 'wing_r', 'antenna_l', 'antenna_r', 'legs_l', 'legs_r'];

export class CockroachManager {
  constructor(scene, modelLoader, G) {
    this.scene = scene;
    this.modelLoader = modelLoader;
    this.G = G;
    this.roaches = [];
    this.spawns = [];
    this.group = new THREE.Group();
    this.group.name = 'cockroaches';
    this.scene.add(this.group);

    this.hpMesh = null;
    this.hpAttr = null;
    this.mkMesh = null;
    this.mkAttr = null;
    this._mat4 = new THREE.Matrix4();
    this._pos = new THREE.Vector3();
    this._scl = new THREE.Vector3();
    this._quat = new THREE.Quaternion();
  }

  _makeBillboards(count) {
    if (this.hpMesh) {
      this.scene.remove(this.hpMesh, this.mkMesh);
      this.hpMesh.geometry.dispose();
      this.mkMesh.geometry.dispose();
    }
    const mkBill = (fs, depthTest) => {
      const pg = new THREE.PlaneGeometry(1, 1);
      const attr = new THREE.InstancedBufferAttribute(new Float32Array(count * 4), 4);
      pg.setAttribute('iC', attr);
      const m = new THREE.InstancedMesh(
        pg,
        new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          depthTest,
          uniforms: { uTime: this.G.uTime },
          vertexShader:
            'attribute vec4 iC;varying vec4 c;varying vec2 u;void main(){c=iC;u=uv;vec4 p=viewMatrix*vec4(instanceMatrix[3].xyz,1.);p.xy+=position.xy*vec2(instanceMatrix[0][0],instanceMatrix[1][1]);gl_Position=projectionMatrix*p;}',
          fragmentShader: 'uniform float uTime;varying vec4 c;varying vec2 u;' + fs
        }),
        count
      );
      m.frustumCulled = false;
      m.renderOrder = depthTest ? 6 : 9;
      this.scene.add(m);
      return [m, attr];
    };

    [this.hpMesh, this.hpAttr] = mkBill(
      'void main(){vec2 p=(u-.5)*vec2(7.,1.);float d=length(vec2(max(abs(p.x)-3.,0.),p.y))-.5;if(d>0.||c.y<.01)discard;vec3 k=u.x<c.x?mix(vec3(.95,.22,.25),vec3(.75,.85,.2),c.x):vec3(.03);if(d>-.14)k=vec3(.01);gl_FragColor=vec4(k,c.y*.92);}',
      false
    );
    [this.mkMesh, this.mkAttr] = mkBill(
      'void main(){float r=length(u-.5)*2.;float a=smoothstep(.08,.0,abs(r-.62-.12*sin(uTime*7.)))+smoothstep(.16,.10,r);if(c.y<.01)discard;gl_FragColor=vec4(vec3(1.7,2.0,.35),a*c.y);}',
      false
    );
  }

  build(spawns, tier = 'high') {
    this.spawns = spawns;
    while (this.group.children.length) this.group.remove(this.group.children[0]);
    this.roaches.length = 0;

    spawns.forEach(([x, y, z, big, hid], i) => {
      const modelKey = big ? 'barata_alada' : 'barata_comum';
      const { scene: model } = this.modelLoader.cloneInstance(modelKey, tier, { cloneMaterials: true });
      const wrapper = new THREE.Group();
      wrapper.add(model);
      this.group.add(wrapper);

      const nodes = {};
      const restRot = {};
      const mats = [];
      for (const n of ROACH_NODES) {
        const obj = model.getObjectByName(n);
        if (obj) {
          nodes[n] = obj;
          restRot[n] = obj.rotation.clone();
        }
      }
      model.traverse((obj) => {
        if (!obj.isMesh || !obj.material) return;
        const arr = Array.isArray(obj.material) ? obj.material : [obj.material];
        for (const m of arr) {
          if (!mats.includes(m)) mats.push(m);
        }
      });

      this.roaches.push({
        i,
        big: !!big,
        hid: !!hid,
        modelKey,
        wrapper,
        model,
        nodes,
        restRot,
        mats,
        baseScale: big ? 1.0 : rr(0.92, 1.08),
        p: V(x, y + 0.03, z),
        v: V(0, 0, 0),
        home: V(x, y + 0.03, z),
        hw: big ? 0.095 : 0.065,
        h: big ? 0.09 : 0.06,
        on: false,
        surf: 'liso',
        yaw: rr(0, TAU),
        want: rr(0, TAU),
        hp: big ? 75 : 30,
        mx: big ? 75 : 30,
        st: hid ? 'hide' : 'walk',
        t: rr(0.5, 2),
        cd: rr(1, 3),
        ph: rr(0, 9),
        amp: 0,
        flash: 0,
        curl: 0,
        wing: 0,
        show: 0,
        mark: 0,
        flat: 1,
        wide: 1,
        lift: 0,
        roll: 0,
        fade: 1,
        pit: 0,
        shk: 0,
        brave: big || R() < 0.55,
        dead: false,
        kind: null,
        spin: 0,
        rt: 0,
        par: 0,
        bq: 0,
        got: false,
        dir: 0
      });
    });

    this._makeBillboards(spawns.length);
  }

  swapQuality(tier) {
    for (const r of this.roaches) {
      r.wrapper.remove(r.model);
      const { scene: model } = this.modelLoader.cloneInstance(r.modelKey, tier, { cloneMaterials: true });
      r.model = model;
      r.wrapper.add(model);
      r.nodes = {};
      r.restRot = {};
      r.mats = [];
      for (const n of ROACH_NODES) {
        const obj = model.getObjectByName(n);
        if (obj) {
          r.nodes[n] = obj;
          r.restRot[n] = obj.rotation.clone();
        }
      }
      model.traverse((obj) => {
        if (!obj.isMesh || !obj.material) return;
        const arr = Array.isArray(obj.material) ? obj.material : [obj.material];
        for (const m of arr) {
          if (!r.mats.includes(m)) r.mats.push(m);
        }
      });
    }
  }

  reset() {
    this.spawns.forEach(([x, y, z, big, hid], i) => {
      const r = this.roaches[i];
      if (!r) return;
      r.p.set(x, y + 0.03, z);
      r.v.set(0, 0, 0);
      r.home.set(x, y + 0.03, z);
      r.on = false;
      r.yaw = rr(0, TAU);
      r.want = rr(0, TAU);
      r.hp = r.mx = big ? 75 : 30;
      r.st = hid ? 'hide' : 'walk';
      r.t = rr(0.5, 2);
      r.cd = rr(1, 3);
      r.amp = 0;
      r.flash = 0;
      r.curl = 0;
      r.wing = 0;
      r.show = 0;
      r.mark = 0;
      r.flat = 1;
      r.wide = 1;
      r.lift = 0;
      r.roll = 0;
      r.fade = 1;
      r.pit = 0;
      r.shk = 0;
      r.brave = big || R() < 0.55;
      r.dead = false;
      r.kind = null;
      r.spin = 0;
      r.rt = 0;
      r.par = 0;
      r.bq = 0;
      r.got = false;
      r.wrapper.visible = true;
    });
  }

  attackingCount() {
    let n = 0;
    for (const r of this.roaches) {
      if (!r.dead && ['chase', 'aim', 'lunge', 'fly'].includes(r.st)) n++;
    }
    return n;
  }

  flee(r, duration, audio) {
    r.st = 'flee';
    r.t = duration * rr(0.8, 1.3);
    r.jit = rr(-0.6, 0.6);
    if (R() < 0.4) audio?.bug();
  }

  _contorna(r, ax, az, physics) {
    const e = r.hitA === 'x' ? 'z' : 'x';
    const c = r.hit;
    const vago = (s) => {
      const q = { p: r.p.clone(), hw: r.hw, h: r.h - 0.01 };
      q.p[e] += s * 0.16;
      q.p.y += 0.006;
      return physics.livre(q);
    };
    let s = (e === 'x' ? ax : az) >= 0 ? 1 : -1;
    if (!vago(s)) {
      if (!vago(-s)) {
        r.par = r.yaw + PI + rr(-0.6, 0.6);
        r.rt = 0.3;
        return;
      }
      s = -s;
    }
    const n = (r.hitA === 'x' ? r.p.x * 2 - c.x0 - c.x1 : r.p.z * 2 - c.z0 - c.z1) > 0 ? 0.14 : -0.14;
    r.par = e === 'x' ? atan2(s, n) : atan2(n, s);
    r.rt = rr(0.3, 0.55);
  }

  step(dt, me, mode, clock, physics, audio, fx, callbacks) {
    for (const r of this.roaches) {
      r.flash = max(0, r.flash - dt * 5);
      r.show -= dt;
      r.mark -= dt;
      r.cd -= dt;
      r.shk = 0;

      if (r.dead) {
        r.t += dt;
        if (r.kind === 'slam') {
          const t = r.t;
          r.flat = t < 0.16 ? 0.18 : lerp(0.18, 0.82, ss(0.16, 0.5, t));
          r.wide = t < 0.16 ? 1.42 : lerp(1.42, 1.05, ss(0.16, 0.5, t));
          r.roll = PI * ss(0.16, 0.52, t);
          r.lift = 0.16 * sin(PI * clamp((t - 0.16) / 0.4));
          r.curl = ss(0.3, 0.8, t);
          r.amp = t > 0.3 && t < 1.2 ? 0.6 : 0;
          r.ph += dt * 36;
          r.v.y -= GRAVITY * dt;
          physics.moveBody(r, dt, 0.03);
        } else {
          r.v.y -= GRAVITY * dt;
          const k = hypot(r.v.x, r.v.z);
          const ox = r.v.x;
          const oz = r.v.z;
          physics.moveBody(r, dt, 0.03);
          if (r.hit) {
            if (r.hitA === 'x') r.v.x = -ox * 0.45;
            else r.v.z = -oz * 0.45;
          }
          if (r.on && r.bq > 0 && r.vy0 < -1) {
            r.bq--;
            audio?.quica(clamp(-r.vy0 / 5));
            r.v.y = -r.vy0 * 0.52;
            r.on = false;
            fx?.puff(4, r.p.x, r.p.y + 0.02, r.p.z, { sz: 0.05, s: 0.7, up: 0.5, g: 0.3, a: 0.35, c: [0.75, 0.68, 0.58] });
          }
          if (r.on) {
            const f = exp(-dt * 2.6);
            r.v.x *= f;
            r.v.z *= f;
          }
          if (k > 0.45 && r.t < 1.4) {
            r.roll += r.spin * dt * min(1, k / 2);
            r.yaw += r.spin * 0.35 * dt;
          } else {
            const a = (floor(r.roll / TAU) + 0.5) * TAU;
            r.roll = damp(r.roll, a, 12, dt);
          }
          r.curl = ss(0.5, 1.1, r.t);
          r.amp = 0.45;
          r.ph += dt * 32;
        }
        r.fade = 1 - ss(1.7, 2.25, r.t);
        continue;
      }

      const dx = me.p.x - r.p.x;
      const dz = me.p.z - r.p.z;
      const dy = me.p.y - r.p.y;
      const d = hypot(dx, dz);
      const same = abs(dy) < 0.6;
      const to = atan2(dx, dz);
      const alive = mode === 'play' && !me.dead;
      let sp = 0;
      let ac = 12;
      r.t -= dt;
      r.rt -= dt;

      if (r.st === 'preso') {
        if (me.pr !== r) {
          r.st = 'stun';
          r.t = 0.3;
        }
        r.ph += dt * 62;
        r.amp = 1;
        r.curl = 0.22;
        r.flat = 1;
        r.wide = 1;
        r.lift = 0;
        r.pit = 0;
        continue;
      }

      const susto = () => {
        if (!alive || !same) return;
        const v = r.big ? 2.7 : 2.0;
        if (d > v || !physics.visivel(r.p, me.p)) return;
        if (r.brave && r.cd < 0 && this.attackingCount() < (me.hp < 35 ? 1 : 2)) {
          r.st = 'chase';
          r.t = 2.4;
          audio?.bug();
        } else if (d < (r.brave ? 0.75 : 1.5)) {
          this.flee(r, 1.2, audio);
        }
      };

      switch (r.st) {
        case 'hide':
          if (d < 1.0 && same && alive) this.flee(r, 1.3, audio);
          break;
        case 'idle':
          if (r.t < 0) {
            r.st = 'walk';
            r.t = rr(0.8, 2.4);
            r.want = rr(0, TAU);
          }
          susto();
          break;
        case 'walk':
          sp = r.big ? 0.42 : 0.55;
          if (r.rt > 0) r.want = r.par;
          else r.want += sin(clock * 2.3 + r.i * 5) * dt * 1.4;
          if (r.t < 0) {
            if (R() < 0.38) {
              r.st = 'idle';
              r.t = rr(0.3, 1.1);
            } else {
              r.want = rr(0, TAU);
              r.t = rr(0.6, 2);
            }
          }
          susto();
          break;
        case 'flee':
          sp = r.big ? 1.65 : 2.15;
          r.want = r.rt > 0 ? r.par : to + PI + (r.jit || 0);
          if (r.t < 0) {
            r.st = 'walk';
            r.t = 1;
            if (r.brave) r.cd = rr(0.3, 1.3);
          }
          break;
        case 'chase':
          sp = r.big ? 1.35 : 1.6;
          r.want = r.rt > 0 ? r.par : to;
          if (!alive || r.t < 0 || !same) this.flee(r, 0.7, audio);
          else if (d < (r.big ? 1.45 : 0.95)) {
            r.st = 'aim';
            r.t = r.big ? 0.55 : 0.42;
            audio?.bug();
          }
          break;
        case 'aim':
          r.want = to;
          r.shk = 1;
          r.wing = r.big ? 0.35 : 0;
          if (r.t < 0) {
            r.dir = to;
            r.got = false;
            if (r.big && R() < 0.65) {
              r.st = 'fly';
              r.t = 1.25;
              audio?.wings();
              r.v.y = 2.6;
            } else {
              r.st = 'lunge';
              r.t = r.big ? 0.45 : 0.38;
              r.v.y = 1.3;
              r.on = false;
            }
          }
          break;
        case 'lunge':
          sp = r.big ? 3.3 : 3.1;
          ac = 60;
          r.want = r.dir;
          if (!r.got && d < 0.26 + r.hw && abs(dy) < 0.4) {
            r.got = true;
            callbacks.onDamagePlayer(r.big ? 12 : 7, r.p.x, r.p.z);
          }
          if (r.t < 0) {
            r.cd = rr(1.4, 2.8);
            this.flee(r, 0.8, audio);
          }
          break;
        case 'fly':
          sp = 2.5;
          ac = 9;
          r.wing = 1;
          r.dir += clamp(angd(r.dir, to), -1, 1) * dt * 2.2;
          r.want = r.dir;
          r.v.y = damp(r.v.y, (me.p.y + (r.t > 0.95 ? 0.75 : 0.17) - r.p.y) * 7, 9, dt);
          if (!r.got && d < 0.3 + r.hw && dy > -0.5 && dy < 0.2) {
            r.got = true;
            callbacks.onDamagePlayer(15, r.p.x, r.p.z);
            r.t = min(r.t, 0.25);
          }
          if (r.t < 0 || !alive) {
            r.wing = 0;
            r.cd = rr(2, 3.4);
            this.flee(r, 1, audio);
          }
          break;
        case 'stun':
          ac = 2;
          if (r.t < 0) {
            r.cd = rr(0.6, 1.5);
            this.flee(r, 0.9, audio);
          }
          break;
      }

      if (r.wing && r.st !== 'fly' && r.st !== 'aim') r.wing = 0;
      if ((r.st === 'walk' || r.st === 'chase') && r.on) {
        const a = r.yaw;
        const g = physics.groundAt(r.p.x + sin(a) * 0.17, r.p.z + cos(a) * 0.17, r.p.y, 0.05);
        if (g < r.p.y - 0.1) {
          r.want = r.yaw + PI + rr(-0.7, 0.7);
          r.v.x *= 0.3;
          r.v.z *= 0.3;
          r.yaw += angd(r.yaw, r.want) * min(1, dt * 14);
          if (r.st === 'chase') {
            r.st = 'walk';
            r.t = 1;
            r.cd = 1.5;
          }
        }
      }

      r.yaw += angd(r.yaw, r.want) * min(1, dt * (r.st === 'flee' || r.st === 'aim' ? 13 : 6));
      if (r.on || r.st === 'fly' || r.st === 'lunge') {
        const tx = sin(r.yaw) * sp;
        const tz = cos(r.yaw) * sp;
        const k = 1 - exp(-ac * dt);
        if (r.st !== 'stun') {
          r.v.x = lerp(r.v.x, tx, k);
          r.v.z = lerp(r.v.z, tz, k);
        } else {
          r.v.x *= 1 - ac * dt;
          r.v.z *= 1 - ac * dt;
        }
      }
      if (r.st !== 'fly') r.v.y -= GRAVITY * dt;
      physics.moveBody(r, dt, 0.03);
      if (r.hit && !(r.rt > 0) && ['walk', 'flee', 'chase'].includes(r.st)) {
        const k = r.st === 'chase' ? 1 : -1;
        this._contorna(r, dx * k, dz * k, physics);
      }
      if (physics.foraDaCasa(r.p)) {
        r.p.copy(r.home);
        r.v.set(0, 0, 0);
      }
      const s = hypot(r.v.x, r.v.z);
      r.ph += s * dt * (r.big ? 46 : 70);
      r.amp = damp(r.amp, clamp(s * 1.6) * (r.on ? 1 : 0.35), 14, dt);
      r.flat = 1;
      r.wide = 1;
      r.lift = 0;
      r.pit = r.on ? damp(r.pit, 0, 12, dt) : clamp(-r.v.y * 0.13, -0.5, 0.5);
    }
  }

  updateVisuals(clock, me, floor2Y) {
    const onStairs = me.p.y > 0.3 && me.p.y < floor2Y - 0.1;

    this.roaches.forEach((r, idx) => {
      const visible = r.fade > 0.01;
      r.wrapper.visible = visible;

      if (visible) {
        const shakeX = r.shk ? sin(clock * 85 + r.i) * 0.008 : 0;
        const flipLift = abs(sin(r.roll)) * 0.015 + max(0, -cos(r.roll)) * (r.big ? 0.032 : 0.024);
        r.wrapper.position.set(r.p.x + shakeX, r.p.y + r.lift + flipLift, r.p.z);
        r.wrapper.rotation.set(r.pit, r.yaw, r.roll, 'YXZ');

        const s = r.baseScale * r.fade;
        r.wrapper.scale.set(s * r.wide, s * r.flat, s * r.wide);

        // Animate articulated GLB nodes: legs, antennae, wings
        const legSwing = sin(r.ph) * 0.24 * r.amp;
        if (r.nodes.legs_l) {
          const b = r.restRot.legs_l;
          r.nodes.legs_l.rotation.set(b.x + legSwing, b.y, b.z + r.curl * 0.55);
        }
        if (r.nodes.legs_r) {
          const b = r.restRot.legs_r;
          r.nodes.legs_r.rotation.set(b.x - legSwing, b.y, b.z - r.curl * 0.55);
        }
        const antWave = sin(clock * 11 + r.i * 2.1) * 0.18 + sin(r.ph * 0.5) * 0.12 * r.amp;
        if (r.nodes.antenna_l) {
          const b = r.restRot.antenna_l;
          r.nodes.antenna_l.rotation.set(b.x + antWave * 0.7, b.y + antWave, b.z);
        }
        if (r.nodes.antenna_r) {
          const b = r.restRot.antenna_r;
          r.nodes.antenna_r.rotation.set(b.x - antWave * 0.7, b.y - antWave, b.z);
        }
        if (r.nodes.wing_l && r.nodes.wing_r) {
          const buzz = r.wing > 0.05 ? sin(clock * 95 + r.i) * 0.42 * r.wing : 0;
          const spread = r.wing * 0.72;
          const bl = r.restRot.wing_l;
          const br = r.restRot.wing_r;
          r.nodes.wing_l.rotation.set(bl.x + spread * 0.35 + buzz * 0.5, bl.y + spread, bl.z - spread * 0.45 - buzz);
          r.nodes.wing_r.rotation.set(br.x + spread * 0.35 + buzz * 0.5, br.y - spread, br.z + spread * 0.45 + buzz);
        }

        // Hit-flash emissive tint
        const flashAmt = r.flash > 0.01 ? r.flash : 0;
        for (const m of r.mats) {
          if (m.emissive) {
            m.emissive.setRGB(flashAmt * 1.4, flashAmt * 0.35, flashAmt * 0.12);
          }
        }
      }

      // Health bar billboard
      const showHp = !r.dead && r.show > 0 && r.hp < r.mx;
      this._pos.set(r.p.x, r.p.y + (r.big ? 0.17 : 0.12), r.p.z);
      this._scl.set(showHp ? 0.24 : 0, showHp ? 0.036 : 0, 1);
      this._mat4.compose(this._pos, this._quat, this._scl);
      this.hpMesh.setMatrixAt(idx, this._mat4);
      this.hpAttr.setXYZW(idx, clamp(r.hp / r.mx), showHp ? clamp(r.show) : 0, 0, 0);

      // Meow reveal marker billboard
      const sameFloor = onStairs || abs(r.p.y - me.p.y) < 1.5;
      const showMark = !r.dead && r.mark > 0 && sameFloor;
      this._pos.set(r.p.x, r.p.y + 0.14, r.p.z);
      this._scl.set(showMark ? 0.28 : 0, showMark ? 0.28 : 0, 1);
      this._mat4.compose(this._pos, this._quat, this._scl);
      this.mkMesh.setMatrixAt(idx, this._mat4);
      this.mkAttr.setXYZW(idx, 1, showMark ? clamp(r.mark) : 0, 0, 0);
    });

    this.hpMesh.instanceMatrix.needsUpdate = true;
    this.hpAttr.needsUpdate = true;
    this.mkMesh.instanceMatrix.needsUpdate = true;
    this.mkAttr.needsUpdate = true;
  }
}
