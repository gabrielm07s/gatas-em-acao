import * as THREE from 'three';
import { PI, TAU, V, abs, angd, clamp, cos, damp, exp, lerp, max, min, sin, ss } from '../core/math.js';

const PAWS = ['paw_fl', 'paw_fr', 'paw_bl', 'paw_br'];
const TAIL = ['tail_base', 'tail_mid', 'tail_tip'];
const NODES = ['root', 'body', 'head', 'ear_l', 'ear_r', ...PAWS, ...TAIL];
const CONTACT_B = ['belly', 'body', 'head', 'tail_base'],
  RADII_B = [0.13, 0.13, 0.09, 0.08];
const CONTACT_Z = ['body', 'head', 'tail_base', 'tail_mid'],
  RADII_Z = [0.1, 0.075, 0.075, 0.065];

// Pontos extremos locais por malha, calculados só ao importar uma variante.
// Evita varrer os vértices a cada quadro para assentar patas e dorso.
const silhouettes = new WeakMap();
function supportPoints(geo) {
  if (silhouettes.has(geo)) return silhouettes.get(geo);
  const p = geo.attributes.position,
    pts = [],
    seen = new Set();
  for (let i = -2; i <= 2; i++)
    for (let j = -2; j <= 2; j++)
      for (let k = -2; k <= 2; k++) {
        if (!((i | j | k) & 1)) continue;
        let best = -Infinity,
          index = 0;
        for (let v = 0; v < p.count; v++) {
          const d = p.getX(v) * i + p.getY(v) * j + p.getZ(v) * k;
          if (d > best) {
            best = d;
            index = v;
          }
        }
        if (seen.has(index)) continue;
        seen.add(index);
        pts.push(p.getX(index), p.getY(index), p.getZ(index));
      }
  const points = new Float32Array(pts);
  silhouettes.set(geo, points);
  return points;
}

function lowest(meshes) {
  let y = Infinity;
  for (let i = 0; i < meshes.length; i++) {
    const mesh = meshes[i],
      e = mesh.matrixWorld.elements,
      pts = silhouettes.get(mesh.geometry);
    for (let j = 0; j < pts.length; j += 3)
      y = min(y, pts[j] * e[1] + pts[j + 1] * e[5] + pts[j + 2] * e[9] + e[13]);
  }
  return y;
}

export class CatRig {
  constructor(model, stats, pivot) {
    this.stats = stats;
    this.id = stats.id;
    this.heavy = this.id === 'bilili';
    this.root = new THREE.Group();
    this.root.name = this.id + '_entity';
    this.tilt = new THREE.Group();
    this.inner = new THREE.Group();
    this.root.add(this.tilt);
    this.tilt.add(this.inner);
    this.pivY = pivot;
    this.inner.position.y = -pivot;
    this.tilt.position.y = pivot;
    this.tailX = new Float32Array(3);
    this.tailY = new Float32Array(3);
    this.lastV = V();
    this.chest = V();
    this.pawPhase = new Float32Array(4);
    this.setModel(model);
    this.resetAnimState();
  }

  setModel(model) {
    this.inner.clear();
    this.model = model;
    this.inner.add(model);
    this.nodes = {};
    this.restPos = {};
    this.restRot = {};
    const names = this.heavy ? [...NODES, 'belly'] : NODES;
    for (const name of names) {
      const node = model.getObjectByName(name);
      if (!node) throw Error('Pivô ausente em ' + this.id + ' / ' + name);
      this.nodes[name] = node;
      this.restPos[name] = node.position.clone();
      this.restRot[name] = node.rotation.clone();
    }
    // Dobra relativa a cada pivô, acompanhando o flanco até a pata da frente.
    const targets = [V(0.109, -0.064, -0.079), V(-0.001, -0.003, 0.095), V(-0.018, 0.013, 0.086)];
    let previous = new THREE.Quaternion();
    this.curl = targets.map((target, i) => {
      const axis = i < 2 ? this.restPos[TAIL[i + 1]].clone() : V(0, 0.08, 0.021);
      const q = new THREE.Quaternion().setFromUnitVectors(axis.normalize(), target.normalize());
      const local = previous.clone().invert().multiply(q);
      previous = q;
      return local;
    });
    this.meshes = [];
    this.pawMeshes = PAWS.map((name) => {
      const meshes = [];
      this.nodes[name].traverse((n) => {
        if (n.isMesh) meshes.push(n);
      });
      return meshes;
    });
    model.traverse((m) => {
      if (!m.isMesh) return;
      supportPoints(m.geometry);
      this.meshes.push(m);
    });
    this.trunk = this.meshes.filter((m) => !this.pawMeshes.some((parts) => parts.includes(m)));
    this.snap = true;
  }

