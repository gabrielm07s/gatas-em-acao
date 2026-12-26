import * as particles from '../shaders/particlePresets.js';
import { PI, abs, angd, atan2, clamp, cos, exp, hypot, lerp, max, min, rr, sin, ss } from './math.js';
import { GRAVITY } from './physics.js';
import { COELHO_KICKS, COELHO_STEP } from '../entities/ziluzinha.js';

const SLAM_GLOW = [2.3, 1.7, 1];
const KICK_GLOW = [0.7, 2.1, 1.2];
const KNOCKOUT_ANGLES = [0, 0.9, -0.9, 1.8, -1.8];

// A Unhada e o bote favorecem a direção do olhar. A queda é radial.
export function findTarget(game, radius, directional = true) {
  const { me, physics } = game;
  let best = null;
  let score = directional ? radius * 1.35 : radius;
  for (const target of game.roaches.roaches) {
    if (target.dead) continue;
    const dx = target.p.x - me.p.x,
      dz = target.p.z - me.p.z;
    const d = hypot(dx, dz);
    const dy = abs(target.p.y - me.p.y);
    if (d > radius || (directional ? dy > 1.2 : dy >= 1.3)) continue;
    const value = directional ? d * (1.35 - 0.35 * cos(angd(me.yaw, atan2(dx, dz)))) : d;
    if (value < score && physics.visivel(me.p, target.p)) {
      best = target;
      score = value;
    }
  }
  return best;
}

// ---- Especial Bilili: Barrigada ----
export function startSlam(game) {
  const me = game.me;
  game.setAction('up');
  me.rs = angd(me.yaw, game.camCtrl.yaw) > 0 ? 1 : -1;
  me.on = false;
  me.v.y = me.v.y > 1 ? max(me.v.y, 3.4) : 4.7;
  me.v.x *= 0.75;
  me.v.z *= 0.75;
  game.audio.pulo('bilili');
  game.audio.meow('bilili', 1.5, 0.28);
}

export function landSlam(game) {
  const me = game.me;
  const F2 = game.level.meta.floor2Y;
  game.setAction('land');
  me.v.x *= 0.15;
  me.v.z *= 0.15;
  game.cats.bilili.triggerImpactBounce();
  game.audio.slam();

  const s =
    me.sup && ((me.sup.y1 > 0.25 && me.sup.y1 < F2 - 0.1) || me.sup.y1 > F2 + 0.25) && !me.sup.step
      ? me.sup
      : null;
  const p = game.effectPoint.set(me.p.x, (me.sup?.y1 ?? me.p.y) + 0.004, me.p.z);
  game.fx.ring(p, 3.1, 0.62, 0, SLAM_GLOW, me.sup?.step ? me.sup : s);
  game.post.shockAt(p);
  game.camCtrl.addShake(game.calmMotion ? 0.1 : 0.55);
  game.fx.puff(22, p.x, p.y, p.z, particles.slamDust);
  game.fx.puff(9, p.x, p.y, p.z, particles.slamSpark);
  if (navigator.userActivation?.hasBeenActive) navigator.vibrate?.(40);

  game.hitstop = max(game.hitstop, 0.07);
  for (const r of game.roaches.roaches) {
    if (r.dead) continue;
    const dx = r.p.x - me.p.x;
    const dz = r.p.z - me.p.z;
    const d = hypot(dx, dz);
    if (d < 1.08 + r.hw && abs(r.p.y - me.p.y) < 0.45 && game.physics.visivel(me.p, r.p)) {
      game.bateRoach(r, lerp(75, 32, ss(0.25, 1.08, d)), 'slam', dx / (d || 1), dz / (d || 1), 2.4);
    }
  }
  for (const o of game.level.props) {
    const dx = o.p.x - me.p.x;
    const dz = o.p.z - me.p.z;
    const d = hypot(dx, dz) || 0.01;
    if (d < 1.3 && abs(o.p.y - me.p.y) < 0.5 && game.physics.visivel(me.p, o.p)) {
      const k = 1.3 - d;
      game.level.kickProp(o, (dx / d) * k * 1.7, 1.6 + k * 1.5, (dz / d) * k * 1.7);
      game.audio.drop(o.som, 0.32);
    }
  }
}

// ---- Especial Ziluzinha: Coelhinho ----
export function pounce(game, dir) {
  const me = game.me;
  const r = findTarget(game, 2.4);
  game.setAction('bote');
  me.alvo = r;
  me.pr = null;
  me.on = false;
  game.audio.bote();
  me.gira = !r;
  if (r) {
    const dx = r.p.x - me.p.x;
    const dz = r.p.z - me.p.z;
    me.T = clamp(hypot(dx, dz) / 7.5, 0.13, 0.32);
    me.face = atan2(dx, dz);
    me.v.y = clamp((r.p.y - me.p.y) / me.T + GRAVITY * me.T * 0.5 + 0.35, 1.2, 6);
  } else {
    me.en = min(100, me.en + 10);
    me.face = dir;
    me.v.x = sin(dir) * 5.2;
    me.v.z = cos(dir) * 5.2;
    me.v.y = 2.55;
  }
  game.fx.puff(7, me.p.x, me.p.y + 0.04, me.p.z, particles.pounceDust);
}

export function stepPounce(game) {
  const me = game.me;
  const r = me.alvo;
  if (r && !r.dead) {
    const dx = r.p.x - me.p.x;
    const dz = r.p.z - me.p.z;
    const d = hypot(dx, dz) || 0.01;
    const v = min(9.5, max(0, d - 0.08) / max(0.035, me.T - me.at));
    me.v.x = (dx / d) * v;
    me.v.z = (dz / d) * v;
    me.face = atan2(dx, dz);
    if (d < 0.3 + r.hw && abs(r.p.y - me.p.y) < 0.62 && game.physics.visivel(me.p, r.p)) {
      grab(game, r);
      return;
    }
    if (me.at > me.T + 0.24) me.alvo = null;
  }
  if ((me.on && me.at > 0.1) || me.at > 0.85) {
    game.setAction(null);
    me.face = null;
  }
}

