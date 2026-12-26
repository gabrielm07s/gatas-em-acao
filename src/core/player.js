import * as particles from '../shaders/particlePresets.js';
import * as THREE from 'three';
import { PI, R, V, abs, angd, atan2, clamp, cos, damp, exp, floor, hypot, lerp, max, min, sin } from './math.js';
import { GRAVITY } from './physics.js';
import * as combat from './combat.js';

const MEOW_FLOOR = { bilili: [1.5, 1.8, 0.4], zilu: [0.35, 1.9, 1] };
const MEOW_WAVE = { bilili: [2, 1.1, 1.3], zilu: [1.9, 1.05, 0.4] };
const WAVE_TURN = new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), PI / 2);
const PARADA = ['eat', 'dig', 'land', 'hurt', 'bote', 'coelho', 'win'];
const ZOOM_TRAIL = {
  k: 2,
  sz: 0.045,
  s: 0.2,
  up: 0.3,
  g: 0,
  cs: [
    [1.5, 1.8, 0.35],
    [1.8, 0.7, 0.9]
  ],
  d: 0.45
};

export function heal(game, hpGain, enGain) {
  game.me.hp = min(100, game.me.hp + hpGain);
  game.me.en = min(100, game.me.en + enGain);
  game.fx.puff(6, game.me.p.x, game.me.p.y + 0.4, game.me.p.z, particles.heal);
}

function meow(game) {
  const me = game.me;
  me.meow = 0.95;
  game.scent.meow(game.clock);
  game.audio.meow(me.g.id);
  const p = game.effectPoint;
  p.set(me.p.x, me.p.y + 0.03, me.p.z);
  game.fx.ring(p, 7, 0.9, 1, MEOW_FLOOR[me.g.id]);
  p.set(me.p.x + sin(me.yaw) * 0.25, me.p.y + 0.36, me.p.z + cos(me.yaw) * 0.25);
  game.waveRotation.multiplyQuaternions(game.camera.quaternion, WAVE_TURN);
  game.fx.ring(p, 1.5, 0.6, 1, MEOW_WAVE[me.g.id], null, game.waveRotation);
  let revealed = 0;
  for (const r of game.roaches.roaches) {
    if (!r.dead && r.st !== 'preso' && abs(r.p.y - me.p.y) < 1.6 && hypot(r.p.x - me.p.x, r.p.z - me.p.z) < 6.5) {
      r.mark = 4.5;
      revealed++;
      if (r.st === 'hide' || r.st === 'idle') game.roaches.flee(r, 1.4, game.audio);
      else if (!r.brave) game.roaches.flee(r, 1, game.audio);
    }
  }
  if (revealed) game.bugReply = 0.22;
}