  resetAnimState() {
    this.phase = this.visY = this.roll = this.pitch = this.lie = 0;
    this.sq = 1;
    this.sqv = this.by = this.bv = this.bx = this.bvx = this.bz = this.bvz = 0;
    this.lastV.set(0, 0, 0);
    this.tailX.fill(0);
    this.tailY.fill(0);
    this.fold = 0;
    this.lastYaw = this.walk = this.turn = this.slope = this.crouch = this.gallop = 0;
    this.stepIdx = -1;
    this.snap = true;
    this.grounded = false;
  }

  triggerImpactBounce() {
    this.sq = 0.54;
    this.sqv = 0;
    this.by = -0.04;
    this.bv = 1.65;
  }

  triggerLandBounce(strength) {
    this.sqv -= strength * (this.heavy ? 6.2 : 2.8);
    this.bv -= strength * 0.9;
  }

  triggerSelectPop() {
    this.sq = this.heavy ? 0.62 : 0.72;
    this.sqv = this.heavy ? 2.2 : 2.6;
  }

  _setRot(name, rx, ry, rz) {
    const a = this.nodes[name].rotation,
      r = this.restRot[name],
      k = this.mix;
    a.set(lerp(a.x, r.x + rx, k), lerp(a.y, r.y + ry, k), lerp(a.z, r.z + rz, k));
  }

  _setPos(name, dx, dy, dz) {
    const a = this.nodes[name].position,
      p = this.restPos[name],
      k = this.mix;
    a.set(lerp(a.x, p.x + dx, k), lerp(a.y, p.y + dy, k), lerp(a.z, p.z + dz, k));
  }

  beginPose(dt, me, mode, audio) {
    const moving = me.on && !me.act && mode === 'play';
    const speed = moving ? me.sp : 0,
      weight = this.heavy;
    this.mix = this.snap ? 1 : 1 - exp(-dt * (me.act === 'coelho' ? 74 : me.act === 'claw' ? 48 : 32));
    this.walk = damp(this.walk, clamp(speed / (weight ? 1.9 : 2.35)), 21, dt);
    this.gallop = damp(this.gallop, ss(weight ? 2.3 : 2.95, weight ? 4.2 : 5.1, speed), 12, dt);
    this.turn = damp(this.turn, moving ? clamp(me.dyaw, -0.82, 0.82) * this.walk : 0, 10, dt);
    this.slope = damp(this.slope, me.on && me.sup?.step ? -0.275 * sin(me.yaw) : 0, 14, dt);
    this.crouch = damp(this.crouch, me.wind > 0 ? 1 : 0, me.wind ? 50 : 34, dt);
    const stride = lerp(0.48, weight ? 1.04 : 1.14, ss(0, weight ? 4.3 : 5.4, speed));
    this.phase += me.travel / stride;
    me.travel = 0;
    const beat = Math.floor(this.phase * 2);
    if (this.walk > 0.14 && moving && speed > 0.2 && beat !== this.stepIdx) {
      this.stepIdx = beat;
      audio?.step(me.surf, this.id);
    }
    // Quatro tempos na caminhada → diagonais no trote → pares no galope.
    const t = ss(0.45, 2.1, speed),
      run = this.gallop,
      p = this.phase * TAU;
    const lag = lerp(PI * 0.52, 0.16, t);
    this.pawPhase[0] = p;
    this.pawPhase[1] = p + lerp(PI, 0.57, run);
    this.pawPhase[2] = p + PI + lerp(lag, 0.28, run);
    this.pawPhase[3] = p + lerp(lag, PI + 0.84, run);
    this.snap = false;
  }

  tail(dt, me, clock, raise, amp, freq, curl = 0) {
    const dyaw = clamp(angd(this.lastYaw, me.yaw) / max(0.004, dt), -10, 10);
    this.lastYaw = me.yaw;
    this.fold = damp(this.fold, curl, 10, dt);
    for (let i = 0; i < 3; i++) {
      const phase = clock * freq - i * 0.73;
      const x = i === 0 ? raise : me.act === 'coelho' ? -0.58 : 0.12 + 0.06 * sin(phase * 1.2);
      const y = amp * sin(phase) * (0.63 + i * 0.4) - dyaw * 0.024 * (i + 1);
      const rate = me.act === 'coelho' ? 34 : 18 - i * 4;
      this.tailX[i] = damp(this.tailX[i], x, rate, dt);
      this.tailY[i] = damp(this.tailY[i], y, rate, dt);
      this._setRot(TAIL[i], this.tailX[i], this.tailY[i], 0);
      if (this.fold > 0.001) {
        this.nodes[TAIL[i]].quaternion.slerp(this.curl[i], this.fold);
        if (i === 2) this.nodes.tail_tip.rotateY(0.082 * sin(clock * 2.2) * this.fold);
      }
    }
  }

