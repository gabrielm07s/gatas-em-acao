import { PI, TAU, V, abs, angd, clamp, cos, damp, exp, lerp, max, min, sin, ss } from './math.js';

const TILTS = [0, 0.28, 0.58, 0.9, 1.2, -0.34, -0.68];
const SIDES = [0.45, -0.45, 0.9, -0.9, 1.5, -1.5, 2.2, -2.2];

// Solução analítica de uma mola criticamente amortecida.
// A resposta conserva a velocidade entre quadros, mesmo variando o dt.
class Spring {
  velocity = 0;
  value = 0;

  reset(target) {
    this.velocity = 0;
    this.value = target;
  }

  step(target, freq, dt) {
    const offset = this.value - target;
    const k = this.velocity + freq * offset;
    const fade = exp(-freq * dt);
    this.velocity = (this.velocity - k * freq * dt) * fade;
    return (this.value = target + (offset + k * dt) * fade);
  }
}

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

    this.anchor = V();
    this.sx = new Spring();
    this.sy = new Spring();
    this.sz = new Spring();
    this.azimuth = new Spring();
    this.elevation = new Spring();
    this.recoil = 0;
    this.detail = 0;
    this.detailYaw = 0;
    this.seed = true;
    this.camT = 0;
    this.camUp = 0;
    this.camZ = 0;
    this.camS = 0;
    this.camG = 0;
    this.palcoG = 0;
    this.fovBase = 58;
    this._wLens = this._hLens = this._offset = -1;
    this._fichaY = 0;
    this._frame = 0;
  }

  resetForPlay(startYaw) {
    this.seed = true;
    this.idle = 0;
    this.recoil = 0;
    this.detail = 0;
    this.detailYaw = 0;
    this.yaw = startYaw + PI;
    this.pit = 0.32;
    this.want = 1.75;
    this.dist = 1.75;
    this.camUp = 0;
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
    fov = Math.round(fov * 100) / 100;
    if (w === this._wLens && h === this._hLens && dy === this._offset && fov === this.camera.fov) return;
    this._wLens = w;
    this._hLens = h;
    this._offset = dy;
    this.camera.fov = fov;
    if (dy) this.camera.setViewOffset(w, h, 0, dy, w, h);
    else this.camera.clearViewOffset();
  }

  _cast(yaw, pitch, want) {
    const horizontal = cos(pitch);
    this.dir.set(sin(yaw) * horizontal, sin(pitch), cos(yaw) * horizontal);
    return this.physics.rayCols(this.piv, this.dir, want, 0.085);
  }

  _clip(point) {
    // O olhar real é a última verificação, inclusive após a trepidação.
    this._d.subVectors(point, this.anchor);
    const length = this._d.length();
    if (length < 1e-5) return;
    this._d.multiplyScalar(1 / length);
    const hit = this.physics.rayCols(this.anchor, this._d, length, 0.055);
    if (hit < length) point.copy(this.anchor).addScaledVector(this._d, max(0, hit - 0.008));
  }

  update(dt, game) {
    const { mode, me, clock, keys, ui } = game;
    const visY = game.activeCat.visY;
    this._frame++;
    const largo = window.innerWidth > window.innerHeight;

    if (mode === 'title') {
      const fichaEl = ui.getFichaEl();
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

    // Durante as interações, mostra o focinho e as patas pelo lado livre.
    // A rotação temporária não altera a referência de movimento do jogador.
    const digging = me.act === 'dig',
      eating = me.act === 'eat';
    if ((digging || eating) && !this.interacting) {
      const heading = digging ? PI / 2 : (me.face ?? me.yaw);
      const left = angd(this.yaw, heading + PI - 1.17),
        right = angd(this.yaw, heading + PI + 1.17);
      const dl = this._cast(this.yaw + left, 0.44, 1.4) - abs(left) * 0.27;
      const dr = this._cast(this.yaw + right, 0.44, 1.4) - abs(right) * 0.27;
      this.detailYaw = clamp(dl >= dr ? left : right, -1.19, 1.19);
    }
    this.interacting = digging || eating;
    const finish = digging ? 1.9 : 1.4;
    const target =
      this.interacting && !ui.isDraggingCamera() && !game.calmMotion
        ? ss(0, 0.43, me.at) * (1 - ss(finish - 0.43, finish, me.at))
        : 0;
    this.detail = damp(this.detail, target, 15, dt);
    if (this.detail > 0.001) {
      pit = lerp(pit, digging ? 0.46 : 0.34, this.detail);
      want = lerp(want, min(want, largo ? 1.08 : 1.34), this.detail);
      h = lerp(h, 0.16, this.detail);
    }

    // Aproximação do Coelhinho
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
      this.yaw += angd(this.yaw, me.yaw + 1.26 + 0.47 * sin(me.at * 0.34 - 0.2)) * min(1, dt * 1.5);
      this.pit = damp(this.pit, 0.27, 1.2, dt);
      pit = this.pit;
      want = lerp(1.95, largo ? 1.16 : 1.62, ss(0.2, 4.2, me.at));
      h = 0.135;
      sobe = largo ? 0.093 : 0.088;
    } else if (vence) {
      this.yaw += angd(this.yaw, me.yaw + PI / 2 - 0.18 + 0.46 * sin(me.at * 0.36)) * min(1, dt * 2.2);
      this.pit = pit = damp(this.pit, 0.42, 2, dt);
      want = largo ? 1.45 : 1.8;
      h = 0.1;
      sobe = largo ? 0.143 : 0.103;
    } else if (mode === 'play' && me.sp > 0.8 && this.idle > 1.1 && !ui.isDraggingCamera() && !me.act) {
      const d = angd(this.yaw, me.yaw + PI);
      this.yaw += sin(d) * dt * (ui.isTouchUI() ? 1.5 : 0.85) * clamp(me.sp / 2.5);
      this.pit = damp(this.pit, 0.34, 0.5, dt);
    }

    this.recoil = damp(
      this.recoil,
      me.act === 'land' ? (game.calmMotion ? 0.1 : 0.3) : 0,
      me.act === 'land' ? 17 : 7,
      dt
    );
    want += this.recoil;
    this.camS = damp(this.camS, sobe, 2, dt);
    this._applyLens(this.fovBase - 6 * this.camZ + 7 * this.recoil, Math.round(this.camS * window.innerHeight));

    this.yaw %= TAU;
    const lead = this.detail * 0.117;
    this._v.set(me.p.x + sin(me.yaw) * lead, visY + h, me.p.z + cos(me.yaw) * lead);
    this.anchor.set(me.p.x, me.p.y + (vence ? 0.13 : 0.25), me.p.z);
    if (this.seed || this.piv.distanceToSquared(this._v) > 1.44) {
      this.seed = false;
      this.azimuth.reset(this.yaw);
      this.elevation.reset(pit);
      this.sx.reset(this._v.x);
      this.sy.reset(this._v.y);
      this.sz.reset(this._v.z);
    }
    // O azimute da entrada também orienta o movimento. A câmera acompanha pelo arco curto.
    const yaw = this.azimuth.step(
      this.azimuth.value + angd(this.azimuth.value, this.yaw + this.detailYaw * this.detail),
      vence ? 8 : 45,
      dt
    );
    pit = this.elevation.step(pit, vence ? 9 : 36, dt);
    this.piv.set(
      this.sx.step(this._v.x, 36, dt),
      this.sy.step(this._v.y, me.on ? 21 : 26, dt),
      this.sz.step(this._v.z, 36, dt)
    );
    this._clip(this.piv);

    // Prefere a órbita escolhida. Perto de obstáculos busca uma vista mais alta.
    let best = this._cast(yaw, pit, want),
      tilt = 0;
    if (best < want - 0.04) {
      for (let i = 1; i < TILTS.length; i++) {
        const p = clamp(pit + TILTS[i], -0.52, 1.49);
        const score = this._cast(yaw, p, want) - abs(p - pit) * 0.41;
        if (score > best + 0.05) {
          best = score;
          tilt = p - pit;
        }
        if (best > want - 0.15) break;
      }
    }
    if (!vence && best < 0.48 && this.idle > 0.35) {
      if (!this.camG) {
        for (let i = 0; i < SIDES.length; i++) {
          const g = SIDES[i];
          const d = max(this._cast(yaw + g, pit, want), this._cast(yaw + g, pit - 0.4, want)) - abs(g) * 0.06;
          if (d > best + 0.06) {
            best = d;
            this.camG = Math.sign(g);
          }
        }
      }
      this.yaw += this.camG * dt * 2.4;
    } else this.camG = 0;

    this.camUp = damp(this.camUp, tilt, tilt ? 10 : 6, dt);
    pit = clamp(pit + this.camUp, -0.52, 1.49);
    let hit = this._cast(yaw, pit, want);
    if (hit < 0.32 && tilt !== 0) {
      // A proteção contra recorte tem prioridade durante uma curva no canto.
      const adjusted = this.elevation.value + tilt;
      if (this._cast(yaw, adjusted, want) > 0.52) {
        pit = adjusted;
        this.camUp = tilt;
      }
      hit = this._cast(yaw, pit, want);
    }
    hit = hit < want ? max(0.025, hit - 0.015) : want;
    this.dist = min(hit, damp(this.dist, hit, this.recoil > 0.08 ? 12 : 6, dt));
    this.camera.position.copy(this.piv).addScaledVector(this.dir, this.dist);

    this.shake = max(0, this.shake - dt * 2.1);
    const s = this.shake * this.shake * 0.055;
    const q = clock * 47;
    this.shk.set(sin(q * 1.1) * s, sin(q * 1.7 + 2) * s, sin(q * 1.3 + 4) * s);
    const pos = this.camera.position.add(this.shk);
    this._clip(pos);
    const bounds = this.physics.bounds;
    pos.set(
      clamp(pos.x, 0.065, bounds.w - 0.065),
      clamp(pos.y, 0.065, bounds.top - 0.065),
      clamp(pos.z, 0.065, bounds.d - 0.065)
    );

    this._w.copy(this.piv).addScaledVector(this.dir, -0.35);
    this._w.y -= 0.02;
    this.camera.lookAt(this._w);
    this.camera.rotation.z += sin(q * 0.9) * s * 0.35;
  }
}