export function stepPlayer(game, dt) {
  const me = game.me,
    g = me.g;
  let a = me.act;
  const free = !a || a === 'claw';
  let mx =
    game.inp.x +
    (game.keys.has('KeyD') || game.keys.has('ArrowRight') ? 1 : 0) -
    (game.keys.has('KeyA') || game.keys.has('ArrowLeft') ? 1 : 0);
  let my =
    game.inp.y +
    (game.keys.has('KeyW') || game.keys.has('ArrowUp') ? 1 : 0) -
    (game.keys.has('KeyS') || game.keys.has('ArrowDown') ? 1 : 0);

  if (game.mode !== 'play' || me.dead) mx = my = 0;
  const ml = min(1, hypot(mx, my));
  let wx = 0;
  let wz = 0;
  if (ml > 0.05) {
    const n = hypot(mx, my);
    mx /= n;
    my /= n;
    const s = sin(game.camCtrl.yaw);
    const c = cos(game.camCtrl.yaw);
    wx = -s * my + c * mx;
    wz = -c * my - s * mx;
  }

  if (game.mode === 'play' && !me.dead) {
    if (game.inp.jump) {
      me.buf = 0.14;
      game.inp.jump = 0;
    }
    if (game.inp.meow) {
      game.inp.meow = 0;
      if (me.meow <= 0) meow(game);
    }
    if (game.inp.use) {
      game.inp.use = 0;
      const u = game.items.getUsefulNearby(me, game.litterCd);
      if (u) {
        if (u.k === 'eat') {
          game.setAction('eat');
          me.bowl = u.b;
          me.face = atan2(u.b.x - me.p.x, u.b.z - me.p.z);
        } else {
          game.setAction('dig');
        }
      }
    }
    if (game.inp.slam) {
      game.inp.slam = 0;
      if (free && !me.cool && !me.wind && me.act === a) {
        if (me.en >= 20) {
          me.en -= 20;
          if (g.id === 'zilu') combat.pounce(game, ml > 0.05 ? atan2(wx, wz) : me.yaw);
          else combat.startSlam(game);
        } else {
          game.say(g.vazio, 1.2);
          me.cool = 0.4;
        }
      }
    }
    if (game.inp.claw) {
      game.inp.claw = 0;
      if (me.act === a && (!a || (a === 'claw' && me.at > g.rec))) {
        me.combo = me.comboT > 0 ? (me.combo + 1) % 3 : 0;
        me.comboT = 0.55;
        game.setAction('claw');
        game.audio.claw(me.combo, g.id);
        const r = combat.findTarget(game, 1.15);
        if (r) me.face = atan2(r.p.x - me.p.x, r.p.z - me.p.z);
        const f = me.face ?? me.yaw;
        const k = r ? clamp(hypot(r.p.x - me.p.x, r.p.z - me.p.z) - 0.3, 0, 0.6) * 4.2 : 1.1;
        me.v.x = lerp(me.v.x, sin(f) * k, 0.8);
        me.v.z = lerp(me.v.z, cos(f) * k, 0.8);
        game.fx.triggerClaw(me.combo);
      }
    }
  } else {
    game.inp.jump = game.inp.claw = game.inp.slam = game.inp.meow = game.inp.use = 0;
  }

  a = me.act;
  if (me.on) me.coy = 0.1;
  if (me.buf && me.coy && (!a || a === 'claw') && !me.wind) {
    me.buf = me.coy = 0;
    me.wind = g.peso > 0.8 ? 0.062 : 0.04;
  }
  if (a && a !== 'claw') me.wind = 0;
  if (me.wind > 0 && (me.wind -= dt) <= 0) {
    me.wind = me.coy = 0;
    me.v.y = me.zoom ? g.puloZ : g.pulo;
    me.on = false;
    game.audio.pulo(g.id);
    if (g.peso > 0.8) {
      game.fx.puff(5, me.p.x, me.p.y + 0.02, me.p.z, particles.jump);
    }
  }

  const top =
    (me.zoom ? g.velZ : g.vel) *
    (a === 'claw' ? 0.45 : 1) *
    (PARADA.includes(a) || me.dead ? 0 : 1) *
    (a === 'up' || a === 'down' ? 0.55 : a === 'solta' ? 0.5 : 1);
  const soft = me.surf === 'macio' || me.surf === 'areia';
  const ac = me.on ? (soft ? g.acM : me.zoom ? g.acZ : g.ac) : g.ar;
  const fr = me.on ? (soft ? g.frM : me.zoom ? g.frZ : g.fr) : 0.8;

  if (ml > 0.05 && top) {
    me.v.x += clamp(wx * top * ml - me.v.x, -ac * dt, ac * dt);
    me.v.z += clamp(wz * top * ml - me.v.z, -ac * dt, ac * dt);
    me.face = null;
  } else {
    const f = exp(-(me.on || a ? fr : g.arS) * dt);
    me.v.x *= f;
    me.v.z *= f;
  }

  if (a === 'eat' && me.bowl && me.at < 0.42) {
    // Alinha o focinho com a ração sem atravessar o colisor do pote.
    const reach = g.peso > 0.8 ? 0.271 : 0.252;
    me.v.x = clamp((me.bowl.x - me.p.x - sin(me.face) * reach) * 12, -1.15, 1.15);
    me.v.z = clamp((me.bowl.z - me.p.z - cos(me.face) * reach) * 12, -1.15, 1.15);
  }
  const want = me.face ?? (ml > 0.05 && top ? atan2(wx, wz) : null);
  if (want != null) {
    const d = angd(me.yaw, want);
    me.dyaw = d;
    const rate = a === 'claw' || a === 'bote' ? 26 : a === 'coelho' ? 16 : g.giro;
    me.yaw += clamp(d * rate * dt, -abs(d), abs(d));
  } else {
    me.dyaw = 0;
  }

  if (a === 'up') {
    me.v.y -= GRAVITY * 0.55 * dt;
    if (me.v.y < 0.5 || me.at > 0.42) {
      game.setAction('down');
      me.v.y = -9.5;
      const r = combat.findTarget(game, 1.6, false);
      if (r) {
        const h = game.physics.groundAt(me.p.x, me.p.z, me.p.y, 0.1);
        const t = max(0.09, (me.p.y - max(h, r.p.y)) / 10.5);
        me.v.x = clamp((r.p.x - me.p.x) / t, -6, 6);
        me.v.z = clamp((r.p.z - me.p.z) / t, -6, 6);
      } else {
        me.v.x *= 0.4;
        me.v.z *= 0.4;
      }
    }
  }
  if (a === 'bote') combat.stepPounce(game);
  if (a === 'coelho') combat.stepKicks(game, dt);

  const holdJump = game.keys.has('Space') || game.ui.isTouchUI();
  const gravity = GRAVITY * (a === 'down' ? 1.6 : me.v.y > 0 && !holdJump && a == null ? 1.35 : 1);
  const wasOn = me.on,
    oldX = me.p.x,
    oldZ = me.p.z;
  game.physics.moveBody(me, dt, me.on ? 0.21 : g.borda, gravity);
  game.physics.fitCat(me);
  const path = hypot(me.p.x - oldX, me.p.z - oldZ);
  const sp = min(path / dt, hypot(me.v.x, me.v.z));
  if (me.on && !me.act) me.travel += min(path, sp * dt);

  if (me.on && !wasOn && me.vy0 < -1.5) {
    const k = clamp(-me.vy0 / 9);
    if (a === 'down') combat.landSlam(game);
    else {
      game.audio.pouso(k, g.id, me.surf);
      game.activeCat.triggerLandBounce(k);
      if (k * g.peso > 0.35) {
        game.fx.puff(floor(4 + k * 8), me.p.x, me.p.y + 0.01, me.p.z, particles.landing);
      }
    }
  } else if (a === 'down' && me.on) {
    combat.landSlam(game);
  }

  if (a === 'down' && me.at > 1.6) game.setAction(null);
  if (a === 'claw') {
    if (!me.did && me.at > 0.08) {
      me.did = true;
      combat.claw(game);
    }
    if (me.at > g.tU) {
      game.setAction(null);
      me.face = null;
    }
  }
  if ((a === 'land' && me.at > 0.3) || (a === 'hurt' && me.at > 0.24) || (a === 'solta' && me.at > 0.32)) {
    game.setAction(null);
    me.face = null;
  }

  if (a === 'eat') {
    if (me.at > 0.3 && floor(me.at / 0.19) !== floor((me.at - dt) / 0.19) && me.at < 1.3) {
      game.audio.crunch();
      game.fx.puff(3, me.bowl.x, me.bowl.y + 0.06, me.bowl.z, particles.crunch);
    }
    if (me.at > 1.4) {
      game.items.consumeBowl(me.bowl);
      heal(game, 40, 55);
      game.audio.cura();
      game.audio.ron(1.1, 0.25);
      game.setAction(null);
      me.face = null;
    }
  }

  if (a === 'dig' && game.items.litter) {
    const lit = game.items.litter;
    me.p.x = damp(me.p.x, lit.x, 9, dt);
    me.p.z = damp(me.p.z, lit.z, 9, dt);
    me.yaw += angd(me.yaw, PI / 2) * min(1, dt * 9);
    if (me.at > 0.25 && me.at < 1.35 && floor(me.at / 0.15) !== floor((me.at - dt) / 0.15)) {
      game.audio.dig();
      game.fx.puff(9, me.p.x + sin(me.yaw) * 0.12, me.p.y + 0.06, me.p.z, particles.dig, -sin(me.yaw) * 0.9);
    }
    if (me.at > 1.9) {
      me.en = 100;
      me.zoom = 10;
      game.litterCd = 25;
      game.setAction(null);
      game.audio.zoom();
      game.say('Zoomies!', 1.4);
      game.fx.puff(16, me.p.x, me.p.y + 0.2, me.p.z, particles.zoom);
    }
  }

  if (me.zoom && me.on && sp > 2 && R() < dt * 40) {
    game.fx.puff(
      1,
      me.p.x - sin(me.yaw) * 0.25,
      me.p.y + 0.05 + R() * 0.2,
      me.p.z - cos(me.yaw) * 0.25,
      ZOOM_TRAIL
    );
  }

  me.sp = sp;
  me.ml = ml;
}