  finishPose(dt, me, clock, mode, G) {
    const stair = me.on && this.grounded && (me.sup?.step || this.wasStep);
    this.visY = stair && abs(me.p.y - this.visY) < 0.32 ? damp(this.visY, me.p.y, 26, dt) : me.p.y;
    this.wasStep = !!me.sup?.step;
    this.grounded = me.on;
    this.root.position.set(me.p.x, this.visY, me.p.z);
    this.root.rotation.y = me.yaw;
    const q = this.sq - this.crouch * (this.heavy ? 0.2 : 0.16);
    const stretch = 1 - q;
    this.tilt.scale.set(1 + stretch * (this.heavy ? 0.58 : 0.45), q, 1 + stretch * 0.43);
    this.tilt.position.y = this.pivY * q;
    this.tilt.rotation.set(this.pitch + this.slope, 0, this.roll - this.turn * 0.136);
    const breath = 0.009 * sin(clock * (this.heavy ? 2.15 : 2.38)) * (1 - this.walk);
    this.nodes.body.scale.set(1 + breath + 0.19 * this.fold, 1 + breath * 0.66 + 0.045 * this.fold, 1);
    for (let i = 0; i < 4; i++) {
      const paw = this.nodes[PAWS[i]];
      paw.scale.y = 1 - this.fold * (mode === 'title' ? 0.17 : 0.55);
      paw.position.y = this.restPos[PAWS[i]].y;
    }
    this.root.updateMatrixWorld(true);
    if (me.on) {
      if (me.act === 'win' || me.act === 'faint' || me.act === 'coelho' || mode === 'title') {
        this.tilt.position.y += this.visY - lowest(this.meshes) + 0.0014;
      } else if ((!me.act || me.act === 'eat' || me.act === 'dig') && abs(this.roll) < 0.28) {
        // Ao inclinar o tronco para comer, dobrar as patas dianteiras
        // deixa o focinho descer sem levantar as duas patas de trás.
        const raise = max(0, this.visY + 0.0014 - lowest(this.trunk));
        this.tilt.position.y += raise;
        for (let i = 0; i < 4; i++) {
          const paw = this.nodes[PAWS[i]];
          const dig = me.act === 'dig' && me.at < 1.35 && i < 2;
          const lift = dig
            ? 0.041 * ss(0.22, 1.02, -paw.rotation.x)
            : max(0, -cos(this.pawPhase[i])) * 0.026 * this.walk;
          const ground = this.visY + lift + 0.00065;
          const floor = lowest(this.pawMeshes[i]) + raise;
          const length = max(0.065, paw.matrixWorld.elements[13] + raise - floor);
          paw.scale.y = clamp(1 + (floor - ground) / length, 0.64, 1.19);
          paw.updateMatrixWorld(true);
          const adjustment = ground - lowest(this.pawMeshes[i]) - raise;
          paw.position.y += clamp(adjustment / max(0.34, paw.parent.matrixWorld.elements[5]), -0.038, 0.036);
        }
      } else {
        // Amortece a chegada e protege as pontas das orelhas no rolamento.
        this.tilt.position.y += max(0, this.visY - lowest(this.meshes));
      }
      this.tilt.updateMatrixWorld(true);
    } else if (me.act === 'solta') {
      // O impulso começa no dorso e termina no referencial das patas.
      const contact = me.p.y - lowest(this.meshes);
      const blend = 1 - ss(0, 0.19, me.at);
      this.tilt.position.y += max(contact * blend, contact + min(0, me.ok.y - me.p.y));
      this.tilt.updateMatrixWorld(true);
    }
    const nodes = this.heavy ? CONTACT_B : CONTACT_Z,
      radii = this.heavy ? RADII_B : RADII_Z;
    for (let i = 0; i < 4; i++) {
      const e = this.nodes[nodes[i]].matrixWorld.elements;
      G.uCat.value[i].set(e[12], e[13] - 0.02, e[14], radii[i]);
    }
    if (me.pr && me.act === 'coelho') {
      const r = me.pr;
      this.chest.set(0, -0.127, 0.072).applyMatrix4(this.nodes.body.matrixWorld);
      r.p.copy(this.chest);
      r.yaw = me.yaw + PI;
    }
  }
}