function grab(game, r) {
  const me = game.me;
  game.setAction('coelho');
  me.pr = r;
  me.n = 0;
  me.alvo = null;
  Object.assign(r, { st: 'preso', wing: 0, on: false, show: 2, flash: 0.6 });
  r.v.set(0, 0, 0);
  me.rs = abs(angd(me.yaw, game.camCtrl.yaw - PI / 2)) <= abs(angd(me.yaw, game.camCtrl.yaw + PI / 2)) ? 1 : -1;
  me.face = game.camCtrl.yaw - me.rs * (PI / 2);
  me.v.x *= 0.2;
  me.v.z *= 0.2;
  game.hitstop = max(game.hitstop, 0.04);
  game.camCtrl.addShake(0.2);
  game.audio.agarra();
  game.fx.puff(8, r.p.x, r.p.y + 0.08, r.p.z, particles.grab);
}

export function stepKicks(game, dt) {
  const me = game.me;
  const r = me.pr;
  const f = exp(-9 * dt);
  me.v.x *= f;
  me.v.z *= f;
  if (!r) {
    game.setAction('solta');
    return;
  }
  const c = game.effectPoint.copy(r.p);
  if (me.at > 0.17 + me.n * COELHO_STEP && me.n < COELHO_KICKS) {
    const i = me.n++;
    r.hp = max(1, r.hp - 8);
    r.flash = 0.28;
    r.show = 2.5;
    game.audio.chute(i);
    game.camCtrl.addShake(game.calmMotion ? 0.05 : 0.15);
    if (navigator.userActivation?.hasBeenActive) navigator.vibrate?.(9);
    game.fx.puff(3, c.x, c.y, c.z, particles.kickChips);
    game.fx.puff(3, c.x, c.y, c.z, particles.kickSpark);
    game.fx.puff(2, me.p.x, me.p.y + 0.16, me.p.z, particles.fur);
    game.fx.triggerCoelhoSlash(i, c, game.camera);
  }
  if (me.at > 0.17 + COELHO_KICKS * COELHO_STEP + 0.07) {
    knockout(game, r);
  }
}

function knockout(game, r) {
  const me = game.me;
  const F2 = game.level.meta.floor2Y;
  const f = me.yaw + PI + rr(-0.35, 0.35);
  let lado = f;
  const q = game.effectPoint;
  for (let i = 0; i < KNOCKOUT_ANGLES.length; i++) {
    const a = f + KNOCKOUT_ANGLES[i];
    q.set(r.p.x + sin(a) * 0.7, r.p.y + 0.1, r.p.z + cos(a) * 0.7);
    if (game.physics.visivel(me.p, q) && !game.physics.foraDaCasa(q)) {
      lado = a;
      break;
    }
  }

  me.pr = null;
  r.p.y = me.p.y + 0.16;
  game.hitstop = max(game.hitstop, 0.1);
  game.camCtrl.addShake(game.calmMotion ? 0.12 : 0.5);
  game.audio.ko();
  game.bateRoach(r, 60, 'coelho', sin(lado), cos(lado), 3.3);
  const s =
    me.sup && ((me.sup.y1 > 0.25 && me.sup.y1 < F2 - 0.1) || me.sup.y1 > F2 + 0.25) && !me.sup.step
      ? me.sup
      : null;
  if (me.on) game.fx.ring(q.set(me.p.x, me.p.y + 0.016, me.p.z), 1.7, 0.42, 0, KICK_GLOW, s);
  game.fx.puff(12, r.p.x, r.p.y + 0.08, r.p.z, particles.knockout);
  if (navigator.userActivation?.hasBeenActive) navigator.vibrate?.(35);
  game.setAction('solta');
  me.v.y = 1.75;
  me.on = false;
}

export function claw(game) {
  const me = game.me;
  const fx = sin(me.yaw);
  const fz = cos(me.yaw);
  let any = false;
  for (const r of game.roaches.roaches) {
    if (r.dead || r.st === 'preso') continue;
    const dx = r.p.x - me.p.x;
    const dz = r.p.z - me.p.z;
    const d = hypot(dx, dz) || 0.01;
    if (
      d < 0.74 + r.hw &&
      (dx * fx + dz * fz) / d > 0.1 &&
      r.p.y - me.p.y > -0.35 &&
      r.p.y - me.p.y < 0.75 &&
      game.physics.visivel(me.p, r.p)
    ) {
      any = true;
      game.bateRoach(
        r,
        me.g.unha[me.combo],
        'claw',
        lerp(dx / d, fx, 0.5),
        lerp(dz / d, fz, 0.5),
        me.combo === 2 ? 3.4 : 2
      );
    }
  }
  for (const o of game.level.props) {
    const dx = o.p.x - me.p.x;
    const dz = o.p.z - me.p.z;
    const d = hypot(dx, dz) || 0.01;
    if (
      d < 0.55 &&
      (dx * fx + dz * fz) / d > 0.2 &&
      abs(o.p.y - me.p.y - 0.1) < 0.3 &&
      game.physics.visivel(me.p, o.p)
    ) {
      game.level.kickProp(o, fx * 2.1, 1.3, fz * 2.1);
      game.audio.drop(o.som, 0.32);
    }
  }
  if (any) {
    game.hitstop = max(game.hitstop, 0.03);
    game.camCtrl.addShake(0.13);
  }
}
