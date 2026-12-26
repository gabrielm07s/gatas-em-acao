import * as THREE from 'three';
import { PI, TAU, V, abs, angd, clamp, cos, damp, exp, lerp, max, min, sin, ss } from './math.js';

const UP = V(0, 1, 0);

export class ThirdPersonCamera {
  constructor(camera, physics) {
    this.camera = camera;
    this.physics = physics;

    this.yaw = 0;
    this.pit = 0.32;
    this.want = 1.75;
    this.dist = 1.75;
    this.idle = 9;
    this.shake = 0;

    this.piv = V(0, 0, 0);
    this.dir = V(0, 0, 0);
    this.shk = V(0, 0, 0);
    this._v = V();
    this._w = V();
    this._d = V();

    this.camT = 0;
    this.camUp = 0;
    this.camL = 0;
    this.camZ = 0;
    this.camS = 0;
    this.camG = 0;
    this.palcoG = 0;
    this.fovBase = 58;
    this._lensKey = '';
    this._fichaY = 0;
    this._frame = 0;
  }

  resetForPlay(startYaw) {
    this.yaw = startYaw + PI;
    this.pit = 0.32;
    this.want = 1.75;
    this.dist = 1.75;
    this.camUp = 0;
    this.camL = 0;
    this.camZ = 0;
    this.camS = 0;
    this.camG = 0;
    this.shake = 0;
  }

  turn(dx, dy, k) {
    this.yaw -= dx * k;
    this.pit = clamp(this.pit + dy * k * 0.8, -0.25, 1.25);
    this.idle = 0;
  }

  zoomWheel(deltaY) {
    this.want = clamp(this.want * exp(deltaY * 0.001), 1.0, 3.2);
  }

  addShake(amount) {
    this.shake = max(this.shake, amount);
  }

  setBaseFov(fov) {
    this.fovBase = fov;
  }

  _applyLens(fov, dy = 0) {
    const w = window.innerWidth;
    const h = window.innerHeight;
    const k = `${fov.toFixed(2)}|${dy}|${w}|${h}`;
    if (k === this._lensKey && this.camera.fov === fov) return;
    this._lensKey = k;
    this.camera.fov = fov;
    if (dy) this.camera.setViewOffset(w, h, 0, dy, w, h);
    else this.camera.clearViewOffset();
    this.camera.updateProjectionMatrix();
  }

  update(dt, { mode, me, visY, clock, keys, touchUI, isDragging, fichaEl }) {
    this._frame++;
    const largo = window.innerWidth > window.innerHeight;

    if (mode === 'title') {
      const Z = me.g.id === 'zilu';
      this.camT += dt;
      this.palcoG *= exp(-dt * 0.25);
      if (!largo && (this._frame % 15 === 0 || !this._fichaY) && fichaEl) {
        this._fichaY = fichaEl.getBoundingClientRect().top;
      }
      const v = clamp((this._fichaY || window.innerHeight * 0.5) / window.innerHeight, 0.2, 0.7);
      this._applyLens(this.fovBase, largo ? 0 : Math.round(window.innerHeight * (0.5 - v * 0.56)));

      const a = me.yaw + 0.62 + (Z ? 0.5 : 0.42) * sin(this.camT * 0.16) + this.palcoG;
      const alto = me.p.y + (Z ? 0.22 : 0.19);
      this.piv.set(me.p.x, alto, me.p.z);
      const d = largo
        ? Z
          ? 1.08
          : 1.12
        : max(Z ? 1.28 : 1.36, (Z ? 0.52 : 0.42) / (v * 0.74 * 2 * Math.tan((this.fovBase * PI) / 360)));
      this.camera.position.set(
        this.piv.x + sin(a) * d,
        this.piv.y + (Z ? 0.16 : 0.24) + 0.04 * sin(this.camT * 0.2),
        this.piv.z + cos(a) * d
      );
      const sx = largo ? -0.34 : 0;
      this.piv.x += cos(a) * sx;
      this.piv.z -= sin(a) * sx;
      this.camera.lookAt(this.piv);
      return;
    }

    this.idle += dt;
    const keyTurn = (keys.has('KeyQ') ? 1 : 0) - (keys.has('KeyE') ? 1 : 0);
    if (keyTurn) {
      this.yaw += keyTurn * dt * 2.4;
      this.idle = 0;
    }

    const vence = me.act === 'win';
    const Z = me.g.id === 'zilu';
    let pit = this.pit;
    let want = this.want * (largo ? 1 : 1.15);
    let h = Z ? 0.4 : 0.36;

    // Close-up framing during Ziluzinha's Coelhinho grab
    this.camZ = damp(
      this.camZ,
      me.act === 'coelho' ? 1 : me.act === 'bote' && me.alvo ? 0.45 : 0,
      me.act === 'coelho' ? 9 : 5,
      dt
    );
    if (this.camZ > 0.002) {
      pit = lerp(pit, max(pit, 0.52), this.camZ);
      want = lerp(want, min(want, largo ? 1.0 : 1.22), this.camZ);
      h = lerp(h, 0.17, this.camZ);
    }

    let sobe = 0;
    if (vence && Z) {
      this.yaw += angd(this.yaw, me.yaw + 1.72 + 0.1 * sin(clock * 0.21)) * min(1, dt * 1.5);
      this.pit = damp(this.pit, 0.27, 1.2, dt);
      pit = this.pit;
      want = lerp(1.95, largo ? 1.16 : 1.62, ss(0.2, 4.2, me.at));
      h = 0.1;
      sobe = largo ? 0.093 : 0.088;
    } else if (vence) {
      this.yaw += angd(this.yaw, me.yaw + PI / 2 - 0.18 + 0.3 * sin(clock * 0.3)) * min(1, dt * 2.2);
      this.pit = pit = damp(this.pit, 0.42, 2, dt);
      want = largo ? 1.45 : 1.8;
      h = 0.1;
      sobe = largo ? 0.143 : 0.103;
    } else if (mode === 'play' && me.sp > 0.8 && this.idle > 1.1 && !isDragging && !me.act) {
      const d = angd(this.yaw, me.yaw + PI);
      this.yaw += sin(d) * dt * (touchUI ? 1.5 : 0.85) * clamp(me.sp / 2.5);
      this.pit = damp(this.pit, 0.34, 0.5, dt);
    }

    this.camS = damp(this.camS, sobe, 2, dt);
    this._applyLens(this.fovBase - 8 * this.camZ, Math.round(this.camS * window.innerHeight));

    this.yaw %= TAU;
    let yaw = this.yaw;

    this._v.set(me.p.x, visY + h, me.p.z);
    this.piv.x = damp(this.piv.x, this._v.x, 18, dt);
    this.piv.z = damp(this.piv.z, this._v.z, 18, dt);
    this.piv.y = damp(this.piv.y, this._v.y, 11, dt);
    if (this.piv.distanceTo(this._v) > 1.2) this.piv.copy(this._v);

    const raio = (p, l) =>
      this.physics.rayCols(
        this._d.set(this.piv.x, this.piv.y + l, this.piv.z),
        this.dir.set(sin(yaw) * cos(p), sin(p), cos(yaw) * cos(p)),
        want,
        0.085
      );

    let bs = -9;
    let alvo = 0;
    let alvoL = 0;
    const testa = (u, l) => {
      const p = min(1.5, pit + u);
      const s = raio(p, l) - abs(p - pit) * 0.45 - l * 0.3;
      if (s > bs + 0.05) {
        bs = s;
        alvo = p - pit;
        alvoL = l;
      }
    };

    if (vence) {
      testa(0, 0);
    } else {
      for (const u of [0, 0.3, 0.6, 0.9]) testa(u, 0);
      if (bs < want * 0.62) {
        const teto = this.physics.rayCols(this.piv, UP, 1.15, 0.12) - 0.04;
        for (const l of [0, 0.3, 0.6, 0.95]) {
          if (l < teto) {
            for (const u of l ? [0, 0.3, 0.6] : [1.18, -0.32, -0.64]) testa(u, l);
          }
        }
      }
    }

    if (!vence && bs < 0.46 && this.idle > 0.35) {
      if (!this.camG) {
        let m = bs;
        for (const g of [0.45, -0.45, 0.9, -0.9, 1.5, -1.5, 2.2, -2.2]) {
          yaw = this.yaw + g;
          const d = max(raio(pit, 0), raio(pit - 0.4, 0)) - abs(g) * 0.06;
          if (d > m + 0.06) {
            m = d;
            this.camG = Math.sign(g);
          }
        }
      }
      this.yaw += this.camG * dt * 2.4;
      yaw = this.yaw;
    } else {
      this.camG = 0;
    }

    this.camUp = damp(this.camUp, alvo, 6, dt);
    this.camL = damp(this.camL, alvoL, 6, dt);
    if (this.camL > 0.01) {
      this.camL = min(this.camL, max(0, this.physics.rayCols(this.piv, UP, this.camL + 0.04, 0.12) - 0.04));
    }
    pit = min(1.5, pit + this.camUp);
    const hit = max(0.06, raio(pit, this.camL) - 0.03);
    this.dist = hit < this.dist ? damp(this.dist, hit, 40, dt) : damp(this.dist, hit, 5, dt);
    if (this.dist > hit) this.dist = hit;

    this.camera.position.copy(this.piv).addScaledVector(this.dir, this.dist);
    this.camera.position.y += this.camL;

    this.shake = max(0, this.shake - dt * 2.1);
    const s = this.shake * this.shake * 0.055;
    const q = clock * 47;
    this.shk.set(sin(q * 1.1) * s, sin(q * 1.7 + 2) * s, sin(q * 1.3 + 4) * s);
    this.camera.position.add(this.shk);

    this._w.copy(this.piv).addScaledVector(this.dir, -0.35);
    this._w.y += this.camL * 0.12 - 0.02;
    this.camera.lookAt(this._w);
    this.camera.rotation.z += sin(q * 0.9) * s * 0.35;
  }
}
